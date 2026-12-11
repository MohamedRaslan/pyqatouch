"""Every section sends the documented method, path and parameters."""

from __future__ import annotations

import json
import os

import pytest

from pyqatouch import QATouch
from pyqatouch.exceptions import QATouchNotFoundError, QATouchValidationError
from tests.fake_server import FakeQATouch


# ---------------------------------------------------------------- projects
def test_projects_list_and_count(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])
    fake.add("GET", "/count/allProjects", {"count": 1})

    assert [project.name for project in client.projects.get_list()] == ["Demo"]
    assert client.projects.count() == 1


def test_projects_get_and_analytics(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects/DEMO", {"project_key": "DEMO", "testcase_count": 12})
    fake.add("GET", "/getProjectAnalytics/DEMO", {"total": 3})

    assert client.projects.get("DEMO").testcase_count == 12
    assert client.projects.analytics("DEMO").total == 3


def test_projects_create_posts(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/project", {"project_key": "NEW"})
    project = client.projects.create("New project")

    assert project.key == "NEW"
    request = fake.last("POST")
    assert request.route == "/project"
    assert request.param("name") == "New project"


def test_projects_find_by_key_and_name(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/getAllProjects",
        [
            {"project_key": "DEMO", "name": "Demo project"},
            {"project_key": "PAY", "name": "Payments"},
        ],
    )
    assert client.projects.find("DEMO").key == "DEMO"
    assert client.projects.find("payments").key == "PAY"
    assert client.projects.find("Pay").key == "PAY"


def test_projects_find_reports_ambiguity(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/getAllProjects",
        [
            {"project_key": "A", "name": "Payments"},
            {"project_key": "B", "name": "Payments"},
        ],
    )
    with pytest.raises(QATouchValidationError, match="more than one"):
        client.projects.find("Payments")


def test_projects_find_reports_a_miss(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])
    with pytest.raises(QATouchNotFoundError, match="no project"):
        client.projects.find("nope")


def test_project_key_is_required(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.projects.get("")


# ------------------------------------------------------------- test cases
def test_cases_list_sends_filters(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllTestCases/DEMO", [{"case_key": "C1", "title": "Login"}])
    cases = client.testcases.get_list("DEMO", module_key="M1", mode="automation", page=2)

    assert cases[0].title == "Login"
    request = fake.last("GET")
    assert request.param("moduleKey") == "M1"
    assert request.param("mode") == "automation"
    assert request.param("page") == "2"
    assert "requirementKey" not in request.query


def test_cases_count_detail_and_steps(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/count/allTestCases/DEMO", 42)
    fake.add("GET", "/getTestCasesDetail/DEMO/C1", {"case_key": "C1", "title": "Login"})
    fake.add(
        "GET", "/getTestCasesSteps/C1", {"steps": [{"steps": "open", "expected_result": "page"}]}
    )

    assert client.testcases.count("DEMO") == 42
    assert client.testcases.get("DEMO", "C1").title == "Login"
    assert client.testcases.get_steps("C1")[0].expected_result == "page"


def test_cases_create_posts(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testCase", {"case_key": "C9"})
    client.testcases.create("DEMO", "S1", "New case")

    request = fake.last("POST")
    assert request.route == "/testCase"
    assert request.param("projectKey") == "DEMO"
    assert request.param("sectionKey") == "S1"
    assert request.param("caseTitle") == "New case"


def test_cases_create_with_steps_builds_the_template(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testCase/steps", {"case_key": "C9"})
    client.testcases.create_with_steps(
        "DEMO",
        "S1",
        "Login works",
        [
            {"step": "open the page", "expected_result": "the form shows"},
            {"steps": "submit", "expectedResult": "welcome message"},
        ],
        description="covers the happy path",
    )

    request = fake.last("POST")
    template = json.loads(request.param("steps_template") or "{}")
    assert template["0"] == {"steps": "open the page", "expected_result": "the form shows"}
    assert template["1"] == {"steps": "submit", "expected_result": "welcome message"}
    assert request.param("description") == "covers the happy path"


def test_cases_create_with_steps_validates_input(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError, match="at least one step"):
        client.testcases.create_with_steps("DEMO", "S1", "Title", [])
    with pytest.raises(QATouchValidationError, match="no text"):
        client.testcases.create_with_steps("DEMO", "S1", "Title", [{"expected_result": "x"}])


def test_cases_create_text_posts(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testCase/text", {"case_key": "C10"})
    client.testcases.create_text("DEMO", "S1", "Title", "do the thing", "it works")

    request = fake.last("POST")
    assert request.route == "/testCase/text"
    assert request.param("steps") == "do the thing"
    assert request.param("expected_result") == "it works"


def test_cases_import_uploads_a_csv(client: QATouch, fake: FakeQATouch, tmp_path: object) -> None:
    csv_path = os.path.join(str(tmp_path), "cases.csv")
    with open(csv_path, "w", encoding="utf-8") as handle:
        handle.write("title\nLogin\n")

    fake.add("POST", "/testCase/import", {"imported": 1})
    client.testcases.import_csv("DEMO", csv_path)

    request = fake.last("POST")
    assert request.route == "/testCase/import"
    assert request.headers["content-type"].startswith("multipart/form-data")
    assert 'name="file"' in request.text
    assert "cases.csv" in request.text


def test_cases_search_filters_locally(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/getAllTestCases/DEMO",
        [
            {"case_key": "C1", "title": "Login works"},
            {"case_key": "C2", "title": "Logout works"},
            {"case_key": "C3", "title": "Signup", "description": "login edge case"},
        ],
    )
    matches = client.testcases.search("DEMO", "login")
    assert [case.key for case in matches] == ["C1", "C3"]
    assert [case.key for case in client.testcases.search("DEMO", "login", limit=1)] == ["C1"]
    with pytest.raises(QATouchValidationError):
        client.testcases.search("DEMO", "  ")


# ---------------------------------------------------------------- modules
def test_modules_list_count_and_create(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllModules/DEMO", [{"module_key": "M1", "module_name": "Auth"}])
    fake.add("GET", "/count/getAllModules/DEMO", {"count": 1})
    fake.add("POST", "/module", {"module_key": "M2"})

    assert client.modules.get_list("DEMO")[0].name == "Auth"
    assert client.modules.count("DEMO") == 1
    client.modules.create("DEMO", "Payments", parent_key="M1")

    request = fake.last("POST")
    assert request.param("moduleName") == "Payments"
    assert request.param("parentKey") == "M1"


def test_modules_create_requires_a_name(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.modules.create("DEMO", "   ")


# --------------------------------------------------------------- releases
def test_releases_list_count_and_create(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllMilestones/DEMO", [{"milestone_key": "R1", "milestone": "1.0"}])
    fake.add("GET", "/count/allMilestones/DEMO", {"count": 1})
    fake.add("POST", "/milestone", {"milestone_key": "R2"})

    assert client.releases.get_list("DEMO")[0].name == "1.0"
    assert client.releases.count("DEMO") == 1
    client.releases.create("DEMO", "2.0")
    assert fake.last("POST").param("milestone") == "2.0"


def test_releases_create_requires_a_name(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.releases.create("DEMO", " ")


# ------------------------------------------------------------- test plans
def test_test_plans_list_and_count(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllTestPlan/DEMO", [{"testplan_key": "P1", "name": "Smoke"}])
    fake.add("GET", "/countTestPlan/DEMO", {"count": 1})

    assert client.testplans.get_list("DEMO", name="Smoke")[0].name == "Smoke"
    assert fake.last("GET").param("name") == "Smoke"
    assert client.testplans.count("DEMO") == 1


# ------------------------------------------------------------- test runs
def test_runs_list_detail_and_count(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllTestRuns/DEMO", [{"testrun_key": "T1", "testrun": "Sprint 1"}])
    fake.add("GET", "/getTestRundetails/DEMO/T1", {"testrun_key": "T1", "status": "In Progress"})
    fake.add("GET", "/count/allTestRuns/DEMO", {"count": 1})

    assert client.testruns.get_list("DEMO", name="Sprint")[0].key == "T1"
    assert fake.last("GET").param("name") == "Sprint"
    assert client.testruns.get_detail("DEMO", "T1").status == "In Progress"
    assert client.testruns.count("DEMO") == 1


def test_runs_results_and_release_results(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/T1",
        {"data": [{"result_key": "RR1", "case_id": "C1", "status": "Passed"}]},
    )
    fake.add("GET", "/testRunResults/DEMO/R1", [{"result_key": "RR2", "status": "Failed"}])

    assert client.testruns.get_results("DEMO", "T1")[0].status == "Passed"
    assert client.testruns.results_for_release("DEMO", "R1", status="failed")[0].status == "Failed"
    assert fake.last("GET").param("status") == "failed"


def test_runs_history_users_and_case_lookup(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/testRunResults/history/DEMO/T1/RR1", [{"status": "Passed"}])
    fake.add("GET", "/testRun/availableUsers/DEMO", [{"user_key": "U1", "name": "Mona"}])
    fake.add("GET", "/getTestRunlist/C1", [{"testrunkey": "T1", "status": "Passed"}])
    fake.add("GET", "/testRuns/getAvailableStatuses", [{"id": 1, "status": "Passed"}])

    assert client.testruns.result_history("DEMO", "T1", "RR1")[0].status == "Passed"
    assert client.testruns.available_users("DEMO")[0].name == "Mona"
    assert client.testruns.runs_for_case("C1")[0].testrunkey == "T1"
    assert client.testruns.get_statuses()[0].status == "Passed"


def test_runs_summary_counts_statuses(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/T1",
        [
            {"result_key": "RR1", "status": "Passed"},
            {"result_key": "RR2", "status": "Passed"},
            {"result_key": "RR3", "status": "Failed"},
        ],
    )
    summary = client.testruns.summary("DEMO", "T1")
    assert summary["total"] == 3
    assert summary["counts"] == {"passed": 2, "failed": 1}
    assert summary["pass_rate"] == 66.67


def test_runs_create_specific_sends_every_case(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testRun/specific", {"testrun_key": "T9"})
    client.testruns.create_specific(
        "DEMO", "New run", ["C1", "C2"], assign_to="U1", milestone_key="R1", tags="nightly"
    )

    request = fake.last("POST")
    assert request.route == "/testRun/specific"
    assert request.params("caseId[]") == ["C1", "C2"]
    assert request.param("assignTo") == "U1"
    assert request.param("milestoneKey") == "R1"
    assert request.param("tags") == "nightly"


def test_runs_create_from_modules(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testRun/specific/module/mode", {"testrun_key": "T10"})
    client.testruns.create_from_modules(
        "DEMO",
        "Automation run",
        ["M1", "M2"],
        mode="automation",
        assign_to="U1",
        milestone_key="R1",
    )

    request = fake.last("POST")
    assert request.params("moduleKey[]") == ["M1", "M2"]
    assert request.param("mode") == "automation"


def test_runs_create_validates_its_input(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.testruns.create_specific("DEMO", "Run", [])
    with pytest.raises(QATouchValidationError):
        client.testruns.create_from_modules("DEMO", "Run", [], mode="automation")
    with pytest.raises(QATouchValidationError, match="mode"):
        client.testruns.create_from_modules("DEMO", "Run", ["M1"], mode="sometimes")
    # the instance refuses a run with no assignee or no milestone
    with pytest.raises(QATouchValidationError, match="assign_to"):
        client.testruns.create_specific("DEMO", "Run", ["C1"], milestone_key="R1")
    with pytest.raises(QATouchValidationError, match="milestone_key"):
        client.testruns.create_specific("DEMO", "Run", ["C1"], assign_to="U1")


def test_testruns_add_results_is_a_compatibility_shim(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testRunResults/add/results", {"success": True})
    client.testruns.add_results("DEMO", "passed", "T1", ["RR1"])
    assert fake.last("POST").route == "/testRunResults/add/results"


# ---------------------------------------------------------------- defects
def test_defects_list_count_and_create(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllDefects/DEMO", [{"defect_key": "D1", "issue_summary": "Crash"}])
    fake.add("GET", "/count/allDefects/DEMO", {"count": 1})
    fake.add("POST", "/defects", {"defect_key": "D2"})

    assert client.defects.get_list("DEMO")[0].title == "Crash"
    assert client.defects.count("DEMO") == 1
    client.defects.create("DEMO", "High", "Login crashes")
    request = fake.last("POST")
    assert request.param("priority") == "High"
    assert request.param("issueSummary") == "Login crashes"


def test_defects_create_with_attachment(
    client: QATouch, fake: FakeQATouch, tmp_path: object
) -> None:
    image = os.path.join(str(tmp_path), "shot.png")
    with open(image, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n")

    fake.add("POST", "/defects", {"defect_key": "D3"})
    client.defects.create("DEMO", "Low", "Typo", files_paths=[image])

    request = fake.last("POST")
    assert "multipart/form-data" in request.headers["content-type"]
    assert "shot.png" in request.text


def test_defects_create_validates(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.defects.create("DEMO", "High", "  ")
    with pytest.raises(QATouchValidationError):
        client.defects.create("DEMO", "", "summary")


def test_defects_metadata(client: QATouch, fake: FakeQATouch) -> None:
    for route in ("status", "severity", "issueType", "environment", "priority"):
        fake.add("GET", f"/defects/{route}", [{"name": route}])

    metadata = client.defects.metadata()
    assert set(metadata) == {"statuses", "severities", "issue_types", "environments", "priorities"}
    assert metadata["statuses"][0].name == "status"


# ----------------------------------------------------------- requirements
def test_requirements_endpoints(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllRequirements/DEMO", [{"requirement_key": "Q1", "title": "SSO"}])
    fake.add("GET", "/count/allRequirements/DEMO", {"count": 1})
    fake.add("GET", "/getAllRequirementDocuments/DEMO", [{"document_key": "DOC1"}])
    fake.add("POST", "/requirement/document", {"document_key": "DOC2"})
    fake.add("POST", "/requirement", {"requirement_key": "Q2"})

    assert client.requirements.get_list("DEMO")[0].title == "SSO"
    assert client.requirements.count("DEMO") == 1
    assert client.requirements.get_documents("DEMO")[0].key == "DOC1"
    client.requirements.create_document("DEMO", "R1", "Spec")
    assert fake.last("POST").param("releaseKey") == "R1"
    client.requirements.create("DEMO", "DOC1", "Title", "Description")
    request = fake.last("POST")
    assert request.param("documentKey") == "DOC1"
    assert request.param("desc") == "Description"


def test_requirements_validate_titles(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.requirements.create_document("DEMO", "R1", " ")
    with pytest.raises(QATouchValidationError):
        client.requirements.create("DEMO", "DOC1", " ")


# -------------------------------------------------------------- reports
def test_reports_endpoints(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getProjectAnalytics/DEMO", {"total": 1})
    fake.add("GET", "/reports/modules/DEMO", {"modules": 2})
    fake.add("GET", "/reports/issues/DEMO", {"issues": 3})
    fake.add("GET", "/reports/requirements/DEMO", {"requirements": 4})

    assert client.reports.project_analytics("DEMO").total == 1
    assert client.reports.module_statistics("DEMO").modules == 2
    assert client.reports.issue_statistics("DEMO").issues == 3
    assert client.reports.requirement_statistics("DEMO").requirements == 4


def test_workspaces(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllWorkspace", [{"workspace_key": "W1", "name": "QA"}])
    assert client.workspaces.get_list()[0].name == "QA"


def test_an_unknown_run_raises_instead_of_reading_as_empty(
    client: QATouch, fake: FakeQATouch
) -> None:
    """A bad run key comes back as HTTP 200 with a message and no run."""
    fake.add("GET", "/getTestRundetails/DEMO/nope99", {"msg": "No Test Run found"})

    with pytest.raises(QATouchNotFoundError, match="nope99"):
        client.testruns.get_detail("DEMO", "nope99")
