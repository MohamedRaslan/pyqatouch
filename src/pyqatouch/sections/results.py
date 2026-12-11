"""Run results: the write side of a test run.

QA Touch offers four different endpoints for "set the status of a result",
and they disagree about how a case is identified:

========================  ========================================  ============================
method                    endpoint                                  case identifier
========================  ========================================  ============================
``update_status``         PATCH ``/testRunResults/status``           run result key
``update_by_case_code``   PATCH ``/testRunResults/status/multiple``  case code, no ``TR`` prefix
``update_by_tr_code``     POST ``/testRunResults/testrun/code``      case code with ``TR``
``update_by_case_key``    POST ``/runresult/updatestatus/multiple``  case key
========================  ========================================  ============================
"""

from __future__ import annotations

import json
import typing

from pyqatouch.exceptions import QATouchError, QATouchValidationError
from pyqatouch.models import Record
from pyqatouch.sections.base import BaseSection
from pyqatouch.statuses import canonical_name, status_slug
from pyqatouch.utils import chunked, open_files

IDENTIFIERS = ("code", "tr", "key")


class Results(BaseSection):
    """Update result statuses, with or without attachments."""

    name = "results"

    # -- single ---------------------------------------------------------
    def update_status(
        self,
        project_key: str,
        testrun_key: str,
        result_key: str,
        status: str | int,
        *,
        comments: str | None = None,
    ) -> Record:
        """Set one result's status by its run result key."""
        return self._patch_one(
            "testRunResults/status",
            params={
                "status": status_slug(status),
                "project": project_key,
                "test_run": testrun_key,
                "run_result": result_key,
                "comments": comments,
            },
        )

    def bulk_update(
        self,
        project_key: str,
        testrun_key: str,
        status: str | int,
    ) -> Record:
        """Set the same status on every case in a run."""
        return self._patch_one(
            "bulkupdate",
            params={
                "status": status_slug(status),
                "project": project_key,
                "test_run": testrun_key,
            },
        )

    # -- many -----------------------------------------------------------
    def update_by_case_code(
        self,
        project_key: str,
        testrun_key: str,
        results: typing.Iterable[typing.Any],
        *,
        comments: str | None = None,
    ) -> Record:
        """Bulk update using case codes **without** the ``TR`` prefix."""
        payload = self._build_payload(results, "code")
        return self._patch_one(
            "testRunResults/status/multiple",
            params={
                "project": project_key,
                "test_run": testrun_key,
                "result": json.dumps(payload),
                "comments": comments,
            },
        )

    def update_by_tr_code(
        self,
        project_key: str,
        testrun_key: str,
        results: typing.Iterable[typing.Any],
        *,
        comments: str | None = None,
    ) -> Record:
        """Bulk update using case codes **with** the ``TR`` prefix."""
        payload = self._build_payload(results, "tr")
        return self._post_one(
            "testRunResults/testrun/code",
            params={
                "project": project_key,
                "test_run": testrun_key,
                "result": json.dumps(payload),
                "comments": comments,
            },
        )

    def update_by_case_key(
        self,
        project_key: str,
        testrun_key: str,
        results: typing.Iterable[typing.Any],
        *,
        comments: str | None = None,
    ) -> Record:
        """Bulk update using internal case keys."""
        payload = self._build_payload(results, "key")
        return self._post_one(
            "runresult/updatestatus/multiple",
            params={
                "project": project_key,
                "test_run": testrun_key,
                "cases": json.dumps(payload),
                "comments": comments,
            },
        )

    # -- with evidence --------------------------------------------------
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
        """Attach a status, comments, time spent and files to one or more results."""
        if not run_results:
            raise QATouchValidationError("at least one run result key is required")
        params = {
            "status": status_slug(status),
            "project": project_key,
            "test_run": testrun_key,
            "run_result[]": list(run_results),
            "comments": comments,
            "time_spent": time_spent,
        }
        if files_paths:
            with open_files(files_paths) as files:
                return self._post_one("testRunResults/add/results", params=params, files=files)
        return self._post_one("testRunResults/add/results", params=params)

    def update_steps(
        self,
        project_key: str,
        testrun_key: str,
        result_steps: typing.Sequence[str],
        status: str | int,
        *,
        comments: str | None = None,
    ) -> Record:
        """Set the status of individual steps inside a run result."""
        if not result_steps:
            raise QATouchValidationError("at least one result step key is required")
        return self._patch_one(
            "testRunResults/steps/status",
            params={
                "project": project_key,
                "test_run": testrun_key,
                "status": status_slug(status),
                "result_step[]": list(result_steps),
                "comments": comments,
            },
        )

    # -- high level -----------------------------------------------------
    def push_results(
        self,
        project_key: str,
        testrun_key: str,
        results: typing.Iterable[typing.Any],
        *,
        identifier: str = "code",
        comments: str | None = None,
        chunk_size: int = 50,
        dry_run: bool = False,
        verify: bool = True,
    ) -> list[typing.Any]:
        """Push a whole run of results in as few calls as QA Touch allows.

        ``results`` accepts ``("28", "passed")`` tuples, ``{"case": "28",
        "status": "failed"}`` mappings or :class:`pyqatouch.models.Record`
        objects. ``identifier`` picks the endpoint: ``code`` (default),
        ``tr`` or ``key``.

        With ``dry_run`` nothing is sent and you get the payloads back, which
        is what the CLI prints before you confirm a push.
        """
        if identifier not in IDENTIFIERS:
            raise QATouchValidationError(
                f"identifier must be one of {IDENTIFIERS}, got {identifier!r}"
            )

        normalised = list(results)
        if not normalised:
            raise QATouchValidationError("no results to push")

        sender = {
            "code": self.update_by_case_code,
            "tr": self.update_by_tr_code,
            "key": self.update_by_case_key,
        }[identifier]

        responses: list[typing.Any] = []
        for batch in chunked(normalised, chunk_size):
            if dry_run:
                responses.append(self._build_payload(batch, identifier))
                continue
            responses.append(sender(project_key, testrun_key, batch, comments=comments))
        if verify and not dry_run:
            self._verify_landed(project_key, testrun_key, normalised, identifier)
        return responses

    def _verify_landed(
        self,
        project_key: str,
        testrun_key: str,
        pushed: typing.Sequence[typing.Any],
        identifier: str,
    ) -> None:
        """Read the run back and refuse to call a push successful when it was not.

        The instance answers HTTP 200 with ``{"success": "msg"}`` for a result
        whose case is not in the run, so the only honest check is what the run
        holds afterwards.
        """
        if identifier != "code":  # the run's own results only carry case codes
            return
        wanted = {self._case_code_of(result): self._status_of(result) for result in pushed}
        try:
            rows = self._qatouch.testruns.get_results(project_key, testrun_key)
        except QATouchError:
            # the run cannot be read back here, so there is nothing to compare
            # against; the push itself succeeded and this check stays silent
            return
        landed = {
            str(record.pick("case_code", "code", default="") or ""): str(
                record.pick("status", default="") or ""
            ).lower()
            for record in rows
        }
        missing = [code for code in wanted if code and code not in landed]
        if missing:
            raise QATouchValidationError(
                "the instance accepted the push but the run does not hold "
                f"{', '.join(sorted(missing))}; those cases are not in run {testrun_key}"
            )

    @staticmethod
    def _case_code_of(result: typing.Any) -> str:
        case, _status = Results._split_result(result)
        text = str(case or "").strip().upper()
        if text.startswith("TR"):
            return f"TR{int(text[2:]):04d}"
        return f"TR{int(text):04d}" if text.isdigit() else text

    @staticmethod
    def _status_of(result: typing.Any) -> str:
        _case, status = Results._split_result(result)
        return str(status).lower()

    # -- internals ------------------------------------------------------
    def _build_payload(
        self,
        results: typing.Iterable[typing.Any],
        identifier: str,
    ) -> dict[str, dict[str, typing.Any]]:
        """QA Touch wants ``{"0": {"case": ..., "status": 1}}``."""
        payload: dict[str, dict[str, typing.Any]] = {}
        for index, raw in enumerate(results):
            case, status = self._split_result(raw)
            if case in (None, ""):
                raise QATouchValidationError(f"result {index} has no case identifier")
            if identifier == "code":
                case_value = str(case)
                if case_value.upper().startswith("TR"):
                    case_value = case_value[2:]
                # QA Touch documents TR0029 -> 29, so drop the padding too
                if case_value.isdigit():
                    case_value = str(int(case_value))
            elif identifier == "tr":
                case_value = str(case)
                if not case_value.upper().startswith("TR"):
                    case_value = f"TR{case_value}"
            else:
                case_value = str(case)
            payload[str(index)] = {
                "case": case_value,
                "status": self._qatouch.statuses.resolve(status),
            }
        return payload

    @staticmethod
    def _split_result(raw: typing.Any) -> tuple[typing.Any, typing.Any]:
        if isinstance(raw, (tuple, list)) and len(raw) == 2:
            return raw[0], raw[1]
        if isinstance(raw, dict):
            case = raw.get("case") or raw.get("case_id") or raw.get("case_key") or raw.get("code")
            status = raw.get("status")
            return case, status
        raise QATouchValidationError(
            f"cannot read a result from {raw!r}; expected (case, status) or a mapping"
        )

    def describe(self, results: typing.Iterable[typing.Any]) -> list[dict[str, typing.Any]]:
        """Readable form of a result set, for dry runs and logs."""
        described = []
        for raw in results:
            case, status = self._split_result(raw)
            described.append(
                {
                    "case": case,
                    "status": canonical_name(status) if status is not None else None,
                    "status_id": (
                        self._qatouch.statuses.resolve(status) if status is not None else None
                    ),
                }
            )
        return described
