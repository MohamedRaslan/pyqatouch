"""Test runs, their results, and the helpers that create them."""

from __future__ import annotations

import typing

from pyqatouch.exceptions import QATouchNotFoundError, QATouchValidationError
from pyqatouch.models import Record, unwrap_one
from pyqatouch.sections.base import BaseSection
from pyqatouch.utils import open_files


def require_run_targets(assign_to: str | None, milestone_key: str | None) -> None:
    """QA Touch rejects a run with no assignee or no milestone.

    Both were optional here until the first live run, where the instance
    answered ``The parameter assignTo is missing`` and then
    ``The parameter milestoneKey is missing`` with HTTP 400. Saying so before
    the call turns that into an error that names what to pass.
    """
    if not assign_to:
        raise QATouchValidationError(
            "assign_to is required: QA Touch rejects a run with no assignee. "
            "Pass a user key from the project's users, e.g. assign_to='b92R'."
        )
    if not milestone_key:
        raise QATouchValidationError(
            "milestone_key is required: QA Touch rejects a run with no milestone. "
            "Pass a release key from `releases list`, e.g. milestone_key='kXKe'."
        )


class TestRuns(BaseSection):
    """``/getAllTestRuns``, ``/getTestRundetails`` and run creation."""

    name = "testruns"

    # -- reads ----------------------------------------------------------
    def get_list(
        self,
        project_key: str,
        name: str | None = None,
        page: int | None = None,
    ) -> list[Record]:
        """One page of test runs, optionally filtered by name."""
        return self._list(f"getAllTestRuns/{project_key}", params={"name": name, "page": page})

    def iter_all(
        self,
        project_key: str,
        name: str | None = None,
        *,
        max_pages: int | None = None,
    ) -> typing.Iterator[Record]:
        """Walk every page of test runs."""
        yield from self.iter_items(
            f"getAllTestRuns/{project_key}", {"name": name}, max_pages=max_pages
        )

    def count(self, project_key: str) -> int:
        """Number of test runs in the project."""
        return self._count(f"count/allTestRuns/{project_key}")

    def get_detail(self, project_key: str, testrun_key: str) -> Record:
        """Header information for one test run.

        An unknown key comes back as HTTP 200 with ``{"msg": "No Test Run
        found"}`` and no run on it, which used to look like a successful read
        of an empty run. It raises :class:`QATouchNotFoundError` now.
        """
        record = self._one(f"getTestRundetails/{project_key}/{testrun_key}")
        if not record.pick("testrun_key", "testrun", "name"):
            raise QATouchNotFoundError(
                f"test run {testrun_key!r} does not exist in project {project_key!r}"
                + (f" (the instance said: {record.get('msg')})" if record.get("msg") else "")
            )
        return record

    def get_results(
        self,
        project_key: str,
        testrun_key: str,
        page: int | None = None,
    ) -> list[Record]:
        """One page of run results for a test run."""
        return self._list(f"testRunResults/{project_key}/{testrun_key}", params={"page": page})

    def iter_results(
        self,
        project_key: str,
        testrun_key: str,
        *,
        max_pages: int | None = None,
    ) -> typing.Iterator[Record]:
        """Every result in a test run, page by page."""
        yield from self.iter_items(
            f"testRunResults/{project_key}/{testrun_key}", max_pages=max_pages
        )

    def results_for_release(
        self,
        project_key: str,
        release_key: str,
        status: str | None = None,
    ) -> list[Record]:
        """Results for a release, optionally only those with one status."""
        return self._list(f"testRunResults/{project_key}/{release_key}", params={"status": status})

    def result_history(self, project_key: str, testrun_key: str, result_key: str) -> list[Record]:
        """Every status change recorded for one result."""
        return self._list(f"testRunResults/history/{project_key}/{testrun_key}/{result_key}")

    def runs_for_case(self, case_key: str) -> list[Record]:
        """Which test runs contain a case, and with what status."""
        return self._list(f"getTestRunlist/{case_key}")

    def available_users(self, project_key: str) -> list[Record]:
        """Users a run can be assigned to."""
        return self._list(f"testRun/availableUsers/{project_key}")

    def get_statuses(self) -> list[Record]:
        """The statuses configured for this domain, with their numeric ids."""
        payload = self._get("testRuns/getAvailableStatuses")
        if isinstance(payload, list):
            return [Record(item) for item in payload if isinstance(item, dict)]
        if isinstance(payload, dict):
            for key in ("statuses", "data", "status"):
                value = payload.get(key)
                if isinstance(value, list):
                    return [Record(item) for item in value if isinstance(item, dict)]
            return [Record(payload)]
        return []

    # -- writes ---------------------------------------------------------
    def create_specific(
        self,
        project_key: str,
        test_run: str,
        case_ids: typing.Sequence[str],
        *,
        assign_to: str | None = None,
        milestone_key: str | None = None,
        tags: str | None = None,
    ) -> Record:
        """Create a run from an explicit list of case keys."""
        if not case_ids:
            raise QATouchValidationError("at least one case id is required")
        require_run_targets(assign_to, milestone_key)
        return unwrap_one(
            self._post_one(
                "testRun/specific",
                params={
                    "projectKey": project_key,
                    "testRun": test_run,
                    "assignTo": assign_to,
                    "milestoneKey": milestone_key,
                    "caseId[]": list(case_ids),
                    "tags": tags,
                },
            )
        )

    def create_from_modules(
        self,
        project_key: str,
        test_run: str,
        module_keys: typing.Sequence[str],
        *,
        assign_to: str | None = None,
        milestone_key: str | None = None,
        mode: str | None = None,
    ) -> Record:
        """Create a run from whole modules, optionally only automation cases."""
        if not module_keys:
            raise QATouchValidationError("at least one module key is required")
        if mode and mode.lower() not in {"automation", "manual"}:
            raise QATouchValidationError("mode must be 'automation' or 'manual'")
        require_run_targets(assign_to, milestone_key)
        return unwrap_one(
            self._post_one(
                "testRun/specific/module/mode",
                params={
                    "projectKey": project_key,
                    "testRun": test_run,
                    "assignTo": assign_to,
                    "milestoneKey": milestone_key,
                    "moduleKey[]": list(module_keys),
                    "mode": mode,
                },
            )
        )

    # -- helpers --------------------------------------------------------
    def summary(
        self,
        project_key: str,
        testrun_key: str,
        *,
        max_pages: int | None = None,
    ) -> dict[str, typing.Any]:
        """Count the results of a run by status, with a pass rate.

        Useful in CI: one call tells you whether a run is green.
        """
        counts: dict[str, int] = {}
        total = 0
        for result in self.iter_results(project_key, testrun_key, max_pages=max_pages):
            total += 1
            status = str(result.pick("status", "run_status", default="unknown") or "unknown")
            key = " ".join(status.replace("_", " ").split()).lower()
            counts[key] = counts.get(key, 0) + 1
        passed = counts.get("passed", 0)
        return {
            "test_run": testrun_key,
            "total": total,
            "counts": counts,
            "passed": passed,
            "pass_rate": round(passed / total * 100, 2) if total else 0.0,
        }

    def add_results(
        self,
        project_key: str,
        status: str | int,
        testrun_key: str,
        run_results: typing.Sequence[str],
        files_paths: typing.Sequence[str] | None = None,
        comments: str | None = None,
        time_spent: str | None = None,
    ) -> Record:
        """Kept for compatibility: forwards to :meth:`Results.add_results`."""
        return self._qatouch.results.add_results(
            project_key=project_key,
            status=status,
            testrun_key=testrun_key,
            run_results=run_results,
            files_paths=files_paths,
            comments=comments,
            time_spent=time_spent,
        )

    @staticmethod
    def open_files(paths: typing.Iterable[str] | None) -> typing.Any:
        """Expose the attachment helper on this section too."""
        return open_files(paths)
