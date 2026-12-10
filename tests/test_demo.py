"""``pyqatouch demo``: the tour finishes, and it leaves the environment as it found it."""

from __future__ import annotations

import os

import pytest

from pyqatouch.cli.main import main
from pyqatouch.fake import FakeServer


def test_tour_runs_to_the_end_and_cleans_up(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "Nothing leaves this machine" in out
    assert "# 9. The same client, awaitable" in out
    assert "Done." in out
    for name in ("QATOUCH_DOMAIN", "QATOUCH_API_TOKEN", "QATOUCH_BASE_URL"):
        assert name not in os.environ


def test_tour_leaves_existing_environment_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QATOUCH_DOMAIN", "mine")
    assert main(["demo"]) == 0
    assert os.environ["QATOUCH_DOMAIN"] == "mine"


def test_serve_prints_the_variables(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    served: list[FakeServer] = []
    monkeypatch.setattr(FakeServer, "serve_forever", lambda self: served.append(self))
    assert main(["demo", "--serve"]) == 0
    out = capsys.readouterr().out
    assert "export QATOUCH_API_TOKEN=demo-token" in out
    assert "QATOUCH_BASE_URL=http://127.0.0.1:" in out
    assert len(served) == 1


def test_demo_does_not_touch_the_exit_codes(monkeypatch: pytest.MonkeyPatch) -> None:
    """The documented contract stays: 0 ok, 1 API said no, 2 bad input."""
    monkeypatch.delenv("QATOUCH_DOMAIN", raising=False)
    monkeypatch.delenv("QATOUCH_API_TOKEN", raising=False)
    assert main(["doctor"]) == 2
    with FakeServer() as server:
        monkeypatch.setenv("QATOUCH_DOMAIN", "demo")
        monkeypatch.setenv("QATOUCH_API_TOKEN", "bad")
        monkeypatch.setenv("QATOUCH_BASE_URL", server.url)
        assert main(["doctor"]) == 1
