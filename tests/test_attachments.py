"""Attachments: uploads the API supports, plus listing and downloading."""

from __future__ import annotations

import pathlib

import pytest

from pyqatouch import QATouch
from pyqatouch.exceptions import QATouchAPIError, QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.attachments import Attachment, find_attachments
from tests.fake_server import FakeQATouch

PNG = b"\x89PNG\r\n\x1a\n not really a png, but bytes"


@pytest.fixture
def evidence(tmp_path: pathlib.Path) -> pathlib.Path:
    path = tmp_path / "shot.png"
    path.write_bytes(PNG)
    return path


# ------------------------------------------------------------------ uploads
def test_upload_to_result_sends_multipart_files(
    client: QATouch, fake: FakeQATouch, evidence: pathlib.Path
) -> None:
    fake.add("POST", "/testRunResults/add/results", {"success": True})

    client.attachments.upload_to_result(
        "DEMO", "vw8Ml", ["r1", "r2"], "failed", [str(evidence)], comments="see the screenshot"
    )

    request = fake.last("POST")
    assert request.route == "/testRunResults/add/results"
    assert request.param("project") == "DEMO"
    assert request.param("test_run") == "vw8Ml"
    assert request.params("run_result[]") == ["r1", "r2"]
    assert request.param("status") == "failed"
    assert request.param("comments") == "see the screenshot"
    assert 'name="file[]"; filename="shot.png"' in request.text
    assert "not really a png" in request.text


def test_upload_to_result_needs_at_least_one_result(
    client: QATouch, evidence: pathlib.Path
) -> None:
    with pytest.raises(QATouchValidationError):
        client.attachments.upload_to_result("DEMO", "vw8Ml", [], "failed", [str(evidence)])


def test_upload_refuses_a_missing_file(client: QATouch, tmp_path: pathlib.Path) -> None:
    with pytest.raises(QATouchValidationError, match="no such file"):
        client.attachments.upload_to_result(
            "DEMO", "vw8Ml", ["r1"], "failed", [str(tmp_path / "nope.png")]
        )


def test_upload_refuses_an_empty_file(client: QATouch, tmp_path: pathlib.Path) -> None:
    empty = tmp_path / "empty.png"
    empty.write_bytes(b"")
    with pytest.raises(QATouchValidationError, match="empty file"):
        client.attachments.upload_to_result("DEMO", "vw8Ml", ["r1"], "failed", [str(empty)])


def test_upload_to_defect(client: QATouch, fake: FakeQATouch, evidence: pathlib.Path) -> None:
    fake.add("POST", "/defects", {"success": True, "defect_key": "D1"})

    client.attachments.upload_to_defect("DEMO", "High", "refund fails", [str(evidence)])

    request = fake.last("POST")
    assert request.route == "/defects"
    assert request.param("issueSummary") == "refund fails"
    assert 'filename="shot.png"' in request.text


def test_upload_to_case_explains_that_the_api_cannot(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError) as caught:
        client.attachments.upload_to_case("DEMO", "CASEaSaD", ["shot.png"])
    message = str(caught.value)
    assert "no endpoint" in message
    assert "testRunResults/add/results" in message
    assert "doc.qatouch.com" in message


# ----------------------------------------------------------------- reading
def test_find_attachments_walks_nested_payloads() -> None:
    payload = {
        "result_key": "r1",
        "attachments": [
            {
                "file_name": "shot.png",
                "file_url": "https://acme.qatouch.com/f/shot.png",
                "size": 42,
            },
            "notes.txt",
        ],
        "history": [{"attachments": {"url": "/files/second.png"}}],
    }
    found = find_attachments(payload, source="run vw8Ml")
    assert [item.name for item in found] == ["shot.png", "notes.txt", "second.png"]
    assert found[0].url == "https://acme.qatouch.com/f/shot.png"
    assert found[0].size == 42
    assert found[2].url == "/files/second.png"
    assert found[0].source == "run vw8Ml"


def test_find_attachments_ignores_an_unrelated_url() -> None:
    payload = {"project_key": "DEMO", "url": "https://example.com/not-a-file"}
    assert find_attachments(payload) == []


