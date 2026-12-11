"""Flows: filters, filtered run creation, JUnit sync and run reports."""

from __future__ import annotations

import json

import pytest

from pyqatouch import QATouch
from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.flows import CaseFilter
from pyqatouch.models import Record
from tests.fake_server import FakeQATouch

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites>
  <testsuite name="suite">
    <testcase classname="tests.login" name="test_ok[TR0028]"/>
    <testcase classname="tests.login" name="test_bad[TR0029]">
      <failure message="boom"/>
    </testcase>
  </testsuite>
</testsuites>
"""

CASE_PAGE_1 = {
    "data": [
        {"case_key": "C1", "title": "Checkout with a card", "module_key": "M1", "tags": "smoke"},
        {"case_key": "C2", "title": "Login works", "module_key": "M1", "tags": "smoke,nightly"},
    ],
    "meta": {"current_page": 1, "last_page": 2},
}
CASE_PAGE_2 = {
    "data": [
        {"case_key": "C3", "title": "Checkout with a wallet", "module_key": "M2", "tags": "smoke"},
        {"case_key": "C4", "title": "Refund", "module_key": "M2", "tags": []},
    ],
    "meta": {"current_page": 2, "last_page": 2},
}


# ------------------------------------------------------------------ filters
def test_parse_reads_a_filter_expression() -> None:
    case_filter = CaseFilter.parse(
        "module=M1 mode=automation title~checkout tag=smoke limit=5 max_pages=3"
    )

    assert case_filter.modules == ("M1",)
    assert case_filter.mode == "automation"
    assert case_filter.title_contains == "checkout"
    assert case_filter.tags == ("smoke",)
    assert case_filter.limit == 5
    assert case_filter.max_pages == 3


def test_parse_accepts_commas_and_several_modules() -> None:
    case_filter = CaseFilter.parse("module=M1,module=M2,mode=manual")

    assert case_filter.modules == ("M1", "M2")
    assert case_filter.mode == "manual"


def test_parse_rejects_unknown_keys_and_bad_tokens() -> None:
    with pytest.raises(QATouchValidationError):
        CaseFilter.parse("colour=red")
    with pytest.raises(QATouchValidationError):
        CaseFilter.parse("justtext")
    with pytest.raises(QATouchValidationError):
        CaseFilter.parse("limit=lots")


def test_filter_rejects_impossible_combinations() -> None:
    with pytest.raises(QATouchValidationError):
        CaseFilter(modules=("M1",), requirement="R1")
    with pytest.raises(QATouchValidationError):
        CaseFilter(mode="exploratory")
    with pytest.raises(QATouchValidationError):
        CaseFilter(limit=0)


def test_matches_checks_module_name_and_key() -> None:
    case = Record({"case_key": "C1", "module_key": "M1", "module_name": "Payments"})

    assert CaseFilter(modules=("M1",)).matches(case)
    assert CaseFilter(modules=("payments",)).matches(case)
    assert not CaseFilter(modules=("M9",)).matches(case)


def test_matches_checks_tags_title_status_and_keys() -> None:
    case = Record(
        {
            "case_key": "C1",
            "title": "Checkout with a card",
            "description": "pays by card",
            "tags": ["smoke", "nightly"],
            "status": "Untested",
        }
    )

    assert CaseFilter(tags=("smoke",)).matches(case)
    assert not CaseFilter(tags=("smoke", "regression")).matches(case)
    assert CaseFilter(title_contains="card").matches(case)
    assert CaseFilter(title_contains="PAYS BY CARD").matches(case)
    assert not CaseFilter(title_contains="refund").matches(case)
    assert CaseFilter(statuses=("untested",)).matches(case)
    assert not CaseFilter(statuses=("passed",)).matches(case)
    assert CaseFilter(keys=("C1",)).matches(case)
    assert not CaseFilter(keys=("C2",)).matches(case)


def test_describe_lists_the_conditions() -> None:
    described = CaseFilter(modules=("M1",), mode="automation", tags=("smoke",), limit=3).describe()

    assert "modules=M1" in described
    assert "mode=automation" in described
    assert "tags=smoke" in described
    assert "limit=3" in described
    assert CaseFilter().describe() == "every case in the project"


# -------------------------------------------------------------- filtering
def test_filter_cases_walks_every_page(client: QATouch, fake: FakeQATouch) -> None:
    pages = {"1": CASE_PAGE_1, "2": CASE_PAGE_2}
    fake.add_handler(
        "GET", "/getAllTestCases/DEMO", lambda request: (200, pages[request.param("page") or "1"])
    )

    matches = client.flows.filter_cases("DEMO", CaseFilter(title_contains="checkout"))

    assert [case.key for case in matches] == ["C1", "C3"]
    assert fake.last("GET").param("page") == "2"


def test_filter_cases_stops_at_the_limit(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllTestCases/DEMO", CASE_PAGE_1)

    matches = client.flows.filter_cases("DEMO", CaseFilter(tags=("smoke",), limit=1))

    assert [case.key for case in matches] == ["C1"]


def test_case_keys_trusts_explicit_keys(client: QATouch, fake: FakeQATouch) -> None:
    keys = client.flows.case_keys("DEMO", CaseFilter(keys=("C7", "C8")))

    assert keys == ["C7", "C8"]
    assert fake.requests == []  # explicit keys need no listing at all


# ------------------------------------------------------------- creating runs
def test_create_run_from_filter_sends_the_case_keys(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testRun/specific", {"data": [{"testrun_key": "RN1"}]})

    plan = client.flows.create_run_from_filter(
        "DEMO",
        "Nightly",
        CaseFilter(keys=("C1", "C2")),
        assign_to="U1",
        release="R1",
        tags="nightly",
    )

    request = fake.last("POST")
    assert request.route == "/testRun/specific"
    assert request.params("caseId[]") == ["C1", "C2"]
    assert request.param("testRun") == "Nightly"
    assert request.param("assignTo") == "U1"
    assert request.param("tags") == "nightly"
    assert plan.created is True
    assert plan.run_key == "RN1"
    assert plan.to_dict()["cases"] == 2


def test_create_run_from_filter_uses_the_module_endpoint(
    client: QATouch, fake: FakeQATouch
) -> None:
    fake.add("POST", "/testRun/specific/module/mode", {"data": [{"testrun_key": "RN2"}]})

    plan = client.flows.create_run_from_filter(
        "DEMO",
        "Automation sweep",
        CaseFilter(modules=("M1",), mode="automation"),
        assign_to="U1",
        release="R1",
    )

    request = fake.last("POST")
    assert request.route == "/testRun/specific/module/mode"
    assert request.params("moduleKey[]") == ["M1"]
    assert request.param("mode") == "automation"
    assert plan.run_key == "RN2"


def test_create_run_from_filter_dry_run_sends_nothing(client: QATouch, fake: FakeQATouch) -> None:
    plan = client.flows.create_run_from_filter(
        "DEMO", "Nightly", CaseFilter(keys=("C1",)), dry_run=True
    )

    assert plan.created is False
    assert plan.run_key is None
    assert plan.to_dict()["payload"]["caseId[]"] == ["C1"]
    assert fake.calls("POST") == []


def test_create_run_from_filter_needs_a_match(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllTestCases/DEMO", {"data": [], "meta": {"last_page": 1}})

    with pytest.raises(QATouchValidationError, match="matched no test cases"):
        client.flows.create_run_from_filter(
            "DEMO", "Nightly", CaseFilter(title_contains="nope"), assign_to="U1", release="R1"
        )


def test_create_run_from_filter_needs_a_name(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError, match="run_name"):
        client.flows.create_run_from_filter("DEMO", "  ", CaseFilter(keys=("C1",)))


def test_project_names_are_resolved(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Payments Demo"}])
    fake.add("POST", "/testRun/specific", {"testrun_key": "RN3"})

    plan = client.flows.create_run_from_filter(
        "Payments Demo", "Nightly", CaseFilter(keys=("C1",)), assign_to="U1", release="R1"
    )

    assert plan.project_key == "DEMO"
    assert fake.last("POST").param("projectKey") == "DEMO"


# ------------------------------------------------------------------- JUnit
def test_push_junit_creates_the_run_and_sends_the_results(
    client: QATouch, fake: FakeQATouch, tmp_path: object
) -> None:
    report_path = tmp_path / "nightly-junit.xml"  # type: ignore[operator]
    report_path.write_text(JUNIT, encoding="utf-8")
    fake.add("POST", "/testRun/specific", {"testrun_key": "RN9"})
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})

    report = client.flows.push_junit(
        "DEMO",
        str(report_path),
        case_filter=CaseFilter(keys=("C1", "C2")),
        assign_to="U1",
        release="R1",
    )

    assert report["created_run"] is True
    assert report["run_key"] == "RN9"
    assert report["pushed"] == 2
    assert fake.last("PATCH").param("test_run") == "RN9"
    payload = json.loads(fake.last("PATCH").param("result") or "{}")
    assert payload == {"0": {"case": "28", "status": 1}, "1": {"case": "29", "status": 5}}


def test_push_junit_uses_an_existing_run(
    client: QATouch, fake: FakeQATouch, tmp_path: object
) -> None:
    report_path = tmp_path / "junit.xml"  # type: ignore[operator]
    report_path.write_text(JUNIT, encoding="utf-8")
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})

    report = client.flows.push_junit("DEMO", str(report_path), run_key="EXISTING")

    assert report["created_run"] is False
    assert report["run_key"] == "EXISTING"
    assert fake.calls("POST") == []


def test_push_junit_refuses_to_drop_unmatched_tests(client: QATouch, tmp_path: object) -> None:
    report_path = tmp_path / "junit.xml"  # type: ignore[operator]
    report_path.write_text(
        """<testsuites><testsuite><testcase name="test_ok[TR0028]"/>"""
        """<testcase name="test_nocode"/></testsuite></testsuites>""",
        encoding="utf-8",
    )

    with pytest.raises(QATouchValidationError, match="no QA Touch case code"):
        client.flows.push_junit("DEMO", str(report_path), run_key="RUN")


def test_push_junit_can_skip_unmatched_tests(
    client: QATouch, fake: FakeQATouch, tmp_path: object
) -> None:
    report_path = tmp_path / "junit.xml"  # type: ignore[operator]
    report_path.write_text(
        """<testsuites><testsuite><testcase name="test_ok[TR0028]"/>"""
        """<testcase name="test_nocode"/></testsuite></testsuites>""",
        encoding="utf-8",
    )
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})

    report = client.flows.push_junit("DEMO", str(report_path), run_key="RUN", skip_unmatched=True)

    assert report["pushed"] == 1
    assert report["unmatched"] == ["test_nocode"]


def test_push_junit_dry_run_makes_no_writes(
    client: QATouch, fake: FakeQATouch, tmp_path: object
) -> None:
    report_path = tmp_path / "junit.xml"  # type: ignore[operator]
    report_path.write_text(JUNIT, encoding="utf-8")

    report = client.flows.push_junit(
        "DEMO", str(report_path), case_filter=CaseFilter(keys=("C1",)), dry_run=True
    )

    assert report["dry_run"] is True
    assert report["pushed"] == 0
    assert report["plan"]["created"] is False
    assert fake.calls("POST") == []
    assert fake.calls("PATCH") == []


# ----------------------------------------------------------------- reports
def test_report_run_counts_statuses_and_lists_failures(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/RN1",
        {
            "data": [
                {"case_id": "TR0001", "status": "Passed"},
                {"case_id": "TR0002", "status": "Failed"},
                {"case_id": "TR0003", "status": "Blocked"},
            ],
            "meta": {"last_page": 1},
        },
    )

    report = client.flows.report_run("DEMO", "RN1")

    assert report["total"] == 3
    assert report["counts"] == {"passed": 1, "failed": 1, "blocked": 1}
    assert report["failed_cases"] == ["TR0002", "TR0003"]
    assert report["green"] is False


def test_report_run_is_green_when_everything_passed(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/RN1",
        {"data": [{"case_id": "TR0001", "status": "Passed"}], "meta": {"last_page": 1}},
    )

    report = client.flows.report_run("DEMO", "RN1")

    assert report["green"] is True
    assert report["failed_cases"] == []
