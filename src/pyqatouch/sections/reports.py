"""Report endpoints, including the per-area statistics."""

from __future__ import annotations

from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection


class Reports(BaseSection):
    """Analytics and statistics."""

    name = "reports"

    def project_analytics(self, project_key: str) -> Record:
        """Project level analytics."""
        return self._one(f"getProjectAnalytics/{project_key}")

    def module_statistics(self, project_id: str) -> Record:
        """Module statistics for a project."""
        return self._one(f"reports/modules/{project_id}")

    def issue_statistics(self, project_id: str) -> Record:
        """Defect statistics for a project."""
        return self._one(f"reports/issues/{project_id}")

    def requirement_statistics(self, project_id: str) -> Record:
        """Requirement statistics for a project."""
        return self._one(f"reports/requirements/{project_id}")
