"""Workspaces, groups and teams."""

from __future__ import annotations

from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection


class Workspaces(BaseSection):
    """``/getAllWorkspace``."""

    name = "workspaces"

    def get_list(self) -> list[Record]:
        """Every workspace visible to the token."""
        return self._list("getAllWorkspace")
