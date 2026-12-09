"""Exporting a run as JUnit XML."""

from __future__ import annotations

import io
import pathlib
import typing
import xml.etree.ElementTree as ET

import pytest

from pyqatouch import QATouch
from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.export import (
    build_report,
    case_code,
    case_name,
    normalise_status,
    seconds,
    summarise,
    to_xml,
    write_report,
)
from pyqatouch.junit import parse_junit, to_results
from pyqatouch.models import Record
from tests.fake_server import FakeQATouch

RESULTS: list[dict[str, typing.Any]] = [
    {
        "result_key": "r1",
        "case_code": "TR0028",
        "case_title": "checkout with a saved card",
        "module_name": "Payments",
        "status": "Passed",
        "time_spent": "00:00:30",
        "comments": "all good",
    },
    {
        "result_key": "r2",
        "case_key": "CASEaSaD",
        "title": "refund a payment",
        "module_name": "Payments",
        "status": "Failed",
        "comments": "500 on refund",
    },
    {
        "result_key": "r3",
        "code": "29",
        "title": "log in",
        "status": "Blocked",
    },
]


def test_report_groups_by_module_and_counts() -> None:
    tree = build_report(RESULTS, suite_name="Nightly", project_key="DEMO", run_key="vw8Ml")
    root = tree.getroot()
    assert root is not None
    assert root.get("tests") == "3"
    assert root.get("failures") == "1"
    assert root.get("skipped") == "1"
    assert root.get("time") == "30.000"

    suites = {suite.get("name"): suite for suite in root.findall("testsuite")}
    assert set(suites) == {"Payments", "Nightly"}
    assert suites["Payments"].get("tests") == "2"
    assert suites["Payments"].get("failures") == "1"


def test_each_case_carries_its_code_and_status() -> None:
    tree = build_report(RESULTS)
    cases = tree.getroot().findall(".//testcase")
    names = [case.get("name") for case in cases]
    assert names[0] == "TR0028 checkout with a saved card"
    assert names[1] == "CASEaSaD refund a payment"
    assert names[2] == "TR0029 log in"

    properties = {
        case.get("qatouch_result"): {
            prop.get("name"): prop.get("value") for prop in case.findall("./properties/property")
        }
        for case in cases
    }
    assert properties["r1"]["qatouch"] == "TR0028"
    assert properties["r1"]["qatouch_status"] == "passed"
    assert properties["r2"]["qatouch_status"] == "failed"


def test_failures_and_skips_are_written_as_junit_elements() -> None:
    tree = build_report(RESULTS)
    cases = {case.get("qatouch_result"): case for case in tree.getroot().findall(".//testcase")}
    failure = cases["r2"].find("failure")
    assert failure is not None
    assert failure.get("message") == "500 on refund"
    assert cases["r3"].find("skipped") is not None
    assert cases["r1"].find("failure") is None
    assert cases["r1"].find("system-out").text == "all good"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Passed", "passed"),
        ("FAILED", "failed"),
        ("not-applicable", "not applicable"),
        ("in_progress", "in progress"),
        ("Untested", "untested"),
        ("something-new", "something new"),
        (None, "untested"),
        (3, "blocked"),
    ],
)
def test_status_names_are_normalised(raw: typing.Any, expected: str) -> None:
    assert normalise_status(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("TR0028", "TR0028"), ("28", "TR0028"), ("tr7", "TR7"), ("CASEaSaD", "CASEaSaD")],
)
def test_case_codes(raw: str, expected: str) -> None:
    assert case_code(Record({"case_key": raw})) == expected


def test_case_code_is_none_when_there_is_none() -> None:
    assert case_code(Record({"title": "no code here"})) is None
    assert case_name(Record({"title": "no code here"}), None) == "no code here"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("00:00:30", 30.0), ("00:01:30", 90.0), ("90", 90.0), (90, 90.0), (None, 0.0), ("?", 0.0)],
)
def test_seconds(raw: typing.Any, expected: float) -> None:
    assert seconds(raw) == expected


def test_an_empty_run_is_refused() -> None:
    with pytest.raises(QATouchValidationError):
        build_report([])


def test_write_report_creates_the_directories(tmp_path: pathlib.Path) -> None:
    target = tmp_path / "reports" / "nightly.xml"
    summary = write_report(RESULTS, target, suite_name="Nightly")
    assert target.exists()
    assert summary.path == str(target)
    assert (summary.tests, summary.failures, summary.skipped, summary.suites) == (3, 1, 1, 2)


def test_to_xml_starts_with_a_declaration_and_parses() -> None:
    xml = to_xml(RESULTS)
    assert xml.startswith("<?xml")
    root = ET.fromstring(xml)
    assert root.tag == "testsuites"


def test_exported_report_reads_back_through_the_junit_importer() -> None:
    """A report we write can be pushed back: the case codes survive."""
    xml = to_xml(RESULTS)
    cases = parse_junit(io.BytesIO(xml.encode("utf-8")))
    results, unmatched = to_results(cases)
    assert unmatched == []
    assert ("TR0028", "passed") in results
    assert ("CASEaSaD", "failed") in results


def test_flows_export_writes_the_run(
    client: QATouch, fake: FakeQATouch, tmp_path: pathlib.Path
) -> None:
    fake.add("GET", "/testRunResults/DEMO/vw8Ml", {"data": RESULTS, "meta": {"last_page": 1}})
    target = tmp_path / "vw8Ml.xml"

    summary = client.flows.export_junit("DEMO", "vw8Ml", str(target))

    assert summary["tests"] == 3
    assert summary["run"] == "vw8Ml"
    assert summary["project"] == "DEMO"
    root = ET.parse(target).getroot()
    assert root.get("run") == "vw8Ml"


def test_flows_export_refuses_a_run_with_no_results(
    client: QATouch, fake: FakeQATouch, tmp_path: pathlib.Path
) -> None:
    fake.add("GET", "/testRunResults/DEMO/empty", {"data": [], "meta": {"last_page": 1}})
    with pytest.raises(QATouchValidationError):
        client.flows.export_junit("DEMO", "empty", str(tmp_path / "empty.xml"))


def test_summarise_reads_the_counts_back() -> None:
    tree = build_report(RESULTS)
    summary = summarise(tree)
    assert summary.to_dict()["tests"] == 3
    assert summary.to_dict()["time"] == 30.0
