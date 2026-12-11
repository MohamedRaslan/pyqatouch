"""End-to-end CLI runs against the fake API."""

from __future__ import annotations

import json
import os
import typing

import pytest

from pyqatouch.cli.main import main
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


def run(argv: list[str], capsys: typing.Any) -> tuple[int, str]:
    code = main(argv)
    captured = capsys.readouterr()
    return code, captured.out


@pytest.mark.usefixtures("env_credentials")
def test_projects_list_prints_a_table(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo project"}])

    code, out = run(["projects", "list"], capsys)
    assert code == 0
    assert "Demo project" in out
    assert "DEMO" in out


@pytest.mark.usefixtures("env_credentials")
def test_projects_list_json(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])

    code, out = run(["projects", "list", "--json"], capsys)
    assert code == 0
    assert json.loads(out) == [{"project_key": "DEMO", "name": "Demo"}]


@pytest.mark.usefixtures("env_credentials")
def test_projects_count(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/count/allProjects", {"count": 3})
    code, out = run(["projects", "count", "--json"], capsys)
    assert code == 0
    assert json.loads(out) == {"projects": 3}


@pytest.mark.usefixtures("env_credentials")
def test_doctor_reports_a_working_connection(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    code, out = run(["doctor"], capsys)
    assert code == 0
    assert "QA Touch answered" in out


@pytest.mark.usefixtures("env_credentials")
def test_doctor_json(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    code, out = run(["doctor", "--json"], capsys)
    assert code == 0
    payload = json.loads(out)
    assert payload["status"] == "ok"
    assert payload["projects"] == 1
    assert "secret-token" not in out


@pytest.mark.usefixtures("env_credentials")
def test_project_name_is_resolved_before_the_call(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "PAY", "name": "Payments"}])
    fake.add("GET", "/count/allTestCases/PAY", {"count": 7})

    code, out = run(["cases", "count", "--project", "Payments", "--json"], capsys)
    assert code == 0
    assert json.loads(out) == {"test cases": 7}


@pytest.mark.usefixtures("env_credentials")
def test_runs_summary(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])
    fake.add(
        "GET",
        "/testRunResults/DEMO/T1",
        [{"result_key": "R1", "status": "Passed"}, {"result_key": "R2", "status": "Failed"}],
    )
    code, out = run(["runs", "summary", "--project", "DEMO", "--run", "T1"], capsys)
    assert code == 0
    assert "pass rate" in out
    assert "50.0%" in out


@pytest.mark.usefixtures("env_credentials")
def test_results_update_many_dry_run_sends_nothing(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    fake.add("GET", "/testRuns/getAvailableStatuses", [{"id": 1, "status": "Passed"}])

    code, out = run(
        [
            "results",
            "update-many",
            "--project",
            "DEMO",
            "--run",
            "T1",
            "--result",
            "TR0028=passed",
            "--dry-run",
        ],
        capsys,
    )
    assert code == 0
    assert "Dry run" in out
    assert fake.calls("PATCH") == []


@pytest.mark.usefixtures("env_credentials")
def test_results_update_many_pushes(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    fake.add("GET", "/testRuns/getAvailableStatuses", [{"id": 1, "status": "Passed"}])
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})

    code, out = run(
        [
            "results",
            "update-many",
            "--project",
            "DEMO",
            "--run",
            "T1",
            "--result",
            "TR0028=passed",
            "--result",
            "TR0029=failed",
        ],
        capsys,
    )
    assert code == 0
    assert "pushed 2 result(s)" in out
    payload = json.loads(fake.last("PATCH").param("result") or "{}")
    assert payload["0"] == {"case": "28", "status": 1}
    assert payload["1"] == {"case": "29", "status": 5}


@pytest.mark.usefixtures("env_credentials")
def test_results_update_many_from_a_csv_file(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    csv_path = os.path.join(str(tmp_path), "results.csv")
    with open(csv_path, "w", encoding="utf-8") as handle:
        handle.write("case,status\nTR0028,passed\n")

    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    fake.add("GET", "/testRuns/getAvailableStatuses", [{"id": 1, "status": "Passed"}])
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})

    code, _ = run(
        ["results", "update-many", "--project", "DEMO", "--run", "T1", "--file", csv_path], capsys
    )
    assert code == 0
    assert json.loads(fake.last("PATCH").param("result") or "{}")["0"]["case"] == "28"


@pytest.mark.usefixtures("env_credentials")
def test_junit_push_dry_run(fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any) -> None:
    report = os.path.join(str(tmp_path), "junit.xml")
    with open(report, "w", encoding="utf-8") as handle:
        handle.write(JUNIT)

    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    code, out = run(
        ["junit", "push", report, "--project", "DEMO", "--run", "T1", "--dry-run"], capsys
    )
    assert code == 0
    assert "TR0028" in out
    assert fake.calls("PATCH") == []


