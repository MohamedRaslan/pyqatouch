"""Everything a command needs: parsed args, a console and a lazy client."""

from __future__ import annotations

import argparse

from rich.console import Console

from pyqatouch.config import load_settings
from pyqatouch.models import Record
from pyqatouch.qatouch import QATouch
from pyqatouch.utils import redact


class Context:
    """Per-invocation state shared by every command."""

    def __init__(self, args: argparse.Namespace, console: Console) -> None:
        self.args = args
        self.console = console
        self._client: QATouch | None = None
        self._projects: list[Record] | None = None

    # -- output mode ----------------------------------------------------
    @property
    def json_mode(self) -> bool:
        return bool(getattr(self.args, "json", False))

    # -- client ---------------------------------------------------------
    def client(self) -> QATouch:
        """Build the client on first use so ``--help`` needs no credentials."""
        if self._client is None:
            settings = load_settings(
                profile=getattr(self.args, "profile", None),
                domain=getattr(self.args, "domain", None),
                api_token=getattr(self.args, "api_token", None),
                base_url=getattr(self.args, "base_url", None),
                rate_limit=getattr(self.args, "rate_limit", None),
                env_file=getattr(self.args, "env_file", None),
                config_file=getattr(self.args, "config", None),
            )
            settings.validate()
            self._client = QATouch(
                settings=settings,
                timeout=getattr(self.args, "timeout", 30.0),
                max_retries=getattr(self.args, "max_retries", 2),
            )
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()

    # -- helpers --------------------------------------------------------
    def projects(self) -> list[Record]:
        if self._projects is None:
            self._projects = self.client().projects.get_list()
        return self._projects

    def resolve_project(self, value: str | None) -> str:
        """Accept a project key or a project name."""
        if not value:
            from pyqatouch.exceptions import QATouchConfigError

            raise QATouchConfigError("no project given: pass --project with a project key or name")
        try:
            return str(self.client().projects.find(value).key or value)
        except Exception:
            return value

    def describe_connection(self) -> str:
        client = self.client()
        return (
            f"domain={client.domain} token={redact(client.api_token)} "
            f"base_url={client.base_url} rate_limit={client.settings.rate_limit}/min"
        )
