"""Shared fixtures: a fake QA Touch API and a client pointed at it."""

from __future__ import annotations

import os
import typing

import pytest

from pyqatouch import QATouch
from tests.fake_server import FakeQATouch

ENV_VARS = (
    "QATOUCH_DOMAIN",
    "QATOUCH_API_TOKEN",
    "QATOUCH_BASE_URL",
    "QATOUCH_RATE_LIMIT",
    "QATOUCH_PROFILE",
    "PYQATOUCH_CONFIG",
    "PYQATOUCH_ENABLE_LOGGING",
    "PYQATOUCH_LOG_LEVEL",
)


@pytest.fixture(autouse=True)
def isolated_environment(tmp_path: typing.Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the developer's own credentials and config out of the tests."""
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def fake() -> typing.Iterator[FakeQATouch]:
    server = FakeQATouch().start()
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def client(fake: FakeQATouch) -> typing.Iterator[QATouch]:
    instance = QATouch(
        domain="acme",
        api_token="secret-token",
        base_url=fake.url,
        rate_limit=1000,
        max_retries=0,
        backoff_factor=0.0,
    )
    try:
        yield instance
    finally:
        instance.close()


@pytest.fixture
def env_credentials(fake: FakeQATouch, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the CLI at the fake server through the environment."""
    monkeypatch.setenv("QATOUCH_DOMAIN", "acme")
    monkeypatch.setenv("QATOUCH_API_TOKEN", "secret-token")
    monkeypatch.setenv("QATOUCH_BASE_URL", fake.url)


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip the live tests unless real credentials are present."""
    if os.environ.get("QATOUCH_DOMAIN") and os.environ.get("QATOUCH_API_TOKEN"):
        return
    skip_live = pytest.mark.skip(reason="needs QATOUCH_DOMAIN and QATOUCH_API_TOKEN")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip_live)
