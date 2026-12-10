"""Projects: the top level container in QA Touch."""

from __future__ import annotations

from pyqatouch.exceptions import QATouchNotFoundError, QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection


class Projects(BaseSection):
    """``GET /getAllProjects`` and friends."""

    name = "projects"

    def get_list(self) -> list[Record]:
        """Every project this api-token can see."""
        return self._list("getAllProjects")

    def count(self) -> int:
        """Number of projects in the domain."""
        return self._count("count/allProjects")

    def get(self, project_key: str) -> Record:
        """One project with its test case / run / defect / milestone counts."""
        self._require(project_key, "project_key")
        return self._one(f"getAllProjects/{project_key}")

    def create(self, name: str) -> Record:
        """Create a project."""
        self._require(name, "name")
        return self._post_one("project", params={"name": name})

    def analytics(self, project_key: str) -> Record:
        """Project analytics as QA Touch computes them."""
        self._require(project_key, "project_key")
        return self._one(f"getProjectAnalytics/{project_key}")

    def find(self, name_or_key: str, *, refresh: bool = False) -> Record:
        """Resolve a project by key or by name.

        Handy for scripts and the CLI: people type the project name, the API
        wants the key. Raises :class:`QATouchNotFoundError` when nothing
        matches, and asks for the key when a name is ambiguous.
        """
        self._require(name_or_key, "name_or_key")
        cached = getattr(self, "_cached_list", None)
        projects = cached if cached is not None and not refresh else self.get_list()
        self._cached_list = projects

        needle = name_or_key.strip().lower()
        for project in projects:
            if str(project.key or "").lower() == needle:
                return project
        by_name = [
            project
            for project in projects
            if str(project.pick("name", "project_name", default="")).strip().lower() == needle
        ]
        if len(by_name) == 1:
            return by_name[0]
        if len(by_name) > 1:
            keys = ", ".join(str(project.key) for project in by_name)
            raise QATouchValidationError(
                f"{name_or_key!r} matches more than one project ({keys}); pass the project key"
            )
        partial = [
            project
            for project in projects
            if needle in str(project.pick("name", "project_name", default="")).lower()
        ]
        if len(partial) == 1:
            return partial[0]
        available = ", ".join(str(p.key) for p in projects) or "none"
        raise QATouchNotFoundError(f"no project matching {name_or_key!r} (available: {available})")

    @staticmethod
    def _require(value: str | None, label: str) -> None:
        if not value or not str(value).strip():
            raise QATouchValidationError(f"{label} is required")
