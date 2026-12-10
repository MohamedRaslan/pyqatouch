"""Where the CLI and the client find the domain and api-token.

Resolution order, highest first:

1. values passed on the command line / to the constructor;
2. environment variables (``QATOUCH_DOMAIN``, ``QATOUCH_API_TOKEN``,
   ``QATOUCH_BASE_URL``, ``QATOUCH_RATE_LIMIT``, ``QATOUCH_PROFILE``);
3. a ``.env`` file (``--env-file``, or ``.env`` in the current directory);
4. the selected profile in ``~/.config/pyqatouch/config.json``.
"""

from __future__ import annotations

import contextlib
import json
import os
import stat
import typing
from dataclasses import dataclass, field
from pathlib import Path

from pyqatouch.exceptions import QATouchConfigError
from pyqatouch.utils import (
    DEFAULT_RATE_LIMIT,
    ENV_API_TOKEN,
    ENV_BASE_URL,
    ENV_DOMAIN,
    ENV_PROFILE,
    ENV_RATE_LIMIT,
    QATOUCH_API_END_POINT,
    normalize_domain,
)

CONFIG_ENV = "PYQATOUCH_CONFIG"
DEFAULT_PROFILE = "default"


def config_path(explicit: str | Path | None = None) -> Path:
    """Location of the JSON config file."""
    if explicit:
        return Path(explicit).expanduser()
    from_env = os.environ.get(CONFIG_ENV)
    if from_env:
        return Path(from_env).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "pyqatouch" / "config.json"


def read_config(path: str | Path | None = None) -> dict[str, typing.Any]:
    """Read the config file, returning ``{}`` when it does not exist."""
    resolved = config_path(path)
    if not resolved.exists():
        return {}
    try:
        return json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise QATouchConfigError(f"cannot read {resolved}: {exc}") from exc


def write_profile(
    name: str,
    *,
    domain: str,
    api_token: str,
    base_url: str | None = None,
    rate_limit: int | None = None,
    path: str | Path | None = None,
) -> Path:
    """Create or update one profile, and make the file owner-only."""
    resolved = config_path(path)
    data = read_config(resolved)
    profiles = data.setdefault("profiles", {})
    profile: dict[str, typing.Any] = {
        "domain": normalize_domain(domain),
        "api_token": api_token,
    }
    if base_url:
        profile["base_url"] = base_url
    if rate_limit:
        profile["rate_limit"] = int(rate_limit)
    profiles[name] = profile
    if not data.get("default_profile"):
        data["default_profile"] = name

    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    with contextlib.suppress(OSError):  # pragma: no cover - non-POSIX filesystems
        resolved.chmod(stat.S_IRUSR | stat.S_IWUSR)
    return resolved


def parse_env_file(path: str | Path) -> dict[str, str]:
    """Tiny ``KEY=VALUE`` reader so a ``.env`` file needs no dependency."""
    resolved = Path(path).expanduser()
    values: dict[str, str] = {}
    if not resolved.exists():
        return values
    for raw_line in resolved.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.lower().startswith("export "):
            line = line[len("export ") :]
        key, _, value = line.partition("=")
        value = value.strip().strip("'").strip('"')
        if key.strip():
            values[key.strip()] = value
    return values


@dataclass
class Settings:
    """Everything needed to build a client."""

    domain: str = ""
    api_token: str = ""
    base_url: str = QATOUCH_API_END_POINT
    rate_limit: int = DEFAULT_RATE_LIMIT
    profile: str = DEFAULT_PROFILE
    source: str = "unset"
    extras: dict[str, typing.Any] = field(default_factory=dict)

    def validate(self) -> Settings:
        if not self.domain:
            raise QATouchConfigError(
                "no QA Touch domain configured: set QATOUCH_DOMAIN, pass --domain, "
                "or run `pyqatouch config init`"
            )
        if not self.api_token:
            raise QATouchConfigError(
                "no QA Touch api-token configured: set QATOUCH_API_TOKEN, pass "
                "--api-token, or run `pyqatouch config init`"
            )
        self.domain = normalize_domain(self.domain)
        return self


def load_settings(
    *,
    profile: str | None = None,
    domain: str | None = None,
    api_token: str | None = None,
    base_url: str | None = None,
    rate_limit: int | None = None,
    env_file: str | Path | None = None,
    config_file: str | Path | None = None,
) -> Settings:
    """Merge every source into one :class:`Settings`."""
    file_values = parse_env_file(env_file) if env_file else {}
    if not env_file:
        file_values = parse_env_file(Path.cwd() / ".env")

    def _lookup(env_name: str) -> str | None:
        if os.environ.get(env_name):
            return os.environ[env_name]
        return file_values.get(env_name) or None

    selected_profile = profile or _lookup(ENV_PROFILE) or None
    data = read_config(config_file)
    profiles = data.get("profiles") or {}
    selected_profile = selected_profile or data.get("default_profile") or DEFAULT_PROFILE
    profile_values = profiles.get(selected_profile) or {}

    resolved_domain = domain or _lookup(ENV_DOMAIN) or profile_values.get("domain") or ""
    resolved_token = api_token or _lookup(ENV_API_TOKEN) or profile_values.get("api_token") or ""
    resolved_base = (
        base_url or _lookup(ENV_BASE_URL) or profile_values.get("base_url") or QATOUCH_API_END_POINT
    )

    raw_rate = (
        rate_limit
        if rate_limit is not None
        else _lookup(ENV_RATE_LIMIT) or profile_values.get("rate_limit")
    )
    try:
        resolved_rate = DEFAULT_RATE_LIMIT if raw_rate in (None, "") else int(raw_rate)
    except (TypeError, ValueError) as exc:
        raise QATouchConfigError(f"invalid rate limit {raw_rate!r}") from exc

    source = "flags"
    if not (domain and api_token):
        source = (
            "environment" if (_lookup(ENV_DOMAIN) and _lookup(ENV_API_TOKEN)) else "config file"
        )

    return Settings(
        domain=normalize_domain(resolved_domain) if resolved_domain else "",
        api_token=resolved_token,
        base_url=resolved_base,
        rate_limit=resolved_rate,
        profile=selected_profile,
        source=source,
    )
