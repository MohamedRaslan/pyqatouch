"""Flows: the handful of sequences people actually run against QA Touch.

The section modules mirror the endpoints one for one. Real work is rarely one
endpoint though; it is "make me a run out of the automation cases in these
modules, push last night's JUnit results into it, and tell me the pass rate".
That is what this module is for. Everything here is built on the sections, so
it inherits pagination, status resolution, retries and rate limiting.

```python
from pyqatouch import CaseFilter, QATouch

with QATouch() as qatouch:
    plan = qatouch.flows.create_run_from_filter(
        "Payments",
        "Nightly 2026-12-10",
        CaseFilter(modules=["M1"], mode="automation"),
    )
    print(plan["run_key"], len(plan["case_keys"]))
```
"""

from __future__ import annotations

import typing
from dataclasses import dataclass, field, replace

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.export import write_report
from pyqatouch.junit import parse_junit, to_results
from pyqatouch.models import Record, extract_items
from pyqatouch.sections.testruns import require_run_targets
from pyqatouch.utils import chunked

#: Keys a case may use for its module, and for its tags.
MODULE_KEYS = ("module_key", "moduleKey", "module_id", "section_key", "sectionKey")
MODULE_NAME_KEYS = ("module_name", "moduleName", "module", "section", "section_name")
TAG_KEYS = ("tags", "tag", "labels", "label")
TITLE_KEYS = ("title", "case_title", "caseTitle", "name")
DESCRIPTION_KEYS = ("description", "desc", "case_description")
STATUS_KEYS = ("status", "case_status", "caseStatus")


def _split_tags(raw: typing.Any) -> list[str]:
    """``"smoke, nightly"``, ``["smoke"]`` and ``None`` all become a list."""
    if raw is None:
        return []
    if isinstance(raw, str):
        return [part.strip() for part in raw.replace(";", ",").split(",") if part.strip()]
    if isinstance(raw, typing.Iterable):
        return [str(part).strip() for part in raw if str(part).strip()]
    return []


def _first(value: typing.Any) -> typing.Any:
    """QA Touch sometimes answers ``["M1"]`` where a string is expected."""
    if isinstance(value, (list, tuple)):
        return value[0] if value else None
    return value


