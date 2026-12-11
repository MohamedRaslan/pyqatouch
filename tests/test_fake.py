"""The local fake QA Touch: the client, the CLI and the async client run against it."""

from __future__ import annotations

import asyncio
import json
import socket
import typing

import pytest

from pyqatouch import AsyncQATouch, QATouch
from pyqatouch.cli.main import main
from pyqatouch.exceptions import QATouchAuthError, QATouchNotFoundError
from pyqatouch.fake import FakeServer, Store, build_demo_store
from pyqatouch.fake.server import main as fake_main


@pytest.fixture
def demo() -> typing.Iterator[FakeServer]:
    with FakeServer(port=0) as server:
        yield server


@pytest.fixture
def qa(demo: FakeServer) -> typing.Iterator[QATouch]:
    client = QATouch(
        domain="demo", api_token="demo-token", base_url=demo.url, rate_limit=0, max_retries=0
    )
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def cli_env(demo: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QATOUCH_DOMAIN", "demo")
    monkeypatch.setenv("QATOUCH_API_TOKEN", "demo-token")
    monkeypatch.setenv("QATOUCH_BASE_URL", demo.url)


# -- the data -----------------------------------------------------------------
def test_seed_has_projects_cases_and_runs() -> None:
    store = build_demo_store()
    assert set(store.projects) == {"PAY", "SHOP", "MOB"}
    assert len(store.cases["PAY"]) > 50  # enough to paginate
    assert len(store.runs["PAY"]) == 3
    statuses = {r["status"] for run in store.runs["PAY"].values() for r in run["results"]}
    assert {"Passed", "Failed", "Blocked", "Untested"} <= statuses


def test_seed_is_deterministic() -> None:
    first, second = build_demo_store(), build_demo_store()
    assert [c["case_key"] for c in first.cases["PAY"]] == [
        c["case_key"] for c in second.cases["PAY"]
    ]
    assert list(first.runs["PAY"]) == list(second.runs["PAY"])


def test_empty_server_has_no_projects() -> None:
    with FakeServer(seed=False) as server:
        client = QATouch(domain="demo", api_token="demo-token", base_url=server.url, max_retries=0)
        assert client.projects.get_list() == []
        client.close()


# -- the client ---------------------------------------------------------------
def test_projects_and_counts(qa: QATouch) -> None:
    assert qa.projects.count() == 3
    keys = {p.key for p in qa.projects.get_list()}
    assert keys == {"PAY", "SHOP", "MOB"}


def test_cases_paginate_and_filter(qa: QATouch) -> None:
    every = list(qa.testcases.iter_all("PAY"))
    assert len(every) == qa.testcases.count("PAY") == 69
    manual = list(qa.testcases.iter_all("PAY", mode="manual"))
    assert manual and all(c["mode"] == "manual" for c in manual)
    first_page = qa.testcases.get_list("PAY")
    assert len(first_page) == 50


def test_unknown_project_is_a_404(qa: QATouch) -> None:
    with pytest.raises(QATouchNotFoundError):
        qa.testcases.get_list("NOPE")


def test_run_summary_matches_the_seed(qa: QATouch, demo: FakeServer) -> None:
    red = next(r for r in qa.testruns.get_list("PAY") if r["testrun"] == "Nightly 2026-12-09")
    summary = qa.testruns.summary("PAY", red["testrun_key"])
    assert summary["counts"]["failed"] >= 3
    assert 0 < summary["pass_rate"] < 100


def test_create_run_and_push_results_by_code(qa: QATouch) -> None:
    plan = qa.flows.create_run_from_filter(
        "PAY",
        "Local run",
        __import__("pyqatouch").CaseFilter(modules=["M3"], mode="automation"),
        assign_to=qa.testruns.available_users("PAY")[0]["user_key"],
        release=qa.releases.get_list("PAY")[0]["milestone_key"],
    )
    assert plan.run_key
    results = qa.testruns.get_results("PAY", plan.run_key)
    assert results and all(r["status"] == "Untested" for r in results)
    code = results[0]["case_code"]
    qa.results.push_results("PAY", plan.run_key, [(code, "failed")])
    after = {r["case_code"]: r["status"] for r in qa.testruns.get_results("PAY", plan.run_key)}
    assert after[code] == "Failed"


@pytest.mark.parametrize("identifier", ["code", "tr", "key"])
def test_every_identifier_style_lands(qa: QATouch, identifier: str) -> None:
    run = next(r for r in qa.testruns.get_list("PAY") if r["testrun"].startswith("Release 2.4"))
    untested = [
        r for r in qa.testruns.get_results("PAY", run["testrun_key"]) if r["status"] == "Untested"
    ]
    target = untested[0]
    ident = {"code": target["case_code"], "tr": target["case_code"], "key": target["case_key"]}[
        identifier
    ]
    qa.results.push_results("PAY", run["testrun_key"], [(ident, "passed")], identifier=identifier)
    after = {
        r["result_key"]: r["status"] for r in qa.testruns.get_results("PAY", run["testrun_key"])
    }
    assert after[target["result_key"]] == "Passed"


def test_result_history_records_each_change(qa: QATouch) -> None:
    run = next(r for r in qa.testruns.get_list("PAY") if r["testrun"] == "Nightly 2026-12-09")
    results = qa.testruns.get_results("PAY", run["testrun_key"])
    flapping = next(r for r in results if r["title"].startswith("Refund above"))
    history = qa.testruns.result_history("PAY", run["testrun_key"], flapping["result_key"])
    assert [h["status"] for h in history] == ["Failed", "Passed", "Failed"]


def test_writes_are_remembered(qa: QATouch) -> None:
    created = qa.projects.create("Warehouse")
    assert created["project_key"] in {p.key for p in qa.projects.get_list()}
    module = qa.modules.create("MOB", "Settings")
    case = qa.testcases.create("MOB", module["module_key"], "Dark mode persists")
    assert case["case_code"].startswith("TR")
    defect = qa.defects.create("MOB", "High", "Crash on rotate")
    assert defect["defect_key"]
    assert qa.defects.count("MOB") == 1


def test_defect_attachment_is_counted(qa: QATouch, tmp_path: typing.Any) -> None:
    shot = tmp_path / "screen.png"
    shot.write_bytes(b"\x89PNG demo")
    qa.defects.create("PAY", "Low", "Misaligned badge", files_paths=[str(shot)])
    newest = qa.defects.get_list("PAY")[-1]
    assert newest["attachments"] == 1


# -- the server ---------------------------------------------------------------
def test_wrong_token_is_rejected(demo: FakeServer) -> None:
    client = QATouch(domain="demo", api_token="nope", base_url=demo.url, max_retries=0)
    with pytest.raises(QATouchAuthError):
        client.projects.count()
    client.close()


def test_wrong_domain_is_rejected(demo: FakeServer) -> None:
    client = QATouch(domain="other", api_token="demo-token", base_url=demo.url, max_retries=0)
    with pytest.raises(QATouchAuthError):
        client.projects.count()
    client.close()


def test_rate_limit_answers_429_with_retry_after() -> None:
    import httpx

    with FakeServer(rate_limit=2) as server:
        headers = {"api-token": "demo-token", "domain": "demo"}
        url = f"{server.url}count/allProjects"
        codes = [httpx.get(url, headers=headers).status_code for _ in range(3)]
        assert codes == [200, 200, 429]
        assert httpx.get(url, headers=headers).headers["retry-after"].isdigit()


def test_reset_restores_the_seed(demo: FakeServer, qa: QATouch) -> None:
    qa.projects.create("Scratch")
    assert qa.projects.count() == 4
    import httpx

    assert httpx.post(demo.url.replace("/api/v1/", "/__reset")).status_code == 200
    assert qa.projects.count() == 3


def test_health_needs_no_credentials(demo: FakeServer) -> None:
    import httpx

    body = httpx.get(demo.url.replace("/api/v1/", "/health")).json()
    assert body["status"] == "ok"


def test_fake_cli_entry_point_parses_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    started: dict[str, typing.Any] = {}

    def fake_serve(self: FakeServer) -> None:
        started.update(port=self.port, token=self.token, seeded=self.seeded)

    monkeypatch.setattr(FakeServer, "serve_forever", fake_serve)
    assert fake_main(["--port", "0", "--token", "abc", "--empty"]) == 0
    assert started == {"port": started["port"], "token": "abc", "seeded": False}


# -- the CLI and the async client ---------------------------------------------
def test_cli_runs_end_to_end(cli_env: None, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["doctor"]) == 0
    assert main(["projects", "list", "--json"]) == 0
    out = capsys.readouterr().out
    assert '"PAY"' in out


def test_cli_report_exits_1_on_a_red_run(cli_env: None, qa: QATouch) -> None:
    red = next(r for r in qa.testruns.get_list("PAY") if r["testrun"] == "Nightly 2026-12-09")
    green = next(r for r in qa.testruns.get_list("PAY") if r["testrun"] == "Nightly 2026-12-08")
    assert main(["flows", "report", "--project", "PAY", "--run", red["testrun_key"]]) == 1
    assert main(["flows", "report", "--project", "PAY", "--run", green["testrun_key"]]) == 0


def test_cli_bad_token_keeps_the_error_exit_code(
    demo: FakeServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QATOUCH_DOMAIN", "demo")
    monkeypatch.setenv("QATOUCH_API_TOKEN", "wrong")
    monkeypatch.setenv("QATOUCH_BASE_URL", demo.url)
    assert main(["projects", "list"]) == 1


def test_cli_junit_round_trip(cli_env: None, qa: QATouch, tmp_path: typing.Any) -> None:
    run = next(r for r in qa.testruns.get_list("PAY") if r["testrun"].startswith("Release 2.4"))
    results = qa.testruns.get_results("PAY", run["testrun_key"])
    target = next(r for r in results if r["status"] == "Untested")
    report = tmp_path / "junit.xml"
    report.write_text(
        '<testsuite><testcase classname="t" name="test_x" time="0.2">'
        f'<properties><property name="qatouch" value="{target["case_code"]}"/></properties>'
        "</testcase></testsuite>",
        encoding="utf-8",
    )
    code = main(["junit", "push", str(report), "--project", "PAY", "--run", run["testrun_key"]])
    assert code == 0
    exported = tmp_path / "out.xml"
    assert (
        main(["export", "--project", "PAY", "--run", run["testrun_key"], "--out", str(exported)])
        == 0
    )
    assert target["case_code"] in exported.read_text(encoding="utf-8")


def test_async_client_runs_against_the_fake(demo: FakeServer) -> None:
    async def scenario() -> tuple[int, int, dict[str, typing.Any]]:
        async with AsyncQATouch(
            domain="demo", api_token="demo-token", base_url=demo.url, rate_limit=0
        ) as client:
            projects, cases = await asyncio.gather(
                client.projects.count(), client.testcases.count("PAY")
            )
            runs = await client.testruns.get_list("PAY")
            summary = await client.testruns.summary("PAY", runs[0]["testrun_key"])
            return projects, cases, summary

    projects, cases, summary = asyncio.run(scenario())
    assert (projects, cases) == (3, 69)
    assert summary["total"] > 0


def test_store_handles_requests_without_http() -> None:
    store = Store()
    status, payload = store.handle("GET", "getAllProjects", {})
    assert status == 200 and payload["data"] == []
    status, payload = store.handle("GET", "nothing/here", {})
    assert status == 404 and payload["success"] is False
    status, payload = store.handle("POST", "project", {})
    assert status == 422
    assert json.dumps(payload)


def test_a_busy_port_is_reported_not_raised(capsys: pytest.CaptureFixture[str]) -> None:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        port = int(sock.getsockname()[1])
        assert fake_main(["--host", "127.0.0.1", "--port", str(port)]) == 2
    captured = capsys.readouterr()
    assert f"port {port} is in use, pick another with --port" in captured.err
