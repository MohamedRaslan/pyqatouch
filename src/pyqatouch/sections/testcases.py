"""Test cases: listing, detail, steps and creation."""

from __future__ import annotations

import json
import typing

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection
from pyqatouch.utils import open_files


class TestCases(BaseSection):
    """``/getAllTestCases``, ``/testCase`` and the creation endpoints."""

    name = "testcases"

    def get_list(
        self,
        project_key: str,
        *,
        module_key: str | None = None,
        mode: str | None = None,
        requirement_key: str | None = None,
        view: str | None = None,
        page: int | None = None,
    ) -> list[Record]:
        """One page of test cases.

        QA Touch lets you filter by ``module_key`` **or** ``requirement_key``,
        not both, and ``view`` only makes sense together with ``mode``.
        """
        if module_key and requirement_key:
            raise QATouchValidationError("QA Touch accepts module_key or requirement_key, not both")
        if view and not mode:
            raise QATouchValidationError("view can only be used together with mode")
        if mode and mode.lower() not in {"automation", "manual"}:
            raise QATouchValidationError("mode must be 'automation' or 'manual'")
        return self._list(
            f"getAllTestCases/{project_key}",
            params={
                "moduleKey": module_key,
                "mode": mode,
                "requirementKey": requirement_key,
                "view": view,
                "page": page,
            },
        )

    def iter_all(
        self,
        project_key: str,
        *,
        max_pages: int | None = None,
        **filters: typing.Any,
    ) -> typing.Iterator[Record]:
        """Walk every page of test cases."""
        params = {
            "moduleKey": filters.get("module_key"),
            "mode": filters.get("mode"),
            "requirementKey": filters.get("requirement_key"),
        }
        yield from self.iter_items(f"getAllTestCases/{project_key}", params, max_pages=max_pages)

    def count(self, project_key: str) -> int:
        """Number of test cases in the project."""
        return self._count(f"count/allTestCases/{project_key}")

    def get(self, project_key: str, case_key: str) -> Record:
        """A single test case with steps, custom fields and mapped runs."""
        return self._one(f"getTestCasesDetail/{project_key}/{case_key}")

    def get_steps(self, case_key: str) -> list[Record]:
        """The steps template of a test case (also used for run results)."""
        return self._list(f"getTestCasesSteps/{case_key}")

    def create(self, project_key: str, section_key: str, case_title: str) -> Record:
        """Create a test case with just a title."""
        return self._post_one(
            "testCase",
            params={
                "projectKey": project_key,
                "sectionKey": section_key,
                "caseTitle": case_title,
            },
        )

    def create_with_steps(
        self,
        project_key: str,
        section_key: str,
        case_title: str,
        steps: typing.Sequence[typing.Mapping[str, str]],
        *,
        description: str | None = None,
        precondition: str | None = None,
        reference: str | None = None,
        estimate: str | None = None,
    ) -> Record:
        """Create a test case with a structured steps template.

        Each step is ``{"step": "...", "expected_result": "..."}``;
        ``steps`` and ``expectedResult`` are accepted as aliases so the payload
        can come straight from a YAML/JSON fixture.
        """
        if not steps:
            raise QATouchValidationError("at least one step is required")

        template: dict[str, dict[str, str]] = {}
        for index, raw_step in enumerate(steps):
            step_text = raw_step.get("step") or raw_step.get("steps") or ""
            expected = raw_step.get("expected_result") or raw_step.get("expectedResult") or ""
            if not step_text:
                raise QATouchValidationError(f"step {index} has no text")
            template[str(index)] = {"steps": step_text, "expected_result": expected}

        return self._post_one(
            "testCase/steps",
            params={
                "projectKey": project_key,
                "sectionKey": section_key,
                "caseTitle": case_title,
                "description": description or "",
                "precondition": precondition or "",
                "reference": reference or "",
                "estimate": estimate or "",
                "steps_template": json.dumps(template),
            },
        )

    def create_text(
        self,
        project_key: str,
        section_key: str,
        case_title: str,
        steps: str,
        expected_result: str,
        *,
        description: str | None = None,
        precondition: str | None = None,
        reference: str | None = None,
        estimate: str | None = None,
    ) -> Record:
        """Create a test case from free text steps instead of a template."""
        return self._post_one(
            "testCase/text",
            params={
                "projectKey": project_key,
                "sectionKey": section_key,
                "caseTitle": case_title,
                "description": description or "",
                "precondition": precondition or "",
                "reference": reference or "",
                "estimate": estimate or "",
                "steps": steps,
                "expected_result": expected_result,
            },
        )

    def import_csv(self, project_key: str, csv_path: str) -> Record:
        """Bulk import test cases from a QA Touch CSV export."""
        with open_files([csv_path], field_name="file") as files:
            return self._post_one(
                "testCase/import", params={"projectKey": project_key}, files=files
            )

    def search(
        self,
        project_key: str,
        query: str,
        *,
        limit: int | None = None,
        max_pages: int | None = None,
    ) -> list[Record]:
        """Client-side search over title, description and key.

        QA Touch has no search endpoint, so this pages through the project and
        filters locally. Use ``max_pages`` on very large projects.
        """
        needle = query.strip().lower()
        if not needle:
            raise QATouchValidationError("query is required")
        matches: list[Record] = []
        for case in self.iter_all(project_key, max_pages=max_pages):
            haystack = " ".join(
                [
                    str(case.pick("title", "case_title", "name", default="") or ""),
                    str(case.pick("description", "desc", default="") or ""),
                    str(case.key or ""),
                ]
            ).lower()
            if needle in haystack:
                matches.append(case)
                if limit and len(matches) >= limit:
                    break
        return matches
