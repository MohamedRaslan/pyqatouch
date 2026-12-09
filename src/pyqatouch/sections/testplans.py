"""Test plans."""

from __future__ import annotations

from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection


class TestPlans(BaseSection):
    """``/getAllTestPlan``."""

    name = "testplans"

    def get_list(self, project_key: str, name: str | None = None) -> list[Record]:
        """Every test plan in the project, optionally filtered by name."""
        return self._list(f"getAllTestPlan/{project_key}", params={"name": name})

    def count(self, project_key: str) -> int:
        """Number of test plans in the project."""
        return self._count(f"countTestPlan/{project_key}")
