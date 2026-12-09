"""Reading JUnit reports and mapping them onto QA Touch cases."""

from __future__ import annotations

import io
import os
import typing

import pytest

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.junit import (
    DEFAULT_STATUS_MAP,
    build_mapping,
    find_case_code,
    parse_junit,
    to_results,
)

REPORT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites>
  <testsuite name="suite" tests="4">
    <testcase classname="tests.test_login" name="test_ok[TR0028]" time="0.12"/>
    <testcase classname="tests.test_login" name="test_broken">
      <failure message="assert 1 == 2">traceback</failure>
    </testcase>
    <testcase classname="tests.test_login" name="test_skip">
      <skipped message="not today"/>
    </testcase>
    <testcase classname="tests.test_login" name="test_with_property">
      <properties>
        <property name="qatouch" value="TR0031"/>
      </properties>
    </testcase>
  </testsuite>
</testsuites>
"""


def write_report(tmp_path: typing.Any, content: str = REPORT) -> str:
    path = os.path.join(str(tmp_path), "junit.xml")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    return path


def test_parse_junit_reads_every_case(tmp_path: typing.Any) -> None:
    cases = parse_junit(write_report(tmp_path))
    assert len(cases) == 4
    assert [case.status for case in cases] == ["passed", "failure", "skipped", "passed"]
    assert cases[0].duration == 0.12
    assert cases[1].message == "assert 1 == 2"
    assert cases[0].identifier == "tests.test_login::test_ok[TR0028]"


def test_parse_junit_accepts_a_file_object() -> None:
    cases = parse_junit(io.StringIO(REPORT))
    assert len(cases) == 4


def test_parse_junit_accepts_a_single_testsuite(tmp_path: typing.Any) -> None:
    single = REPORT.replace("<testsuites>", "").replace("</testsuites>", "")
    assert len(parse_junit(write_report(tmp_path, single))) == 4


def test_parse_junit_reports_a_missing_file(tmp_path: typing.Any) -> None:
    with pytest.raises(QATouchValidationError, match="no such JUnit report"):
        parse_junit(os.path.join(str(tmp_path), "nope.xml"))


def test_parse_junit_reports_broken_xml(tmp_path: typing.Any) -> None:
    with pytest.raises(QATouchValidationError, match="cannot parse"):
        parse_junit(write_report(tmp_path, "<testsuites><oops>"))


def test_case_code_from_brackets(tmp_path: typing.Any) -> None:
    cases = parse_junit(write_report(tmp_path))
    assert find_case_code(cases[0]) == "TR0028"


def test_case_code_from_a_property(tmp_path: typing.Any) -> None:
    cases = parse_junit(write_report(tmp_path))
    assert find_case_code(cases[3]) == "TR0031"


def test_case_code_from_a_bare_token(tmp_path: typing.Any) -> None:
    report = (
        '<testsuites><testsuite><testcase classname="suite" name="test_tr0012"/>'
        "</testsuite></testsuites>"
    )
    cases = parse_junit(write_report(tmp_path, report))
    assert find_case_code(cases[0]) == "TR0012"


def test_case_code_from_an_explicit_mapping(tmp_path: typing.Any) -> None:
    cases = parse_junit(write_report(tmp_path))
    assert find_case_code(cases[1], {"test_broken": "TR0099"}) == "TR0099"
    assert find_case_code(cases[1], {"tests.test_login::test_broken": "TR0098"}) == "TR0098"


def test_case_code_is_none_when_nothing_matches(tmp_path: typing.Any) -> None:
    report = (
        '<testsuites><testsuite><testcase classname="s" name="plain"/></testsuite></testsuites>'
    )
    cases = parse_junit(write_report(tmp_path, report))
    assert find_case_code(cases[0]) is None


def test_to_results_maps_statuses(tmp_path: typing.Any) -> None:
    cases = parse_junit(write_report(tmp_path))
    results, unmatched = to_results(cases)

    assert ("TR0028", "passed") in results
    assert ("TR0031", "passed") in results
    assert [case.name for case in unmatched] == ["test_broken", "test_skip"]


def test_to_results_with_a_mapping(tmp_path: typing.Any) -> None:
    cases = parse_junit(write_report(tmp_path))
    results, unmatched = to_results(cases, mapping={"test_broken": "TR0029", "test_skip": "TR0030"})
    assert results == [
        ("TR0028", "passed"),
        ("TR0029", "failed"),
        ("TR0030", "blocked"),
        ("TR0031", "passed"),
    ]
    assert unmatched == []


def test_status_map_can_be_overridden(tmp_path: typing.Any) -> None:
    cases = parse_junit(write_report(tmp_path))
    results, _ = to_results(
        cases, mapping={"test_skip": "TR0030"}, status_map={"skipped": "retest"}
    )
    assert ("TR0030", "retest") in results


def test_default_status_map() -> None:
    assert DEFAULT_STATUS_MAP["failure"] == "failed"
    assert DEFAULT_STATUS_MAP["error"] == "failed"
    assert DEFAULT_STATUS_MAP["skipped"] == "blocked"


def test_build_mapping() -> None:
    assert build_mapping(["test_a=TR1", "suite::test_b=TR2"]) == {
        "test_a": "TR1",
        "suite::test_b": "TR2",
    }


def test_build_mapping_rejects_junk() -> None:
    with pytest.raises(QATouchValidationError):
        build_mapping(["no_equals_sign"])
    with pytest.raises(QATouchValidationError):
        build_mapping(["=TR1"])
