"""Where credentials come from, and in which order."""

from __future__ import annotations

import json
import os
import stat
import typing

import pytest

from pyqatouch.config import (
    config_path,
    load_settings,
    parse_env_file,
    read_config,
    write_profile,
)
from pyqatouch.exceptions import QATouchConfigError


def test_environment_is_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QATOUCH_DOMAIN", "acme")
    monkeypatch.setenv("QATOUCH_API_TOKEN", "tok")
    monkeypatch.setenv("QATOUCH_RATE_LIMIT", "12")

    settings = load_settings()
    assert settings.domain == "acme"
    assert settings.api_token == "tok"
    assert settings.rate_limit == 12
    assert settings.source == "environment"


def test_flags_beat_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QATOUCH_DOMAIN", "from-env")
    monkeypatch.setenv("QATOUCH_API_TOKEN", "env-token")

    settings = load_settings(domain="from-flag", api_token="flag-token")
    assert settings.domain == "from-flag"
    assert settings.api_token == "flag-token"
    assert settings.source == "flags"


def test_env_file_is_used_when_the_environment_is_empty(tmp_path: typing.Any) -> None:
    env_file = os.path.join(str(tmp_path), "custom.env")
    with open(env_file, "w", encoding="utf-8") as handle:
        handle.write("# comment\nQATOUCH_DOMAIN=file-domain\nQATOUCH_API_TOKEN='file-token'\n")

    settings = load_settings(env_file=env_file)
    assert settings.domain == "file-domain"
    assert settings.api_token == "file-token"


def test_profile_from_the_config_file(tmp_path: typing.Any) -> None:
    path = write_profile(
        "work",
        domain="acme.qatouch.com",
        api_token="file-token",
        base_url="https://example.test/api/v1/",
        rate_limit=30,
        path=os.path.join(str(tmp_path), "config.json"),
    )
    assert path.exists()

    settings = load_settings(profile="work", config_file=path)
    assert settings.domain == "acme"
    assert settings.api_token == "file-token"
    assert settings.base_url == "https://example.test/api/v1/"
    assert settings.rate_limit == 30
    assert settings.profile == "work"


def test_the_first_profile_becomes_the_default(tmp_path: typing.Any) -> None:
    path = write_profile(
        "work", domain="acme", api_token="t", path=os.path.join(str(tmp_path), "config.json")
    )
    data = read_config(path)
    assert data["default_profile"] == "work"

    settings = load_settings(config_file=path)
    assert settings.profile == "work"


def test_write_profile_is_owner_only(tmp_path: typing.Any) -> None:
    path = write_profile(
        "work", domain="acme", api_token="t", path=os.path.join(str(tmp_path), "config.json")
    )
    mode = stat.S_IMODE(path.stat().st_mode)
    assert mode == 0o600


def test_two_profiles_coexist(tmp_path: typing.Any) -> None:
    path = os.path.join(str(tmp_path), "config.json")
    write_profile("one", domain="a", api_token="1", path=path)
    write_profile("two", domain="b", api_token="2", path=path)

    data = read_config(path)
    assert set(data["profiles"]) == {"one", "two"}
    assert load_settings(profile="two", config_file=path).domain == "b"


def test_config_path_honours_xdg(tmp_path: typing.Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert str(config_path()).startswith(str(tmp_path / "xdg"))
    assert config_path().name == "config.json"

    monkeypatch.setenv("PYQATOUCH_CONFIG", str(tmp_path / "elsewhere.json"))
    assert config_path().name == "elsewhere.json"


def test_validate_reports_what_is_missing() -> None:
    with pytest.raises(QATouchConfigError, match="domain"):
        load_settings(domain="", api_token="tok").validate()
    with pytest.raises(QATouchConfigError, match="api-token"):
        load_settings(domain="acme", api_token="").validate()


def test_invalid_rate_limit_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QATOUCH_RATE_LIMIT", "fast")
    with pytest.raises(QATouchConfigError, match="rate limit"):
        load_settings()


def test_parse_env_file_handles_noise(tmp_path: typing.Any) -> None:
    path = os.path.join(str(tmp_path), ".env")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(
            "\n".join(
                [
                    "",
                    "# a comment",
                    "export QATOUCH_DOMAIN=acme",
                    'QATOUCH_API_TOKEN="quoted"',
                    "NO_EQUALS_HERE",
                    "QATOUCH_BASE_URL=https://x/api/v1/",
                ]
            )
        )
    values = parse_env_file(path)
    assert values["QATOUCH_DOMAIN"] == "acme"
    assert values["QATOUCH_API_TOKEN"] == "quoted"
    assert values["QATOUCH_BASE_URL"] == "https://x/api/v1/"
    assert "NO_EQUALS_HERE" not in values


def test_missing_env_file_is_empty(tmp_path: typing.Any) -> None:
    assert parse_env_file(os.path.join(str(tmp_path), "nope.env")) == {}


def test_corrupt_config_file_is_reported(tmp_path: typing.Any) -> None:
    path = os.path.join(str(tmp_path), "config.json")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("{not json")

    with pytest.raises(QATouchConfigError, match="cannot read"):
        read_config(path)


def test_config_round_trip_is_json(tmp_path: typing.Any) -> None:
    path = write_profile(
        "work", domain="acme", api_token="t", path=os.path.join(str(tmp_path), "config.json")
    )
    assert json.loads(path.read_text())["profiles"]["work"]["domain"] == "acme"


def test_enable_logging_env_turns_on_a_handler_once(monkeypatch: pytest.MonkeyPatch) -> None:
    import logging

    from pyqatouch import QATouch
    from pyqatouch.utils import pyqatouch_logger

    before = list(pyqatouch_logger.handlers)
    pyqatouch_logger.handlers[:] = [logging.NullHandler()]  # other tests may have configured it
    level = pyqatouch_logger.level
    propagate = pyqatouch_logger.propagate
    try:
        monkeypatch.setenv("PYQATOUCH_ENABLE_LOGGING", "true")
        monkeypatch.setenv("PYQATOUCH_LOG_LEVEL", "DEBUG")
        QATouch(domain="acme", api_token="t").close()
        QATouch(domain="acme", api_token="t").close()
        real = [h for h in pyqatouch_logger.handlers if not isinstance(h, logging.NullHandler)]
        assert len(real) == 1
        assert pyqatouch_logger.level == logging.DEBUG
    finally:
        pyqatouch_logger.handlers[:] = before
        pyqatouch_logger.setLevel(level)
        pyqatouch_logger.propagate = propagate


def test_logging_stays_off_without_the_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    import logging

    from pyqatouch import QATouch
    from pyqatouch.utils import pyqatouch_logger

    monkeypatch.delenv("PYQATOUCH_ENABLE_LOGGING", raising=False)
    before = list(pyqatouch_logger.handlers)
    pyqatouch_logger.handlers[:] = [logging.NullHandler()]
    try:
        QATouch(domain="acme", api_token="t").close()
        assert all(isinstance(h, logging.NullHandler) for h in pyqatouch_logger.handlers)
    finally:
        pyqatouch_logger.handlers[:] = before