def test_list_for_run_reads_the_results(client: QATouch, fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/vw8Ml",
        {
            "data": [
                {"result_key": "r1", "attachments": [{"name": "a.png", "url": "/f/a.png"}]},
                {"result_key": "r2"},
            ],
            "meta": {"last_page": 1},
        },
    )

    found = client.attachments.list_for_run("DEMO", "vw8Ml")

    assert [item.name for item in found] == ["a.png"]
    assert found[0].source == "run vw8Ml"


def test_list_for_run_is_empty_when_nothing_is_attached(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/testRunResults/DEMO/vw8Ml", {"data": [{"result_key": "r1"}]})
    assert client.attachments.list_for_run("DEMO", "vw8Ml") == []


# ---------------------------------------------------------------- download
def test_download_writes_the_file(
    client: QATouch, fake: FakeQATouch, tmp_path: pathlib.Path
) -> None:
    fake.add_raw("GET", "/files/shot.png", PNG, content_type="image/png")

    path = client.attachments.download(f"{fake.url}files/shot.png", tmp_path)

    assert path == tmp_path / "shot.png"
    assert path.read_bytes() == PNG


def test_download_uses_the_server_filename(
    client: QATouch, fake: FakeQATouch, tmp_path: pathlib.Path
) -> None:
    fake.add_raw(
        "GET",
        "/download/1",
        PNG,
        headers={"content-disposition": 'attachment; filename="evidence.png"'},
    )

    path = client.attachments.download(f"{fake.url}download/1", tmp_path)

    assert path.name == "evidence.png"


def test_download_does_not_overwrite_an_existing_file(
    client: QATouch, fake: FakeQATouch, tmp_path: pathlib.Path
) -> None:
    fake.add_raw("GET", "/files/shot.png", PNG)
    (tmp_path / "shot.png").write_bytes(b"older")

    path = client.attachments.download(f"{fake.url}files/shot.png", tmp_path)

    assert path.name == "shot-1.png"
    assert (tmp_path / "shot.png").read_bytes() == b"older"


def test_download_sends_the_token_only_to_qatouch(
    client: QATouch, fake: FakeQATouch, tmp_path: pathlib.Path
) -> None:
    fake.add_raw("GET", "/files/shot.png", PNG)
    foreign = FakeQATouch().start()
    try:
        foreign.add_raw("GET", "/files/shot.png", PNG)

        client.attachments.download(f"{fake.url}files/shot.png", tmp_path, filename="own.png")
        client.attachments.download(f"{foreign.url}files/shot.png", tmp_path, filename="other.png")

        assert fake.last("GET").headers.get("api-token") == "secret-token"
        assert "api-token" not in foreign.last("GET").headers
        assert "domain" not in foreign.last("GET").headers
    finally:
        foreign.stop()


def test_download_refuses_a_non_http_url(client: QATouch, tmp_path: pathlib.Path) -> None:
    with pytest.raises(QATouchValidationError, match="only http"):
        client.attachments.download("file:///etc/passwd", tmp_path)


def test_download_reports_an_error_status(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/files/missing.png", {"error": "gone"}, status=404)
    with pytest.raises(QATouchAPIError) as caught:
        client.attachments.download(f"{fake.url}files/missing.png")
    assert caught.value.status_code == 404


def test_download_all_skips_references_without_a_url(
    client: QATouch, fake: FakeQATouch, tmp_path: pathlib.Path
) -> None:
    fake.add_raw("GET", "/files/a.png", PNG)
    written = client.attachments.download_all(
        [
            Attachment(name="a.png", url=f"{fake.url}files/a.png"),
            Attachment(name="b.png", url=None),
        ],
        tmp_path,
    )
    assert [path.name for path in written] == ["a.png"]


def test_attachment_serialises_to_a_dict() -> None:
    attachment = Attachment(name="a.png", url="/f/a.png", size=10, source="run vw8Ml")
    assert attachment.to_dict() == {
        "name": "a.png",
        "url": "/f/a.png",
        "size": 10,
        "source": "run vw8Ml",
    }


def test_the_section_is_registered_on_the_client(client: QATouch) -> None:
    assert client.attachments.name == "attachments"
    assert client.attachments._qatouch is client


def test_records_from_payloads_still_work() -> None:
    """``find_attachments`` accepts a :class:`Record` as well as a dict."""
    record = Record({"attachments": [{"filename": "x.log"}]})
    assert [item.name for item in find_attachments(record)] == ["x.log"]
