"""Defects, plus the lookup lists used when filing one."""

from __future__ import annotations

import typing

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection
from pyqatouch.utils import open_files


class Defects(BaseSection):
    """``/getAllDefects``, ``/defects`` and the defect metadata endpoints."""

    name = "defects"

    def get_list(self, project_key: str) -> list[Record]:
        """Every defect in the project."""
        return self._list(f"getAllDefects/{project_key}")

    def count(self, project_key: str) -> int:
        """Number of defects in the project."""
        return self._count(f"count/allDefects/{project_key}")

    def create(
        self,
        project_key: str,
        priority: str,
        issue_summary: str,
        *,
        files_paths: typing.Sequence[str] | None = None,
    ) -> Record:
        """File a defect, optionally with screenshots as evidence."""
        if not issue_summary.strip():
            raise QATouchValidationError("issue_summary is required")
        if not priority.strip():
            raise QATouchValidationError("priority is required")
        params = {
            "projectKey": project_key,
            "priority": priority,
            "issueSummary": issue_summary,
        }
        if files_paths:
            with open_files(files_paths) as files:
                return self._post_one("defects", params=params, files=files)
        return self._post_one("defects", params=params)

    def statuses(self) -> list[Record]:
        """Allowed defect statuses."""
        return self._list("defects/status")

    def severities(self) -> list[Record]:
        """Allowed defect severities."""
        return self._list("defects/severity")

    def issue_types(self) -> list[Record]:
        """Allowed defect issue types."""
        return self._list("defects/issueType")

    def environments(self) -> list[Record]:
        """Allowed defect environments."""
        return self._list("defects/environment")

    def priorities(self) -> list[Record]:
        """Allowed defect priorities."""
        return self._list("defects/priority")

    def metadata(self) -> dict[str, list[Record]]:
        """Every lookup list in one call, for a form or a CLI prompt."""
        return {
            "statuses": self.statuses(),
            "severities": self.severities(),
            "issue_types": self.issue_types(),
            "environments": self.environments(),
            "priorities": self.priorities(),
        }