@dataclass(frozen=True)
class CaseFilter:
    """Which test cases a flow should act on.

    The server understands modules, mode and requirement. Title, tag, status
    and key filters are applied client side as the pages come in, because QA
    Touch has no query language for them.

    Args:
        modules: module keys, or module names; more than one is filtered
            client side because the API takes a single ``moduleKey``.
        mode: ``automation`` or ``manual``.
        requirement: requirement key.
        title_contains: case-insensitive substring of the title or description.
        tags: every tag listed must be on the case.
        statuses: case statuses to keep, e.g. ``("untested",)``.
        keys: explicit case keys; when set, nothing is listed.
        limit: stop after this many matches.
        max_pages: how far to page while filtering (default 20, ``None`` for all).
    """

    modules: tuple[str, ...] = ()
    mode: str | None = None
    requirement: str | None = None
    title_contains: str | None = None
    tags: tuple[str, ...] = ()
    statuses: tuple[str, ...] = ()
    keys: tuple[str, ...] = ()
    limit: int | None = None
    max_pages: int | None = 20

    def __post_init__(self) -> None:
        if self.mode and self.mode.lower() not in {"automation", "manual"}:
            raise QATouchValidationError("mode must be 'automation' or 'manual'")
        if self.modules and self.requirement:
            raise QATouchValidationError(
                "QA Touch accepts module filters or a requirement filter, not both"
            )
        if self.limit is not None and self.limit < 1:
            raise QATouchValidationError("limit must be at least 1")

    # -- description ----------------------------------------------------
    @property
    def needs_client_side(self) -> bool:
        """Whether the filter can only be applied after fetching cases."""
        return bool(
            self.keys
            or self.title_contains
            or self.tags
            or self.statuses
            or self.limit
            or len(self.modules) > 1
        )

    def params(self) -> dict[str, typing.Any]:
        """The query string QA Touch understands."""
        return {
            "moduleKey": self.modules[0] if len(self.modules) == 1 else None,
            "mode": self.mode,
            "requirementKey": self.requirement,
        }

    def matches(self, case: Record) -> bool:
        """Whether one case passes every client-side condition."""
        if self.keys and str(case.key or "") not in self.keys:
            return False
        if self.modules:
            wanted = {module.lower() for module in self.modules}
            actual = {
                str(_first(case.pick(*MODULE_KEYS, default="")) or "").lower(),
                str(_first(case.pick(*MODULE_NAME_KEYS, default="")) or "").lower(),
            }
            if not wanted & actual:
                return False
        if self.title_contains:
            haystack = " ".join(
                [
                    str(case.pick(*TITLE_KEYS, default="") or ""),
                    str(case.pick(*DESCRIPTION_KEYS, default="") or ""),
                ]
            ).lower()
            if self.title_contains.lower() not in haystack:
                return False
        if self.tags:
            present = {tag.lower() for tag in _split_tags(case.pick(*TAG_KEYS))}
            if not {tag.lower() for tag in self.tags} <= present:
                return False
        if self.statuses:
            actual_status = str(case.pick(*STATUS_KEYS, default="") or "").strip().lower()
            if actual_status not in {status.strip().lower() for status in self.statuses}:
                return False
        return True

    def describe(self) -> str:
        """A short human readable form, used in dry runs and logs."""
        parts: list[str] = []
        if self.keys:
            parts.append(f"keys={','.join(self.keys)}")
        if self.modules:
            parts.append(f"modules={','.join(self.modules)}")
        if self.mode:
            parts.append(f"mode={self.mode}")
        if self.requirement:
            parts.append(f"requirement={self.requirement}")
        if self.title_contains:
            parts.append(f"title~{self.title_contains}")
        if self.tags:
            parts.append(f"tags={','.join(self.tags)}")
        if self.statuses:
            parts.append(f"status={','.join(self.statuses)}")
        if self.limit:
            parts.append(f"limit={self.limit}")
        return " ".join(parts) or "every case in the project"

    def replace(self, **changes: typing.Any) -> CaseFilter:
        """A copy with some fields changed."""
        return replace(self, **changes)

    # -- parsing --------------------------------------------------------
    @classmethod
    def parse(cls, expression: str) -> CaseFilter:
        """Read a ``--filter`` expression.

        ``module=Payments mode=automation title~checkout tag=smoke limit=25``
        (commas work too, so a value can be quoted in a shell). Unknown keys
        raise instead of being ignored, so a typo cannot quietly widen a run.
        """
        modules: list[str] = []
        tags: list[str] = []
        statuses: list[str] = []
        keys: list[str] = []
        values: dict[str, typing.Any] = {}

        for token in expression.replace(",", " ").split():
            if not token:
                continue
            for operator in ("~", "="):
                if operator in token:
                    name, _, value = token.partition(operator)
                    break
            else:
                raise QATouchValidationError(
                    f"cannot read filter token {token!r}; use key=value or title~text"
                )
            name = name.strip().lower()
            value = value.strip()
            if name in {"module", "modules", "module_key", "section"}:
                modules.append(value)
            elif name in {"tag", "tags"}:
                tags.append(value)
            elif name in {"status", "statuses"}:
                statuses.append(value)
            elif name in {"key", "keys", "case", "cases"}:
                keys.append(value)
            elif name in {"mode", "requirement", "title", "limit", "max_pages"}:
                values[name] = value
            else:
                raise QATouchValidationError(
                    f"unknown filter {name!r}; expected module, mode, requirement, title, "
                    "tag, status, key, limit or max_pages"
                )

        def _int(name: str) -> int | None:
            raw = values.get(name)
            if raw in (None, ""):
                return None
            try:
                return int(raw)
            except (TypeError, ValueError) as exc:
                raise QATouchValidationError(f"{name} must be a number, got {raw!r}") from exc

        return cls(
            modules=tuple(modules),
            mode=values.get("mode"),
            requirement=values.get("requirement"),
            title_contains=values.get("title"),
            tags=tuple(tags),
            statuses=tuple(statuses),
            keys=tuple(keys),
            limit=_int("limit"),
            max_pages=_int("max_pages") if "max_pages" in values else 20,
        )