@pytest.mark.usefixtures("env_credentials")
def test_junit_push_sends_the_results(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    report = os.path.join(str(tmp_path), "junit.xml")
    with open(report, "w", encoding="utf-8") as handle:
        handle.write(JUNIT)

    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    fake.add("GET", "/testRuns/getAvailableStatuses", [{"id": 1, "status": "Passed"}])
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})

    code, out = run(["junit", "push", report, "--project", "DEMO", "--run", "T1"], capsys)
    assert code == 0
    assert "2 result(s) sent" in out
    payload = json.loads(fake.last("PATCH").param("result") or "{}")
    assert payload == {"0": {"case": "28", "status": 1}, "1": {"case": "29", "status": 5}}


@pytest.mark.usefixtures("env_credentials")
def test_junit_push_stops_on_unmatched_tests(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    report = os.path.join(str(tmp_path), "junit.xml")
    with open(report, "w", encoding="utf-8") as handle:
        handle.write(
            '<testsuites><testsuite><testcase classname="s" name="plain_test"/>'
            "</testsuite></testsuites>"
        )

    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    code, out = run(["junit", "push", report, "--project", "DEMO", "--run", "T1"], capsys)
    assert code == 2
    assert "no test in the JUnit report maps" in out


@pytest.mark.usefixtures("env_credentials")
def test_api_errors_exit_with_one(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", {"message": "bad token"}, status=401)
    code, out = run(["projects", "list"], capsys)
    assert code == 1
    assert "bad token" in out


@pytest.mark.usefixtures("env_credentials")
def test_results_without_input_exit_with_two(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    code, out = run(["results", "update-many", "--project", "DEMO", "--run", "T1"], capsys)
    assert code == 2
    assert "pass --result" in out


def test_missing_credentials_exit_with_two(capsys: typing.Any) -> None:
    code, out = run(["projects", "list"], capsys)
    assert code == 2
    assert "domain" in out


def test_no_command_prints_help(capsys: typing.Any) -> None:
    code, out = run([], capsys)
    assert code == 0
    assert "usage: pyqatouch" in out


def test_version(capsys: typing.Any) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0


@pytest.mark.usefixtures("env_credentials")
def test_missing_required_flag_exits(capsys: typing.Any) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["cases", "list"])
    assert excinfo.value.code == 2


@pytest.mark.usefixtures("env_credentials")
def test_config_show_redacts_the_token(fake: FakeQATouch, capsys: typing.Any) -> None:
    code, out = run(["config", "show", "--json"], capsys)
    assert code == 0
    payload = json.loads(out)
    assert payload["domain"] == "acme"
    assert payload["api_token"] == "secr...oken"


def test_config_init_and_show(tmp_path: typing.Any, capsys: typing.Any) -> None:
    config_file = os.path.join(str(tmp_path), "config.json")
    code, out = run(
        [
            "config",
            "init",
            "--profile",
            "work",
            "--domain",
            "acme",
            "--api-token",
            "tok",
            "--config",
            config_file,
            "--json",
        ],
        capsys,
    )
    assert code == 0
    assert os.path.exists(config_file)

    code, out = run(
        ["config", "show", "--profile", "work", "--config", config_file, "--json"], capsys
    )
    assert code == 0
    payload = json.loads(out)
    assert payload["domain"] == "acme"
    assert payload["profile"] == "work"


def test_config_path(tmp_path: typing.Any, capsys: typing.Any) -> None:
    config_file = os.path.join(str(tmp_path), "config.json")
    code, out = run(["config", "path", "--config", config_file, "--json"], capsys)
    assert code == 0
    assert json.loads(out)["exists"] is False


@pytest.mark.usefixtures("env_credentials")
def test_cases_search(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    fake.add("GET", "/getAllTestCases/DEMO", [{"case_key": "C1", "title": "Login works"}])

    code, out = run(["cases", "search", "--project", "DEMO", "--query", "login"], capsys)
    assert code == 0
    assert "Login works" in out


@pytest.mark.usefixtures("env_credentials")
def test_defects_meta(fake: FakeQATouch, capsys: typing.Any) -> None:
    for route in ("status", "severity", "issueType", "environment", "priority"):
        fake.add("GET", f"/defects/{route}", [{"name": route}])

    code, out = run(["defects", "meta"], capsys)
    assert code == 0
    assert "Issue" in out
    assert "environment" in out


@pytest.mark.usefixtures("env_credentials")
def test_quiet_hides_the_row_count(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])
    code, out = run(["projects", "list", "--quiet"], capsys)
    assert code == 0
    assert "row(s)" not in out


@pytest.mark.usefixtures("env_credentials")
def test_verbose_runs_without_noise(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])
    code, _ = run(["projects", "list", "-v"], capsys)
    assert code == 0


# ------------------------------------------------------------------- flows
@pytest.mark.usefixtures("env_credentials")
def test_cases_filter_prints_the_matches(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add(
        "GET",
        "/getAllTestCases/DEMO",
        {
            "data": [
                {"case_key": "C1", "title": "Checkout with a card"},
                {"case_key": "C2", "title": "Refund"},
            ],
            "meta": {"last_page": 1},
        },
    )

    code, out = run(["cases", "filter", "--project", "DEMO", "--filter", "title~checkout"], capsys)

    assert code == 0
    assert "Checkout with a card" in out
    assert "Refund" not in out


@pytest.mark.usefixtures("env_credentials")
def test_cases_filter_json_returns_records(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add(
        "GET",
        "/getAllTestCases/DEMO",
        {"data": [{"case_key": "C1", "title": "Checkout"}], "meta": {"last_page": 1}},
    )

    code, out = run(
        ["cases", "filter", "--project", "DEMO", "--title-contains", "check", "--json"], capsys
    )

    assert code == 0
    assert json.loads(out)[0]["case_key"] == "C1"


@pytest.mark.usefixtures("env_credentials")
def test_flows_create_run_dry_run_sends_nothing(fake: FakeQATouch, capsys: typing.Any) -> None:
    code, out = run(
        [
            "flows",
            "create-run",
            "--project",
            "DEMO",
            "--name",
            "Nightly",
            "--case",
            "C1",
            "--dry-run",
        ],
        capsys,
    )

    assert code == 0
    assert "would call testRun/specific" in out
    assert fake.calls("POST") == []


@pytest.mark.usefixtures("env_credentials")
def test_flows_create_run_creates_the_run(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("POST", "/testRun/specific", {"testrun_key": "RN1"})

    code, out = run(
        [
            "flows",
            "create-run",
            "--project",
            "DEMO",
            "--name",
            "Nightly",
            "--case",
            "C1",
            "--case",
            "C2",
            "--assign-to",
            "U1",
            "--release",
            "R1",
        ],
        capsys,
    )

    assert code == 0
    assert "RN1" in out
    assert fake.last("POST").params("caseId[]") == ["C1", "C2"]


@pytest.mark.usefixtures("env_credentials")
def test_flows_create_run_json_returns_the_plan(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("POST", "/testRun/specific", {"testrun_key": "RN1"})

    code, out = run(
        [
            "flows",
            "create-run",
            "--project",
            "DEMO",
            "--name",
            "Nightly",
            "--case",
            "C1",
            "--assign-to",
            "U1",
            "--release",
            "R1",
            "--json",
        ],
        capsys,
    )

    assert code == 0
    payload = json.loads(out)
    assert payload["run_key"] == "RN1"
    assert payload["cases"] == 1


@pytest.mark.usefixtures("env_credentials")
def test_flows_push_junit_dry_run(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    report = tmp_path / "junit.xml"
    report.write_text(JUNIT, encoding="utf-8")

    code, out = run(
        [
            "flows",
            "push-junit",
            str(report),
            "--project",
            "DEMO",
            "--run-name",
            "Nightly",
            "--case",
            "C1",
            "--dry-run",
        ],
        capsys,
    )

    assert code == 0
    assert "nothing sent" in out
    assert fake.calls("POST") == []


@pytest.mark.usefixtures("env_credentials")
def test_flows_report_exits_one_when_the_run_is_red(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/RN1",
        {
            "data": [{"case_id": "TR0001", "status": "Failed"}],
            "meta": {"last_page": 1},
        },
    )

    code, out = run(["flows", "report", "--project", "DEMO", "--run", "RN1"], capsys)

    assert code == 1
    assert "TR0001" in out


@pytest.mark.usefixtures("env_credentials")
def test_flows_report_exits_zero_when_green(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/RN1",
        {"data": [{"case_id": "TR0001", "status": "Passed"}], "meta": {"last_page": 1}},
    )

    code, _ = run(["flows", "report", "--project", "DEMO", "--run", "RN1"], capsys)

    assert code == 0


@pytest.mark.usefixtures("env_credentials")
def test_cases_runs_lists_the_runs_of_a_case(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/getTestRunlist/C1", [{"testrun_key": "RN1", "testrun": "Nightly"}])

    code, out = run(["cases", "runs", "--case", "C1"], capsys)

    assert code == 0
    assert "Nightly" in out


@pytest.mark.usefixtures("env_credentials")
def test_runs_results_for_release(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/REL1",
        [{"case_id": "TR0001", "status": "Passed"}],
    )

    code, out = run(
        ["runs", "results-for-release", "--project", "DEMO", "--release", "REL1"], capsys
    )

    assert code == 0
    assert "TR0001" in out
    assert fake.last("GET").param("status") is None


# ------------------------------------------------------------------ export
@pytest.mark.usefixtures("env_credentials")
def test_export_writes_a_junit_file(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/vw8Ml",
        {
            "data": [
                {"result_key": "r1", "case_code": "TR0028", "status": "Passed"},
                {"result_key": "r2", "case_code": "TR0029", "status": "Failed"},
            ],
            "meta": {"last_page": 1},
        },
    )
    target = tmp_path / "vw8Ml.xml"

    code, out = run(["export", "--project", "DEMO", "--run", "vw8Ml", "--out", str(target)], capsys)

    assert code == 0
    assert target.exists()
    assert "2 test(s)" in out
    assert "TR0028" in target.read_text()


@pytest.mark.usefixtures("env_credentials")
def test_export_to_stdout(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/vw8Ml",
        {"data": [{"result_key": "r1", "case_code": "TR0028", "status": "Passed"}]},
    )

    code, out = run(["export", "--project", "DEMO", "--run", "vw8Ml", "--out", "-"], capsys)

    assert code == 0
    assert out.startswith("<?xml")


@pytest.mark.usefixtures("env_credentials")
def test_export_refuses_an_empty_run(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add("GET", "/testRunResults/DEMO/vw8Ml", {"data": []})
    code, out = run(["export", "--project", "DEMO", "--run", "vw8Ml"], capsys)
    assert code == 2
    assert "no results to export" in out


# ------------------------------------------------------------- attachments
@pytest.mark.usefixtures("env_credentials")
def test_attachments_list(fake: FakeQATouch, capsys: typing.Any) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/vw8Ml",
        {
            "data": [
                {
                    "result_key": "r1",
                    "attachments": [{"name": "shot.png", "url": "/files/shot.png", "size": 10}],
                }
            ],
            "meta": {"last_page": 1},
        },
    )

    code, out = run(["attachments", "list", "--project", "DEMO", "--run", "vw8Ml"], capsys)

    assert code == 0
    assert "shot.png" in out
    assert "/files/shot.png" in out


@pytest.mark.usefixtures("env_credentials")
def test_attachments_download(fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any) -> None:
    fake.add_raw("GET", "/files/shot.png", b"png-bytes")

    code, _ = run(
        ["attachments", "download", f"{fake.url}files/shot.png", "--out", str(tmp_path)], capsys
    )

    assert code == 0
    assert (tmp_path / "shot.png").read_bytes() == b"png-bytes"


@pytest.mark.usefixtures("env_credentials")
def test_attachments_upload_to_a_result(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    fake.add("POST", "/testRunResults/add/results", {"success": True})
    shot = tmp_path / "shot.png"
    shot.write_bytes(b"bytes")

    code, _ = run(
        [
            "attachments",
            "upload",
            "--project",
            "DEMO",
            "--run",
            "vw8Ml",
            "--result",
            "r1",
            "--status",
            "failed",
            "--file",
            str(shot),
        ],
        capsys,
    )

    assert code == 0
    assert 'filename="shot.png"' in fake.last("POST").text


@pytest.mark.usefixtures("env_credentials")
def test_attachments_upload_dry_run_sends_nothing(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    shot = tmp_path / "shot.png"
    shot.write_bytes(b"bytes")

    code, out = run(
        [
            "attachments",
            "upload",
            "--project",
            "DEMO",
            "--run",
            "vw8Ml",
            "--result",
            "r1",
            "--status",
            "failed",
            "--file",
            str(shot),
            "--dry-run",
        ],
        capsys,
    )

    assert code == 0
    assert "would upload 1 file(s)" in out
    assert fake.calls("POST") == []


@pytest.mark.usefixtures("env_credentials")
def test_attachments_upload_to_a_case_explains_the_gap(
    fake: FakeQATouch, capsys: typing.Any, tmp_path: typing.Any
) -> None:
    shot = tmp_path / "shot.png"
    shot.write_bytes(b"bytes")

    code, out = run(
        [
            "attachments",
            "upload",
            "--target",
            "case",
            "--project",
            "DEMO",
            "--case",
            "CASEaSaD",
            "--file",
            str(shot),
        ],
        capsys,
    )

    assert code == 2
    assert "no endpoint" in out
