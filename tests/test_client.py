"""The transport layer: headers, URL joining, errors, retries."""

from __future__ import annotations

import typing

import pytest

from pyqatouch import (
    QATouch,
    QATouchAPIError,
    QATouchAuthError,
    QATouchConfigError,
    QATouchConnectionError,
    QATouchNotFoundError,
    QATouchRateLimitError,
    QATouchServerError,
)
from tests.fake_server import FakeQATouch


def make_client(fake: FakeQATouch, **kwargs: typing.Any) -> QATouch:
    options = {
        "domain": "acme",
        "api_token": "secret-token",
        "base_url": fake.url,
        "rate_limit": 1000,
        "max_retries": 0,
        "backoff_factor": 0.0,
    }
    options.update(kwargs)
    return QATouch(**options)


def test_headers_carry_the_domain_and_token(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])
    client.projects.get_list()

    request = fake.last("GET")
    assert request.headers["domain"] == "acme"
    assert request.headers["api-token"] == "secret-token"
    assert request.headers["user-agent"].startswith("QA Touch Python Client/V")


def test_base_url_keeps_the_api_prefix(fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", [])
    with make_client(fake, base_url=fake.url.rstrip("/")) as client:
        client.projects.get_list()
    assert fake.last("GET").path == "/api/v1/getAllProjects"


def test_settings_are_validated() -> None:
    with pytest.raises(QATouchConfigError, match="domain"):
        QATouch(domain="", api_token="token")


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, QATouchAuthError),
        (403, QATouchAuthError),
        (404, QATouchNotFoundError),
        (429, QATouchRateLimitError),
        (500, QATouchServerError),
        (502, QATouchServerError),
    ],
)
def test_status_codes_map_to_errors(
    fake: FakeQATouch, status: int, error: type[QATouchAPIError]
) -> None:
    fake.add("GET", "/getAllProjects", {"message": "nope"}, status=status)
    with make_client(fake) as client, pytest.raises(error) as excinfo:
        client.projects.get_list()

    assert excinfo.value.status_code == status
    assert excinfo.value.message == "nope"
    assert "GET" in str(excinfo.value)


def test_error_payload_is_preserved(fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", {"error_msg": "bad token"}, status=401)
    with make_client(fake) as client, pytest.raises(QATouchAuthError) as excinfo:
        client.projects.get_list()
    assert excinfo.value.payload == {"error_msg": "bad token"}
    assert excinfo.value.message == "bad token"


def test_success_false_is_an_error(fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", {"success": False, "error_msg": "quota"})
    with make_client(fake) as client, pytest.raises(QATouchAPIError, match="quota"):
        client.projects.get_list()


def test_get_is_retried_on_a_server_error(fake: FakeQATouch) -> None:
    calls = {"count": 0}

    def handler(request: typing.Any) -> tuple[int, typing.Any]:
        calls["count"] += 1
        if calls["count"] == 1:
            return 503, {"message": "try again"}
        return 200, [{"project_key": "DEMO"}]

    fake.add_handler("GET", "/getAllProjects", handler)
    with make_client(fake, max_retries=2) as client:
        projects = client.projects.get_list()

    assert [project.key for project in projects] == ["DEMO"]
    assert calls["count"] == 2


def test_post_is_not_retried_on_a_server_error(fake: FakeQATouch) -> None:
    """A failed write may still have landed, so we do not repeat it blindly."""
    fake.add("POST", "/project", {"message": "boom"}, status=500)
    with make_client(fake, max_retries=2) as client, pytest.raises(QATouchServerError):
        client.projects.create("New project")
    assert len(fake.calls("POST")) == 1


def test_post_is_retried_when_throttled(fake: FakeQATouch) -> None:
    calls = {"count": 0}

    def handler(request: typing.Any) -> tuple[int, typing.Any]:
        calls["count"] += 1
        if calls["count"] == 1:
            return 429, {"message": "slow down"}
        return 200, {"project_key": "NEW"}

    fake.add_handler("POST", "/project", handler)
    with make_client(fake, max_retries=1) as client:
        project = client.projects.create("New project")

    assert project.key == "NEW"
    assert calls["count"] == 2


def test_connection_failure_becomes_a_qatouch_error() -> None:
    with (
        QATouch(
            domain="acme",
            api_token="token",
            base_url="http://127.0.0.1:1/api/v1/",
            max_retries=0,
            timeout=1.0,
        ) as client,
        pytest.raises(QATouchConnectionError),
    ):
        client.projects.get_list()


def test_context_manager_closes_the_session(fake: FakeQATouch) -> None:
    client = make_client(fake)
    with client as entered:
        assert entered is client
    assert client.http_client.is_closed is True


def test_repr_hides_the_token(client: QATouch) -> None:
    assert "secret-token" not in repr(client)
    assert "acme" in repr(client)


def test_ping_hits_the_project_count(fake: FakeQATouch) -> None:
    fake.add("GET", "/count/allProjects", {"count": 2})
    with make_client(fake) as client:
        assert client.ping() is True
    assert fake.last("GET").route == "/count/allProjects"


def test_raw_request_returns_the_decoded_payload(fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", {"anything": [1, 2]})
    with make_client(fake) as client:
        assert client.request("GET", "getAllProjects") == {"anything": [1, 2]}
