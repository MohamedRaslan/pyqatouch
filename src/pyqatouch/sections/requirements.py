"""Requirements and requirement documents."""

from __future__ import annotations

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection


class Requirements(BaseSection):
    """``/getAllRequirements`` and the document endpoints."""

    name = "requirements"

    def get_list(self, project_key: str) -> list[Record]:
        """Every requirement in the project."""
        return self._list(f"getAllRequirements/{project_key}")

    def count(self, project_key: str) -> int:
        """Number of requirements in the project."""
        return self._count(f"count/allRequirements/{project_key}")

    def get_documents(self, project_key: str) -> list[Record]:
        """Requirement documents in the project."""
        return self._list(f"getAllRequirementDocuments/{project_key}")

    def create_document(self, project_key: str, release_key: str, title: str) -> Record:
        """Create a requirement document under a release."""
        if not title.strip():
            raise QATouchValidationError("title is required")
        return self._post_one(
            "requirement/document",
            params={"projectKey": project_key, "releaseKey": release_key, "title": title},
        )

    def create(
        self,
        project_key: str,
        document_key: str,
        title: str,
        desc: str = "",
    ) -> Record:
        """Create a requirement inside a document."""
        if not title.strip():
            raise QATouchValidationError("title is required")
        return self._post_one(
            "requirement",
            params={
                "projectKey": project_key,
                "documentKey": document_key,
                "title": title,
                "desc": desc,
            },
        )
