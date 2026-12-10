"""Modules (sections) inside a project."""

from __future__ import annotations

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection


class Modules(BaseSection):
    """``/getAllModules`` and ``/module``."""

    name = "modules"

    def get_list(self, project_key: str) -> list[Record]:
        """Every module in the project."""
        return self._list(f"getAllModules/{project_key}")

    def count(self, project_key: str) -> int:
        """Number of modules in the project."""
        return self._count(f"count/getAllModules/{project_key}")

    def create(
        self,
        project_key: str,
        module_name: str,
        parent_key: str | None = None,
    ) -> Record:
        """Create a module, optionally as a child of ``parent_key``."""
        if not module_name.strip():
            raise QATouchValidationError("module_name is required")
        return self._post_one(
            "module",
            params={
                "projectKey": project_key,
                "moduleName": module_name,
                "parentKey": parent_key,
            },
        )