@dataclass
class FlowPlan:
    """What a flow would do, or did.

    ``created`` is ``False`` for a dry run, and ``run_key`` is filled in once
    QA Touch answers with the new run.
    """

    action: str
    project_key: str
    filter: CaseFilter = field(default_factory=CaseFilter)
    endpoint: str = ""
    payload: dict[str, typing.Any] = field(default_factory=dict)
    case_keys: list[str] = field(default_factory=list)
    created: bool = False
    run_key: str | None = None
    run: Record | None = None
    details: dict[str, typing.Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, typing.Any]:
        """JSON friendly form, for ``--json`` and for CI logs."""
        payload = dict(self.payload)
        payload["caseId[]"] = list(self.case_keys)
        return {
            "action": self.action,
            "project": self.project_key,
            "filter": self.filter.describe(),
            "endpoint": self.endpoint,
            "payload": payload,
            "case_keys": list(self.case_keys),
            "cases": len(self.case_keys),
            "created": self.created,
            "run_key": self.run_key,
            "run": dict(self.run) if self.run else None,
            **self.details,
        }


class Flows:
    """Multi-step operations: filtered runs, JUnit sync, run reports."""

    name = "flows"

    def __init__(self, qatouch: typing.Any) -> None:
        self._qatouch = qatouch
        self.logger = qatouch.logger

    # -- filtering ------------------------------------------------------
    def project_key(self, name_or_key: str) -> str:
        """Accept a project key or a project name."""
        if not name_or_key or not str(name_or_key).strip():
            raise QATouchValidationError("project is required")
        try:
            found = self._qatouch.projects.find(name_or_key)
        except Exception:  # offline, or the caller already passed a key
            return str(name_or_key)
        return str(found.key or name_or_key)

    def filter_cases(
        self,
        project: str,
        case_filter: CaseFilter | None = None,
        *,
        max_pages: int | None = None,
    ) -> list[Record]:
        """Every case that matches ``case_filter``, paging as needed."""
        case_filter = case_filter or CaseFilter()
        project_key = self.project_key(project)
        matches: list[Record] = []
        for case in self._qatouch.testcases.iter_items(
            f"getAllTestCases/{project_key}",
            case_filter.params(),
            max_pages=max_pages if max_pages is not None else case_filter.max_pages,
        ):
            if not case_filter.matches(case):
                continue
            matches.append(case)
            if case_filter.limit and len(matches) >= case_filter.limit:
                break
        self.logger.debug("filter %s matched %s case(s)", case_filter.describe(), len(matches))
        return matches

    def case_keys(
        self,
        project: str,
        case_filter: CaseFilter | None = None,
        *,
        max_pages: int | None = None,
    ) -> list[str]:
        """Just the case keys a filter matches, which is what run creation wants."""
        case_filter = case_filter or CaseFilter()
        if case_filter.keys:
            return list(case_filter.keys)
        keys: list[str] = []
        for case in self.filter_cases(project, case_filter, max_pages=max_pages):
            key = case.key
            if key not in (None, ""):
                keys.append(str(key))
        return keys

    # -- runs -----------------------------------------------------------
    def create_run_from_filter(
        self,
        project: str,
        run_name: str,
        case_filter: CaseFilter | None = None,
        *,
        assign_to: str | None = None,
        release: str | None = None,
        tags: str | None = None,
        dry_run: bool = False,
        max_pages: int | None = None,
    ) -> FlowPlan:
        """Create a run from the cases a filter selects.

        One module and no client-side conditions is handed to QA Touch as a
        module run, which is a single call no matter how many cases the module
        holds. Everything else is resolved to case keys first and sent as a
        specific run.

        Raises:
            QATouchValidationError: when the filter matches nothing.
        """
        case_filter = case_filter or CaseFilter()
        project_key = self.project_key(project)
        if not run_name or not run_name.strip():
            raise QATouchValidationError("run_name is required")
        if not dry_run:
            require_run_targets(assign_to, release)

        if case_filter.modules and not case_filter.needs_client_side:
            plan = FlowPlan(
                action="create_run",
                project_key=project_key,
                filter=case_filter,
                endpoint="testRun/specific/module/mode",
                payload={
                    "projectKey": project_key,
                    "testRun": run_name,
                    "assignTo": assign_to,
                    "milestoneKey": release,
                    "moduleKey[]": list(case_filter.modules),
                    "mode": case_filter.mode,
                },
            )
            if dry_run:
                return plan
            plan.run = self._qatouch.testruns.create_from_modules(
                project_key,
                run_name,
                case_filter.modules,
                assign_to=assign_to,
                milestone_key=release,
                mode=case_filter.mode,
            )
        else:
            keys = self.case_keys(project_key, case_filter, max_pages=max_pages)
            if not keys:
                raise QATouchValidationError(
                    f"the filter matched no test cases ({case_filter.describe()})"
                )
            plan = FlowPlan(
                action="create_run",
                project_key=project_key,
                filter=case_filter,
                endpoint="testRun/specific",
                payload={
                    "projectKey": project_key,
                    "testRun": run_name,
                    "assignTo": assign_to,
                    "milestoneKey": release,
                    "tags": tags,
                },
                case_keys=keys,
            )
            if dry_run:
                return plan
            plan.run = self._qatouch.testruns.create_specific(
                project_key,
                run_name,
                keys,
                assign_to=assign_to,
                milestone_key=release,
                tags=tags,
            )

        plan.created = True
        plan.run_key = _run_key_of(plan.run)
        self.logger.info("created run %s (%s)", run_name, plan.run_key)
        return plan

    # -- CI -------------------------------------------------------------
    def export_junit(
        self,
        project: str,
        run_key: str,
        destination: str,
        *,
        suite_name: str | None = None,
        max_pages: int | None = None,
    ) -> dict[str, typing.Any]:
        """Write a run's results as JUnit XML, for a CI dashboard.

        The other direction of :meth:`push_junit`: read the run back and write
        a report any JUnit consumer understands. Exported cases carry their
        case code, so ``junit push`` can read the file back without a mapping.
        """
        project_key = self.project_key(project)
        results = list(
            self._qatouch.testruns.iter_results(project_key, run_key, max_pages=max_pages)
        )
        summary = write_report(
            results,
            destination,
            suite_name=suite_name or f"{project_key} {run_key}",
            project_key=project_key,
            run_key=run_key,
        )
        return {**summary.to_dict(), "project": project_key, "run": run_key}

    def push_junit(
        self,
        project: str,
        junit_source: str,
        *,
        run_key: str | None = None,
        run_name: str | None = None,
        case_filter: CaseFilter | None = None,
        mapping: typing.Mapping[str, str] | None = None,
        comments: str | None = None,
        identifier: str = "code",
        chunk_size: int = 50,
        skip_unmatched: bool = False,
        assign_to: str | None = None,
        release: str | None = None,
        dry_run: bool = False,
        max_pages: int | None = None,
    ) -> dict[str, typing.Any]:
        """Push a JUnit report, creating the run first when no key is given.

        This is the whole CI story in one call: build a run out of the cases
        the filter selects, then set each result from the report. Without
        ``run_key`` or ``run_name`` the run is named after the report file.

        Raises:
            QATouchValidationError: when tests cannot be mapped, or the filter
                selects nothing.
        """
        cases = parse_junit(junit_source)
        results, unmatched = to_results(cases, mapping=dict(mapping or {}))
        if not results:
            raise QATouchValidationError(
                "no test in the JUnit report maps to a QA Touch case; name tests with a TR "
                "code or pass a mapping"
            )
        if unmatched and not skip_unmatched:
            names = ", ".join(case.name for case in unmatched[:5])
            raise QATouchValidationError(
                f"{len(unmatched)} test(s) have no QA Touch case code ({names}); "
                "map them or set skip_unmatched"
            )

        report: dict[str, typing.Any] = {
            "action": "push_junit",
            "project": self.project_key(project),
            "pushed": 0,
            "results": len(results),
            "unmatched": [case.identifier for case in unmatched],
            "run_key": run_key,
            "created_run": False,
            "dry_run": dry_run,
        }

        if not run_key:
            name = run_name or _run_name_from(junit_source)
            plan = self.create_run_from_filter(
                project,
                name,
                case_filter or CaseFilter(mode="automation"),
                assign_to=assign_to,
                release=release,
                dry_run=dry_run,
                max_pages=max_pages,
            )
            report["plan"] = plan.to_dict()
            report["created_run"] = plan.created
            report["run_key"] = plan.run_key
            if dry_run:
                return report
            if not plan.run_key:
                raise QATouchValidationError(
                    "QA Touch created the run but returned no test run key; pass run_key explicitly"
                )
            run_key = plan.run_key
            report["run_key"] = run_key

        if dry_run:
            report["payload"] = self._qatouch.results.describe(results)
            return report

        batches = list(chunked(results, chunk_size))
        for batch in batches:
            self._qatouch.results.push_results(
                report["project"],
                run_key,
                batch,
                identifier=identifier,
                comments=comments,
                chunk_size=chunk_size,
            )
        report["pushed"] = len(results)
        report["calls"] = len(batches)
        self.logger.info("pushed %s result(s) to run %s", len(results), run_key)
        return report

    def report_run(
        self,
        project: str,
        run_key: str,
        *,
        max_pages: int | None = None,
    ) -> dict[str, typing.Any]:
        """Pass rate, per-status counts and the failed cases of a run."""
        project_key = self.project_key(project)
        counts: dict[str, int] = {}
        failed: list[str] = []
        total = 0
        # One pass over the results: counting them and collecting the failures
        # in separate passes would page the whole run twice.
        for result in self._qatouch.testruns.iter_results(
            project_key, run_key, max_pages=max_pages
        ):
            total += 1
            status = str(result.pick(*STATUS_KEYS, default="unknown") or "unknown")
            name = " ".join(status.replace("_", " ").split()).lower()
            counts[name] = counts.get(name, 0) + 1
            if name in {"failed", "blocked"}:
                case = result.pick("case_id", "case_key", "case", "code", default="")
                failed.append(str(case or result.key or ""))
        passed = counts.get("passed", 0)
        pass_rate = round(passed / total * 100, 2) if total else 0.0
        return {
            "project": project_key,
            "run": run_key,
            "test_run": run_key,
            "total": total,
            "counts": counts,
            "passed": passed,
            "pass_rate": pass_rate,
            "failed_cases": failed,
            "green": bool(total) and pass_rate == 100.0,
        }


def _run_key_of(run: Record | None) -> str | None:
    """The key of a created run, whether the reply is flat or wrapped."""
    if not run:
        return None
    key = run.key
    if key in (None, ""):
        for item in extract_items(run):
            candidate = Record(item).key if isinstance(item, dict) else None
            if candidate not in (None, ""):
                key = candidate
                break
    return str(key) if key not in (None, "") else None


def _run_name_from(source: str) -> str:
    """``reports/nightly-junit.xml`` -> ``nightly-junit``."""
    import os

    name = os.path.basename(str(source))
    stem, _ = os.path.splitext(name)
    return stem or "pyqatouch run"


__all__ = ["CaseFilter", "FlowPlan", "Flows"]
