"""The docs and the Docker files cannot drift from the code they describe."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_NAME = re.compile(r'["\']((?:PY)?QATOUCH_[A-Z_]+|PYQATOUCH_[A-Z_]+)["\']')


def _env_names_in_source() -> set[str]:
    names: set[str] = set()
    for path in (ROOT / "src" / "pyqatouch").rglob("*.py"):
        names.update(ENV_NAME.findall(path.read_text(encoding="utf-8")))
    return names


def test_every_environment_variable_in_the_code_is_documented() -> None:
    documented = (ROOT / "docs" / "configuration.md").read_text(encoding="utf-8")
    missing = sorted(n for n in _env_names_in_source() if n not in documented)
    assert not missing, f"undocumented environment variables: {missing}"


def test_the_readme_points_at_the_reference() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/configuration.md" in readme
    assert "pyqatouch demo" in readme


def test_env_example_lists_every_variable() -> None:
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for name in ("QATOUCH_DOMAIN", "QATOUCH_API_TOKEN", "QATOUCH_BASE_URL", "QATOUCH_RATE_LIMIT"):
        assert name in example


def test_compose_publishes_the_fake_on_loopback_only() -> None:
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert '"127.0.0.1:' in compose
    assert "0.0.0.0:" not in compose
    assert "http://fake:8080/api/v1/" in compose
    assert "service_healthy" in compose


def test_every_compose_fake_variable_is_a_real_setting() -> None:
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    used = set(re.findall(r"PYQATOUCH_FAKE_[A-Z_]+", compose))
    known = _env_names_in_source() | {"PYQATOUCH_FAKE_PUBLISHED_PORT"}
    assert used <= known, sorted(used - known)


def test_dockerfile_runs_the_fake_and_stays_local() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert '"pyqatouch.fake"' in dockerfile
    assert "/health" in dockerfile
    assert "USER pyqatouch" in dockerfile
    assert "push" not in dockerfile.lower().replace("nothing here is published", "")
