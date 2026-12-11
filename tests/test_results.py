"""Run result updates: the four endpoints, chunking and dry runs."""

from __future__ import annotations

import json
import os

import pytest

from pyqatouch import QATouch
from pyqatouch.exceptions import QATouchValidationError
from tests.fake_server import FakeQATouch


def test_update_status_uses_the_slug(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("PATCH", "/testRunResults/status", {"success": True})
    client.results.update_status("DEMO", "T1", "RR1", "Not Applicable", comments="n/a here")

    request = fake.last("PATCH")
    assert request.param("status") == "not-applicable"
    assert request.param("project") == "DEMO"
    assert request.param("test_run") == "T1"
    assert request.param("run_result") == "RR1"
    assert request.param("comments") == "n/a here"


def test_bulk_update_sets_one_status_for_all(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("PATCH", "/bulkupdate", {"success": True})
    client.results.bulk_update("DEMO", "T1", "blocked")

    request = fake.last("PATCH")
    assert request.param("status") == "blocked"
    assert request.param("test_run") == "T1"


def test_update_by_case_code_strips_the_tr_prefix(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})
    client.results.update_by_case_code("DEMO", "T1", [("TR0028", "passed")], comments="nightly")

    request = fake.last("PATCH")
    payload = json.loads(request.param("result") or "{}")
    # the docs show TR0028 -> 28: prefix and padding both go
    assert payload == {"0": {"case": "28", "status": 1}}
    assert request.param("comments") == "nightly"


def test_update_by_tr_code_adds_the_prefix(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testRunResults/testrun/code", {"success": True})
    client.results.update_by_tr_code("DEMO", "T1", [("28", "failed")])

    payload = json.loads(fake.last("POST").param("result") or "{}")
    assert payload == {"0": {"case": "TR28", "status": 5}}


def test_update_by_case_key_keeps_the_key(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/runresult/updatestatus/multiple", {"success": True})
    client.results.update_by_case_key("DEMO", "T1", [{"case": "C1", "status": "passed"}])

    payload = json.loads(fake.last("POST").param("cases") or "{}")
    assert payload == {"0": {"case": "C1", "status": 1}}


def test_add_results_sends_files_and_metadata(
    client: QATouch, fake: FakeQATouch, tmp_path: object
) -> None:
    shot = os.path.join(str(tmp_path), "failure.png")
    with open(shot, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n")

    fake.add("POST", "/testRunResults/add/results", {"success": True})
    client.results.add_results(
        "DEMO",
        "failed",
        "T1",
        ["RR1", "RR2"],
        files_paths=[shot],
        comments="see shot",
        time_spent="00:00:30",
    )

    request = fake.last("POST")
    assert request.params("run_result[]") == ["RR1", "RR2"]
    assert request.param("status") == "failed"
    assert request.param("time_spent") == "00:00:30"
    assert "failure.png" in request.text
    assert "multipart/form-data" in request.headers["content-type"]


def test_add_results_without_files_is_a_plain_post(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("POST", "/testRunResults/add/results", {"success": True})
    client.results.add_results("DEMO", "passed", "T1", ["RR1"])
    content_type = fake.last("POST").headers.get("content-type", "")
    assert not content_type.startswith("multipart/form-data")


def test_add_results_needs_a_result_key(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.results.add_results("DEMO", "passed", "T1", [])


def test_update_steps(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("PATCH", "/testRunResults/steps/status", {"success": True})
    client.results.update_steps("DEMO", "T1", ["S1", "S2"], "failed", comments="step 2 broke")

    request = fake.last("PATCH")
    assert request.params("result_step[]") == ["S1", "S2"]
    assert request.param("status") == "failed"


def test_update_steps_needs_a_step(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError):
        client.results.update_steps("DEMO", "T1", [], "failed")


def test_push_results_chunks_the_batch(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})
    results = [(f"TR{i:04d}", "passed") for i in range(1, 6)]

    responses = client.results.push_results("DEMO", "T1", results, chunk_size=2)

    assert len(responses) == 3
    assert len(fake.calls("PATCH")) == 3
    first = json.loads(fake.calls("PATCH")[0].param("result") or "{}")
    assert first == {"0": {"case": "1", "status": 1}, "1": {"case": "2", "status": 1}}


def test_push_results_dry_run_sends_nothing(client: QATouch, fake: FakeQATouch) -> None:
    payloads = client.results.push_results(
        "DEMO", "T1", [("TR0028", "passed"), ("TR0029", "failed")], dry_run=True
    )
    # the status ids are still resolved (one read), but nothing is written
    assert fake.calls("PATCH") == []
    assert fake.calls("POST") == []
    assert payloads == [{"0": {"case": "28", "status": 1}, "1": {"case": "29", "status": 5}}]


def test_push_results_accepts_mappings_and_records(client: QATouch, fake: FakeQATouch) -> None:
    from pyqatouch.models import Record

    fake.add("PATCH", "/testRunResults/status/multiple", {"success": True})
    client.results.push_results(
        "DEMO",
        "T1",
        [{"case": "TR1", "status": "passed"}, Record({"case_id": "TR2", "status": "blocked"})],
    )
    payload = json.loads(fake.last("PATCH").param("result") or "{}")
    assert payload == {"0": {"case": "1", "status": 1}, "1": {"case": "2", "status": 3}}


def test_push_results_rejects_bad_input(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError, match="identifier"):
        client.results.push_results("DEMO", "T1", [("TR1", "passed")], identifier="guess")
    with pytest.raises(QATouchValidationError, match="no results"):
        client.results.push_results("DEMO", "T1", [])
    with pytest.raises(QATouchValidationError, match="case identifier"):
        client.results.push_results("DEMO", "T1", [("", "passed")])
    with pytest.raises(QATouchValidationError, match="cannot read"):
        client.results.push_results("DEMO", "T1", ["TR1=passed"])


def test_describe_explains_a_result_set(client: QATouch) -> None:
    described = client.results.describe([("TR0028", "passed"), {"case": "TR0029", "status": 5}])
    assert described == [
        {"case": "TR0028", "status": "passed", "status_id": 1},
        {"case": "TR0029", "status": "failed", "status_id": 5},
    ]


def test_push_results_refuses_to_report_a_push_that_did_not_land(
    client: QATouch, fake: FakeQATouch
) -> None:
    """The instance answers 200 for a case that is not in the run."""
    fake.add("PATCH", "/testRunResults/status/multiple", {"success": "msg"})
    fake.add("GET", "/testRunResults/DEMO/T1", [{"case_code": "TR0028", "status": "Passed"}])

    with pytest.raises(QATouchValidationError, match="TR0029"):
        client.results.push_results("DEMO", "T1", [("TR0028", "passed"), ("TR0029", "passed")])
