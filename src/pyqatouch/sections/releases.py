"""Releases, called milestones in the API."""

from __future__ import annotations

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection


class Releases(BaseSection):
    """``/getAllMilestones`` and ``/milestone``."""

    name = "releases"

    def get_list(self, project_key: str) -> list[Record]:
        """Every release in the project."""
        return self._list(f"getAllMilestones/{project_key}")

    def count(self, project_key: str) -> int:
        """Number of releases in the project."""
        return self._count(f"count/allMilestones/{project_key}")

    def create(self, project_key: str, milestone: str) -> Record:
        """Create a release."""
        if not milestone.strip():
            raise QATouchValidationError("milestone is required")
        return self._post_one(
            "milestone", params={"projectKey": project_key, "milestone": milestone}
        )
