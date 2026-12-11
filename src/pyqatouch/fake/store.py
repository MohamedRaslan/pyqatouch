"""The state and the routes of the fake QA Touch API.

``Store`` is plain Python with no HTTP in it: ``Store.handle(method, route,
params)`` takes what the client sent and returns ``(status, payload)``. The
HTTP server in :mod:`pyqatouch.fake.server` is a thin wrapper, which keeps this
part easy to test.

It implements the endpoints in ``docs/api-coverage.md``. It is a stand-in for
local work, not a copy of QA Touch: it validates only what the client needs to
see work, and its ids and keys are invented.
"""

from __future__ import annotations

import json
import re
import typing
from collections import Counter

PAGE_SIZE = 50
Params = dict[str, list[str]]
Response = tuple[int, typing.Any]

_SLUG_TO_NAME = {
    "passed": "Passed",
    "untested": "Untested",
    "blocked": "Blocked",
    "retest": "Retest",
    "failed": "Failed",
    "not-applicable": "Not Applicable",
    "in-progress": "In Progress",
}


def _alpha(n: int) -> str:
    """A short opaque-looking key from a counter: 1 -> 'k0001'."""
    return f"k{n:04d}"


class Store:
    """Everything the fake knows, in memory."""

    def __init__(self) -> None:
        self.projects: dict[str, dict[str, typing.Any]] = {}
        self.modules: dict[str, list[dict[str, typing.Any]]] = {}
        self.cases: dict[str, list[dict[str, typing.Any]]] = {}
        self.releases: dict[str, list[dict[str, typing.Any]]] = {}
        self.plans: dict[str, list[dict[str, typing.Any]]] = {}
        self.runs: dict[str, dict[str, dict[str, typing.Any]]] = {}
        self.defects: dict[str, list[dict[str, typing.Any]]] = {}
        self.documents: dict[str, list[dict[str, typing.Any]]] = {}
        self.requirements: dict[str, list[dict[str, typing.Any]]] = {}
        self.statuses: list[dict[str, typing.Any]] = []
        self.users: list[dict[str, typing.Any]] = []
        self.defect_meta: dict[str, list[dict[str, typing.Any]]] = {}
        self.workspaces: list[dict[str, typing.Any]] = []
        self._counter = 0
        self._case_counter = 0
        self._case_numbers: dict[str, int] = {}
        self._result_numbers: dict[str, int] = {}

    # ------------------------------------------------------------------ #
    # builders, used by the seed and by the write endpoints
    # ------------------------------------------------------------------ #
    def _next(self) -> int:
        self._counter += 1
        return self._counter

    def _case_key(self) -> str:
        self._case_counter += 1
        return f"c{self._case_counter:05d}"

    def add_project(self, key: str, name: str) -> dict[str, typing.Any]:
        project = {
            "project_key": key,
            "project_id": 100 + len(self.projects) + 1,
            "name": name,
            "is_active": 1,
        }
        self.projects[key] = project
        for table in (
            self.modules,
            self.cases,
            self.releases,
            self.plans,
            self.defects,
            self.documents,
            self.requirements,
        ):
            table[key] = []
        self.runs[key] = {}
        self._case_numbers[key] = 0
        return project

    def add_module(self, project: str, name: str) -> dict[str, typing.Any]:
        module = {
            "module_key": f"M{len(self.modules[project]) + 1}",
            "module_name": name,
            "parent_key": "",
        }
        self.modules[project].append(module)
        return module

    def add_case(
        self,
        project: str,
        module_key: str,
        title: str,
        *,
        mode: str = "manual",
        tags: str = "",
        priority: str = "Medium",
        steps: list[dict[str, str]] | None = None,
        description: str = "",
        requirement_key: str = "",
    ) -> dict[str, typing.Any]:
        self._case_numbers[project] += 1
        number = self._case_numbers[project]
        module = next(m for m in self.modules[project] if m["module_key"] == module_key)
        case = {
            "case_key": self._case_key(),
            "case_id": number,
            "case_code": f"TR{number:04d}",
            "title": title,
            "module_key": module_key,
            "module_name": module["module_name"],
            "mode": mode,
            "tags": tags,
            "priority": priority,
            "status": "Untested",
            "description": description,
            "requirement_key": requirement_key,
            "steps": steps or [],
        }
        self.cases[project].append(case)
        return case

    def add_release(
        self, project: str, name: str, status: str, start: str, end: str
    ) -> dict[str, typing.Any]:
        release = {
            "milestone_key": f"ms{self._next():03d}",
            "milestone": name,
            "status": status,
            "start_date": start,
            "end_date": end,
        }
        self.releases[project].append(release)
        return release

    def add_plan(self, project: str, name: str) -> dict[str, typing.Any]:
        plan = {"testplan_key": f"tp{self._next():03d}", "name": name}
        self.plans[project].append(plan)
        return plan

    def add_document(self, project: str, release_key: str, title: str) -> dict[str, typing.Any]:
        document = {
            "document_key": f"doc{self._next():03d}",
            "title": title,
            "milestone_key": release_key,
        }
        self.documents[project].append(document)
        return document

    def add_requirement(
        self, project: str, document_key: str, title: str, desc: str = ""
    ) -> dict[str, typing.Any]:
        requirement = {
            "requirement_key": f"rq{self._next():03d}",
            "title": title,
            "desc": desc,
            "document_key": document_key,
            "status": "Open",
        }
        self.requirements[project].append(requirement)
        return requirement

    def add_defect(
        self,
        project: str,
        priority: str,
        summary: str,
        *,
        status: str = "Open",
        severity: str = "Minor",
        attachments: int = 0,
    ) -> dict[str, typing.Any]:
        defect = {
            "defect_key": f"df{self._next():03d}",
            "issue_summary": summary,
            "priority": priority,
            "status": status,
            "severity": severity,
            "attachments": attachments,
        }
        self.defects[project].append(defect)
        return defect

    def add_run(
        self,
        project: str,
        title: str,
        case_keys: typing.Iterable[str],
        *,
        milestone_key: str | None = None,
        assigned_to: str = "",
    ) -> str:
        key = f"r{self._next():04d}"
        milestone = next(
            (r["milestone"] for r in self.releases[project] if r["milestone_key"] == milestone_key),
            "",
        )
        results = []
        by_key = {c["case_key"]: c for c in self.cases[project]}
        for case_key in case_keys:
            case = by_key.get(case_key)
            if case is None:
                continue
            self._result_numbers[project] = self._result_numbers.get(project, 0) + 1
            results.append(
                {
                    "result_key": f"rr{self._result_numbers[project]:05d}",
                    "case_key": case["case_key"],
                    "case_id": case["case_id"],
                    "case_code": case["case_code"],
                    "title": case["title"],
                    "module_name": case["module_name"],
                    "status": "Untested",
                    "assigned_user": assigned_to,
                    "comments": "",
                    "time_spent": "",
                    "history": [],
                }
            )
        self.runs[project][key] = {
            "testrun_key": key,
            "testrun": title,
            "title": title,
            "milestone_key": milestone_key or "",
            "milestone": milestone,
            "assigned_to": assigned_to,
            "created_at": "2026-12-10",
            "results": results,
        }
        return key

    def set_statuses(
        self, project: str, run_key: str, outcome: dict[str, str], comments: str = ""
    ) -> int:
        """Set ``{case_key: slug}`` on a run, recording history. Returns how many changed."""
        changed = 0
        for result in self.runs[project][run_key]["results"]:
            slug = outcome.get(result["case_key"])
            if slug is None:
                continue
            self._apply(result, slug, comments)
            changed += 1
        return changed

    @staticmethod
    def _apply(result: dict[str, typing.Any], slug: str, comments: str | None) -> None:
        name = _SLUG_TO_NAME.get(slug, slug)
        result["history"].append(
            {"status": name, "comments": comments or "", "changed_at": "2026-12-10 09:00:00"}
        )
        result["status"] = name
        if comments:
            result["comments"] = comments

    # ------------------------------------------------------------------ #
    # views
    # ------------------------------------------------------------------ #
    def _run_view(self, run: dict[str, typing.Any]) -> dict[str, typing.Any]:
        counts = Counter(r["status"] for r in run["results"])
        total = len(run["results"])
        untested = counts.get("Untested", 0)
        done = total - untested
        view = {k: v for k, v in run.items() if k != "results"}
        view.update(
            {
                "total_cases": total,
                "passed": counts.get("Passed", 0),
                "failed": counts.get("Failed", 0),
                "blocked": counts.get("Blocked", 0),
                "untested": untested,
                "progress": round(done / total * 100) if total else 0,
                "status": "Completed" if total and untested == 0 else "In Progress",
            }
        )
        return view

    @staticmethod
    def _result_view(result: dict[str, typing.Any]) -> dict[str, typing.Any]:
        return {k: v for k, v in result.items() if k != "history"}

    @staticmethod
    def _case_view(case: dict[str, typing.Any]) -> dict[str, typing.Any]:
        return {k: v for k, v in case.items() if k != "steps"}

    def _project_view(self, key: str) -> dict[str, typing.Any]:
        view = dict(self.projects[key])
        view.update(
            {
                "testcase_count": len(self.cases[key]),
                "testrun_count": len(self.runs[key]),
                "defect_count": len(self.defects[key]),
                "milestone_count": len(self.releases[key]),
            }
        )
        return view

    # ------------------------------------------------------------------ #
    # dispatch
    # ------------------------------------------------------------------ #
    def handle(self, method: str, route: str, params: Params, *, files: int = 0) -> Response:
        """Answer one request. ``route`` has no ``/api/v1`` prefix."""
        route = route.strip("/")
        for verb, pattern, handler in self._routes():
            if verb != method:
                continue
            match = re.fullmatch(pattern, route)
            if match:
                try:
                    return handler(Request(params, files), *match.groups())
                except _MissingError as exc:
                    return 404, {"success": False, "message": str(exc)}
                except _InvalidError as exc:
                    return 422, {"success": False, "message": str(exc)}
        return 404, {"success": False, "message": f"no route for {method} /{route}"}

    def _routes(self) -> list[tuple[str, str, typing.Callable[..., Response]]]:
        project = r"([^/]+)"
        return [
            ("GET", r"getAllProjects", self._projects),
            ("GET", rf"getAllProjects/{project}", self._project),
            ("GET", r"count/allProjects", lambda r: (200, {"count": len(self.projects)})),
            ("POST", r"project", self._create_project),
            ("GET", rf"getProjectAnalytics/{project}", self._analytics),
            ("GET", rf"getAllTestCases/{project}", self._cases),
            ("GET", rf"getTestCasesDetail/{project}/([^/]+)", self._case_detail),
            (
                "GET",
                rf"count/allTestCases/{project}",
                lambda r, p: (200, {"count": len(self._cases_of(p))}),
            ),
            ("GET", r"getTestCasesSteps/([^/]+)", self._case_steps),
            (
                "GET",
                rf"getAllModules/{project}",
                lambda r, p: (200, self._paged(r, self._of(self.modules, p))),
            ),
            (
                "GET",
                rf"count/getAllModules/{project}",
                lambda r, p: (200, {"count": len(self._of(self.modules, p))}),
            ),
            ("POST", r"module", self._create_module),
            ("POST", r"testCase", self._create_case),
            ("POST", r"testCase/steps", self._create_case_steps),
            ("POST", r"testCase/text", self._create_case_text),
            ("POST", r"testCase/import", self._import_cases),
            (
                "GET",
                rf"getAllMilestones/{project}",
                lambda r, p: (200, self._paged(r, self._of(self.releases, p))),
            ),
            (
                "GET",
                rf"count/allMilestones/{project}",
                lambda r, p: (200, {"count": len(self._of(self.releases, p))}),
            ),
            ("POST", r"milestone", self._create_release),
            ("GET", rf"getAllTestPlan/{project}", self._plans),
            (
                "GET",
                rf"countTestPlan/{project}",
                lambda r, p: (200, {"count": len(self._of(self.plans, p))}),
            ),
            ("GET", r"getAllWorkspace", lambda r: (200, self._paged(r, self.workspaces))),
            ("GET", rf"getAllTestRuns/{project}", self._runs),
            ("GET", rf"getTestRundetails/{project}/([^/]+)", self._run_detail),
            (
                "GET",
                rf"count/allTestRuns/{project}",
                lambda r, p: (200, {"count": len(self._of(self.runs, p))}),
            ),
            ("GET", rf"testRunResults/history/{project}/([^/]+)/([^/]+)", self._history),
            ("GET", rf"testRunResults/{project}/([^/]+)", self._run_results),
            ("GET", r"getTestRunlist/([^/]+)", self._runs_for_case),
            ("GET", r"testRuns/getAvailableStatuses", lambda r: (200, self.statuses)),
            ("GET", rf"testRun/availableUsers/{project}", lambda r, p: (200, self.users)),
            ("POST", r"testRun/specific", self._create_run_specific),
            ("POST", r"testRun/specific/module/mode", self._create_run_modules),
            ("PATCH", r"testRunResults/status", self._update_status),
            ("PATCH", r"bulkupdate", self._bulk_update),
            ("PATCH", r"testRunResults/status/multiple", self._multiple_by_code),
            ("POST", r"testRunResults/testrun/code", self._multiple_by_tr),
            ("POST", r"runresult/updatestatus/multiple", self._multiple_by_key),
            ("POST", r"testRunResults/add/results", self._add_results),
            ("PATCH", r"testRunResults/steps/status", self._update_steps),
            (
                "GET",
                rf"getAllDefects/{project}",
                lambda r, p: (200, self._paged(r, self._of(self.defects, p))),
            ),
            (
                "GET",
                rf"count/allDefects/{project}",
                lambda r, p: (200, {"count": len(self._of(self.defects, p))}),
            ),
            ("POST", r"defects", self._create_defect),
            (
                "GET",
                r"defects/(status|severity|issueType|environment|priority)",
                lambda r, kind: (200, self.defect_meta.get(kind, [])),
            ),
            (
                "GET",
                rf"getAllRequirements/{project}",
                lambda r, p: (200, self._paged(r, self._of(self.requirements, p))),
            ),
            (
                "GET",
                rf"count/allRequirements/{project}",
                lambda r, p: (200, {"count": len(self._of(self.requirements, p))}),
            ),
            (
                "GET",
                rf"getAllRequirementDocuments/{project}",
                lambda r, p: (200, self._paged(r, self._of(self.documents, p))),
            ),
            ("POST", r"requirement/document", self._create_document),
            ("POST", r"requirement", self._create_requirement),
            ("GET", r"reports/modules/([^/]+)", self._report_modules),
            ("GET", r"reports/issues/([^/]+)", self._report_issues),
            ("GET", r"reports/requirements/([^/]+)", self._report_requirements),
        ]

    # ------------------------------------------------------------------ #
    # helpers
    # ------------------------------------------------------------------ #
    def _known(self, project: str) -> bool:
        if project not in self.projects:
            raise _MissingError(f"project {project!r} does not exist")
        return True

    def _of(self, table: typing.Mapping[str, typing.Any], project: str) -> typing.Any:
        self._known(project)
        return table[project]

    def _project_key(self, value: str) -> str:
        """Accept a project key, or the numeric project id."""
        if value in self.projects:
            return value
        for key, project in self.projects.items():
            if str(project["project_id"]) == value:
                return key
        raise _MissingError(f"project {value!r} does not exist")

    @staticmethod
    def _paged(request: Request, items: typing.Sequence[typing.Any]) -> dict[str, typing.Any]:
        page = max(1, int(request.one("page") or 1))
        total = len(items)
        last = max(1, -(-total // PAGE_SIZE))
        start = (page - 1) * PAGE_SIZE
        return {
            "success": True,
            "data": list(items[start : start + PAGE_SIZE]),
            "meta": {
                "current_page": page,
                "last_page": last,
                "per_page": PAGE_SIZE,
                "total": total,
            },
        }

    def _find_run(self, project: str, key: str) -> dict[str, typing.Any]:
        self._known(project)
        run = self.runs[project].get(key)
        if run is None:
            raise _MissingError(f"test run {key!r} does not exist in {project}")
        return run

    def _find_result(
        self, run: dict[str, typing.Any], identifier: str, kind: str
    ) -> dict[str, typing.Any] | None:
        for result in run["results"]:
            if kind == "key" and identifier in (result["case_key"], result["result_key"]):
                return result
            if kind in ("code", "tr"):
                number = re.sub(r"\D", "", identifier)
                if number and int(number) == result["case_id"]:
                    return result
        return None

    def _status_name(self, value: typing.Any) -> str:
        text = str(value)
        for status in self.statuses:
            if text == str(status["id"]) or text.lower() == status["status"].lower():
                return str(status["status"])
        if text.lower() in _SLUG_TO_NAME:
            return _SLUG_TO_NAME[text.lower()]
        raise _InvalidError(f"unknown status {value!r}")

    # ------------------------------------------------------------------ #
    # handlers: projects, cases, structure
    # ------------------------------------------------------------------ #
    def _projects(self, request: Request) -> Response:
        return 200, self._paged(request, [self._project_view(k) for k in self.projects])

    def _project(self, request: Request, key: str) -> Response:
        self._known(key)
        return 200, {"success": True, "data": self._project_view(key)}

    def _create_project(self, request: Request) -> Response:
        name = request.need("name")
        key = re.sub(r"[^A-Z0-9]", "", name.upper())[:4] or "PRJ"
        while key in self.projects:
            key = f"{key[:3]}{len(self.projects)}"
        self.add_project(key, name)
        return 200, {
            "success": True,
            "message": "Project created",
            "project_key": key,
            "name": name,
        }

    def _analytics(self, request: Request, key: str) -> Response:
        self._known(key)
        counts: Counter[str] = Counter()
        for run in self.runs[key].values():
            counts.update(r["status"] for r in run["results"])
        return 200, {
            "project_key": key,
            "cases": len(self.cases[key]),
            "runs": len(self.runs[key]),
            "defects": len(self.defects[key]),
            "results": dict(counts),
        }

    def _cases_of(self, project: str) -> list[dict[str, typing.Any]]:
        self._known(project)
        return self.cases[project]

    def _cases(self, request: Request, project: str) -> Response:
        cases = self._cases_of(project)
        module = request.one("moduleKey")
        mode = request.one("mode")
        requirement = request.one("requirementKey")
        if module:
            cases = [c for c in cases if c["module_key"] == module]
        if mode:
            cases = [c for c in cases if c["mode"].lower() == mode.lower()]
        if requirement:
            cases = [c for c in cases if c["requirement_key"] == requirement]
        return 200, self._paged(request, [self._case_view(c) for c in cases])

    def _case_detail(self, request: Request, project: str, ident: str) -> Response:
        for case in self._cases_of(project):
            if ident in (case["case_key"], str(case["case_id"]), case["case_code"]):
                return 200, {"success": True, "data": self._case_view(case)}
        raise _MissingError(f"test case {ident!r} does not exist in {project}")

    def _case_steps(self, request: Request, ident: str) -> Response:
        for cases in self.cases.values():
            for case in cases:
                if ident in (case["case_key"], str(case["case_id"]), case["case_code"]):
                    return 200, case["steps"]
        raise _MissingError(f"test case {ident!r} does not exist")

    def _create_module(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        module = self.add_module(project, request.need("moduleName"))
        return 200, {"success": True, "message": "Module created", **module}

    def _module_for(self, project: str, section: str) -> dict[str, typing.Any]:
        for module in self.modules[project]:
            if section in (module["module_key"], module["module_name"]):
                return module
        raise _MissingError(f"module {section!r} does not exist in {project}")

    def _create_case(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        module = self._module_for(project, request.need("sectionKey"))
        case = self.add_case(project, module["module_key"], request.need("caseTitle"))
        return 200, {"success": True, "message": "Test case created", **self._case_view(case)}

    def _create_case_steps(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        module = self._module_for(project, request.need("sectionKey"))
        try:
            template = json.loads(request.one("steps_template") or "{}")
        except ValueError as exc:
            raise _InvalidError("steps_template is not valid JSON") from exc
        steps = [
            {"steps": item.get("steps", ""), "expected_result": item.get("expected_result", "")}
            for _, item in sorted(template.items(), key=lambda kv: kv[0])
        ]
        case = self.add_case(
            project,
            module["module_key"],
            request.need("caseTitle"),
            steps=steps,
            description=request.one("description") or "",
        )
        return 200, {"success": True, "message": "Test case created", **self._case_view(case)}

    def _create_case_text(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        module = self._module_for(project, request.need("sectionKey"))
        steps = [
            {
                "steps": request.one("steps") or "",
                "expected_result": request.one("expected_result") or "",
            }
        ]
        case = self.add_case(
            project,
            module["module_key"],
            request.need("caseTitle"),
            steps=steps,
            description=request.one("description") or "",
        )
        return 200, {"success": True, "message": "Test case created", **self._case_view(case)}

    def _import_cases(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        if not request.files:
            raise _InvalidError("a CSV file is required")
        return 200, {"success": True, "message": "Import queued", "files": request.files}

    def _create_release(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        release = self.add_release(project, request.need("milestone"), "In Progress", "", "")
        return 200, {"success": True, "message": "Milestone created", **release}

    def _plans(self, request: Request, project: str) -> Response:
        self._known(project)
        name = request.one("name")
        plans = [p for p in self.plans[project] if not name or name.lower() in p["name"].lower()]
        return 200, self._paged(request, plans)

    def _create_document(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        document = self.add_document(
            project, request.one("releaseKey") or "", request.need("title")
        )
        return 200, {"success": True, "message": "Document created", **document}

    def _create_requirement(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        requirement = self.add_requirement(
            project,
            request.one("documentKey") or "",
            request.need("title"),
            request.one("desc") or "",
        )
        return 200, {"success": True, "message": "Requirement created", **requirement}

    def _create_defect(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        defect = self.add_defect(
            project,
            request.need("priority"),
            request.need("issueSummary"),
            attachments=request.files,
        )
        return 200, {"success": True, "message": "Defect created", **defect}

    # ------------------------------------------------------------------ #
    # handlers: runs and results
    # ------------------------------------------------------------------ #
    def _runs(self, request: Request, project: str) -> Response:
        self._known(project)
        name = request.one("name")
        runs = [
            self._run_view(r)
            for r in self.runs[project].values()
            if not name or name.lower() in r["testrun"].lower()
        ]
        return 200, self._paged(request, runs)

    def _run_detail(self, request: Request, project: str, key: str) -> Response:
        return 200, {"success": True, "data": self._run_view(self._find_run(project, key))}

    def _run_results(self, request: Request, project: str, key: str) -> Response:
        self._known(project)
        if key in self.runs[project]:
            results = self.runs[project][key]["results"]
        else:
            release = [r for r in self.releases[project] if r["milestone_key"] == key]
            if not release:
                raise _MissingError(f"test run or release {key!r} does not exist in {project}")
            results = [
                r
                for run in self.runs[project].values()
                if run["milestone_key"] == key
                for r in run["results"]
            ]
            wanted = request.one("status")
            if wanted:
                results = [
                    r for r in results if r["status"].lower() == self._status_name(wanted).lower()
                ]
        return 200, self._paged(request, [self._result_view(r) for r in results])

    def _history(self, request: Request, project: str, run_key: str, result_key: str) -> Response:
        run = self._find_run(project, run_key)
        for result in run["results"]:
            if result_key in (result["result_key"], result["case_key"]):
                return 200, result["history"]
        raise _MissingError(f"result {result_key!r} does not exist")

    def _runs_for_case(self, request: Request, ident: str) -> Response:
        found = []
        for runs in self.runs.values():
            for run in runs.values():
                for result in run["results"]:
                    if ident in (result["case_key"], str(result["case_id"]), result["case_code"]):
                        found.append(
                            {
                                "testrun_key": run["testrun_key"],
                                "testrun": run["testrun"],
                                "status": result["status"],
                            }
                        )
        return 200, found

    def _resolve_cases(self, project: str, idents: list[str]) -> list[str]:
        by_ident: dict[str, str] = {}
        for case in self.cases[project]:
            for ident in (case["case_key"], str(case["case_id"]), case["case_code"]):
                by_ident[ident] = case["case_key"]
        keys = []
        for ident in idents:
            if ident not in by_ident:
                raise _InvalidError(f"test case {ident!r} does not exist in {project}")
            keys.append(by_ident[ident])
        return keys

    def _create_run_specific(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        idents = request.many("caseId[]") or request.many("caseId")
        if not idents:
            raise _InvalidError("caseId[] is required")
        keys = self._resolve_cases(project, idents)
        assign_to = request.one("assignTo")
        if not assign_to:
            raise _InvalidError("The parameter assignTo is missing")
        milestone_key = request.one("milestoneKey")
        if not milestone_key:
            raise _InvalidError("The parameter milestoneKey is missing")
        key = self.add_run(
            project,
            request.need("testRun"),
            keys,
            milestone_key=milestone_key,
            assigned_to=assign_to,
        )
        # the instance wraps the row it created in data, and so does this
        return 200, {
            "success": True,
            "message": "Test run created",
            "data": [
                {
                    "testrun_id": key,
                    "testrun_key": key,
                    "project_id": project,
                    "name": request.need("testRun"),
                    "assign_user_id": assign_to,
                    "milestone_id": milestone_key,
                    "case_count": len(keys),
                }
            ],
        }

    def _create_run_modules(self, request: Request) -> Response:
        project = request.need("projectKey")
        self._known(project)
        modules = request.many("moduleKey[]") or request.many("moduleKey")
        if not modules:
            raise _InvalidError("moduleKey[] is required")
        mode = request.one("mode")
        keys = [
            c["case_key"]
            for c in self.cases[project]
            if c["module_key"] in modules and (not mode or c["mode"].lower() == mode.lower())
        ]
        if not keys:
            raise _InvalidError("no test cases match those modules")
        assign_to = request.one("assignTo")
        if not assign_to:
            raise _InvalidError("The parameter assignTo is missing")
        milestone_key = request.one("milestoneKey")
        if not milestone_key:
            raise _InvalidError("The parameter milestoneKey is missing")
        key = self.add_run(
            project,
            request.need("testRun"),
            keys,
            milestone_key=milestone_key,
            assigned_to=assign_to,
        )
        return 200, {
            "success": True,
            "message": "Test run created",
            "data": [
                {
                    "testrun_id": key,
                    "testrun_key": key,
                    "project_id": project,
                    "name": request.need("testRun"),
                    "assign_user_id": assign_to,
                    "milestone_id": milestone_key,
                    "case_count": len(keys),
                }
            ],
        }

    def _update_status(self, request: Request) -> Response:
        run = self._find_run(request.need("project"), request.need("test_run"))
        wanted = request.need("run_result")
        for result in run["results"]:
            if wanted in (result["result_key"], result["case_key"]):
                self._apply(
                    result, self._status_name(request.need("status")), request.one("comments")
                )
                return 200, {"success": True, "message": "Status updated"}
        raise _MissingError(f"result {wanted!r} does not exist")

    def _bulk_update(self, request: Request) -> Response:
        run = self._find_run(request.need("project"), request.need("test_run"))
        name = self._status_name(request.need("status"))
        for result in run["results"]:
            self._apply(result, name, None)
        return 200, {"success": True, "message": f"{len(run['results'])} results updated"}

    def _multiple(self, request: Request, field: str, kind: str) -> Response:
        run = self._find_run(request.need("project"), request.need("test_run"))
        try:
            payload = json.loads(request.need(field))
        except ValueError as exc:
            raise _InvalidError(f"{field} is not valid JSON") from exc
        updated, missing = 0, []
        for item in payload.values():
            result = self._find_result(run, str(item["case"]), kind)
            if result is None:
                missing.append(item["case"])
                continue
            self._apply(result, self._status_name(item["status"]), request.one("comments"))
            updated += 1
        if missing:
            return 422, {
                "success": False,
                "message": f"cases not in this run: {', '.join(map(str, missing))}",
                "updated": updated,
            }
        return 200, {"success": True, "message": "Status updated", "updated": updated}

    def _multiple_by_code(self, request: Request) -> Response:
        return self._multiple(request, "result", "code")

    def _multiple_by_tr(self, request: Request) -> Response:
        return self._multiple(request, "result", "tr")

    def _multiple_by_key(self, request: Request) -> Response:
        return self._multiple(request, "cases", "key")

    def _add_results(self, request: Request) -> Response:
        run = self._find_run(request.need("project"), request.need("test_run"))
        name = self._status_name(request.need("status"))
        wanted = request.many("run_result[]")
        if not wanted:
            raise _InvalidError("run_result[] is required")
        done = 0
        for result in run["results"]:
            if result["result_key"] in wanted or result["case_key"] in wanted:
                self._apply(result, name, request.one("comments"))
                result["time_spent"] = request.one("time_spent") or result["time_spent"]
                result["attachments"] = result.get("attachments", 0) + request.files
                done += 1
        return 200, {
            "success": True,
            "message": "Results added",
            "updated": done,
            "files": request.files,
        }

    def _update_steps(self, request: Request) -> Response:
        self._find_run(request.need("project"), request.need("test_run"))
        steps = request.many("result_step[]")
        if not steps:
            raise _InvalidError("result_step[] is required")
        return 200, {"success": True, "message": "Step statuses updated", "updated": len(steps)}

    # ------------------------------------------------------------------ #
    # handlers: reports
    # ------------------------------------------------------------------ #
    def _report_modules(self, request: Request, ident: str) -> Response:
        project = self._project_key(ident)
        rows = [
            {
                "module_key": m["module_key"],
                "module_name": m["module_name"],
                "cases": sum(1 for c in self.cases[project] if c["module_key"] == m["module_key"]),
            }
            for m in self.modules[project]
        ]
        return 200, {"data": rows}

    def _report_issues(self, request: Request, ident: str) -> Response:
        project = self._project_key(ident)
        counts = Counter(d["status"] for d in self.defects[project])
        return 200, {"total": len(self.defects[project]), "by_status": dict(counts)}

    def _report_requirements(self, request: Request, ident: str) -> Response:
        project = self._project_key(ident)
        return 200, {"total": len(self.requirements[project])}


class _MissingError(Exception):
    pass


class _InvalidError(Exception):
    pass


class Request:
    """The parameters of one request, with the small helpers handlers use."""

    def __init__(self, params: Params, files: int = 0) -> None:
        self.params = params
        self.files = files

    def one(self, name: str) -> str | None:
        values = self.params.get(name)
        return values[-1] if values and values[-1] != "" else None

    def many(self, name: str) -> list[str]:
        return [v for v in self.params.get(name, []) if v != ""]

    def need(self, name: str) -> str:
        value = self.one(name)
        if value is None:
            raise _InvalidError(f"{name} is required")
        return value
