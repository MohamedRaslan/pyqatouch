"""Read-only commands: list, get, count, summary."""

from __future__ import annotations

import argparse
import time
import typing

from pyqatouch.cli import render
from pyqatouch.cli.context import Context
from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.export import to_xml, write_report
from pyqatouch.models import Record

PROJECT_COLUMNS: list[render.Column] = [
    ("key", ("project_key", "key", "id")),
    ("name", ("name", "project_name")),
    ("cases", ("testcase_count", "test_case_count")),
    ("runs", ("testrun_count", "test_run_count")),
    ("defects", ("defect_count",)),
    ("releases", ("milestone_count",)),
]

CASE_COLUMNS: list[render.Column] = [
    ("key", ("case_key", "key", "id", "case_id")),
    ("title", ("title", "case_title", "name")),
    ("module", ("module_name", "module")),
    ("mode", ("mode", "case_mode")),
    ("status", ("status",)),
]

MODULE_COLUMNS: list[render.Column] = [
    ("key", ("module_key", "key", "id")),
    ("name", ("module_name", "name", "title")),
    ("parent", ("parent_key", "parent")),
]

RELEASE_COLUMNS: list[render.Column] = [
    ("key", ("milestone_key", "key", "id", "release_key")),
    ("name", ("milestone", "name", "title")),
    ("status", ("status",)),
    ("starts", ("start_date", "start")),
    ("ends", ("end_date", "end")),
]

PLAN_COLUMNS: list[render.Column] = [
    ("key", ("testplan_key", "plan_key", "key", "id")),
    ("name", ("name", "title", "testplan")),
]

RUN_COLUMNS: list[render.Column] = [
    ("key", ("testrun_key", "run_key", "key", "id", "test_run_key")),
    ("name", ("testrun", "name", "title", "test_run_name")),
    ("release", ("milestone", "milestone_name", "release")),
    ("status", ("status",)),
    ("assigned", ("assigned_to", "assigned_user", "assign_to")),
]

RESULT_COLUMNS: list[render.Column] = [
    ("result", ("result_key", "run_result_key", "key", "id")),
    ("case", ("case_id", "case_key", "case")),
    ("title", ("title", "case_title")),
    ("status", ("status",)),
    ("assigned", ("assigned_user", "assigned_to")),
]

DEFECT_COLUMNS: list[render.Column] = [
    ("key", ("defect_key", "key", "id", "issue_key")),
    ("summary", ("issue_summary", "summary", "title")),
    ("priority", ("priority",)),
    ("status", ("status",)),
    ("severity", ("severity",)),
]

REQUIREMENT_COLUMNS: list[render.Column] = [
    ("key", ("requirement_key", "key", "id")),
    ("title", ("title", "name")),
    ("status", ("status",)),
]

DOCUMENT_COLUMNS: list[render.Column] = [
    ("key", ("document_key", "key", "id")),
    ("title", ("title", "name")),
]

WORKSPACE_COLUMNS: list[render.Column] = [
    ("key", ("workspace_key", "key", "id")),
    ("name", ("name", "title", "workspace")),
]

STATUS_COLUMNS: list[render.Column] = [
    ("id", ("id", "status_id")),
    ("name", ("status", "name", "title")),
]


# ---------------------------------------------------------------- config
def cmd_config_show(ctx: Context, args: argparse.Namespace) -> int:
    from pyqatouch.config import load_settings
    from pyqatouch.utils import redact

    settings = load_settings(
        profile=args.profile,
        domain=args.domain,
        api_token=args.api_token,
        base_url=args.base_url,
        rate_limit=args.rate_limit,
        env_file=args.env_file,
        config_file=args.config,
    )
    payload = {
        "profile": settings.profile,
        "domain": settings.domain or "<unset>",
        "api_token": redact(settings.api_token),
        "base_url": settings.base_url,
        "rate_limit": settings.rate_limit,
        "source": settings.source,
    }
    if ctx.json_mode:
        render.emit_json(payload, ctx.console)
    else:
        render.emit_record(Record(payload), ctx.console, json_mode=False, title="pyqatouch config")
    return 0


def cmd_config_path(ctx: Context, args: argparse.Namespace) -> int:
    from pyqatouch.config import config_path

    path = config_path(args.config)
    if ctx.json_mode:
        render.emit_json({"config_path": str(path), "exists": path.exists()}, ctx.console)
    else:
        ctx.console.print(str(path))
    return 0


def cmd_doctor(ctx: Context, args: argparse.Namespace) -> int:
    """Check the credentials and the connection in one go."""
    started = time.perf_counter()
    client = ctx.client()
    projects = client.projects.get_list()
    elapsed = (time.perf_counter() - started) * 1000
    payload = {
        "domain": client.domain,
        "base_url": client.base_url,
        "rate_limit": client.settings.rate_limit,
        "projects": len(projects),
        "latency_ms": round(elapsed, 1),
        "status": "ok",
    }
    if ctx.json_mode:
        render.emit_json(payload, ctx.console)
        return 0

    table_rows = [
        ("domain", client.domain),
        ("api token", "set" if client.api_token else "missing"),
        ("base url", client.base_url),
        ("rate limit", f"{client.settings.rate_limit}/min"),
        ("projects visible", str(len(projects))),
        ("round trip", f"{elapsed:.0f} ms"),
    ]
    from rich.table import Table

    table = Table(show_header=False, box=None, pad_edge=False)
    table.add_column("check", style="bold")
    table.add_column("result")
    for key, value in table_rows:
        table.add_row(key, value)
    ctx.console.print(table)
    render.success(ctx.console, "QA Touch answered")
    return 0


# -------------------------------------------------------------- projects
def cmd_projects_list(ctx: Context, args: argparse.Namespace) -> int:
    render.emit_records(
        ctx.client().projects.get_list(),
        PROJECT_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Projects",
    )
    return 0


def cmd_projects_get(ctx: Context, args: argparse.Namespace) -> int:
    project = ctx.client().projects.get(args.project)
    render.emit_record(
        project, ctx.console, json_mode=ctx.json_mode, title=f"Project {args.project}"
    )
    return 0


def cmd_projects_count(ctx: Context, args: argparse.Namespace) -> int:
    render.emit_value(
        ctx.client().projects.count(), ctx.console, json_mode=ctx.json_mode, label="projects"
    )
    return 0


def cmd_projects_analytics(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_record(
        ctx.client().projects.analytics(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Analytics {project_key}",
    )
    return 0


# ----------------------------------------------------------------- cases
def cmd_cases_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    client = ctx.client()
    if args.all:
        records = client.testcases.collect(
            f"getAllTestCases/{project_key}",
            {"mode": args.mode},
            max_pages=args.max_pages,
        )
    else:
        records = client.testcases.get_list(
            project_key,
            mode=args.mode,
            module_key=args.module,
            page=args.page,
        )
    render.emit_records(
        records, CASE_COLUMNS, ctx.console, json_mode=ctx.json_mode, title="Test cases"
    )
    return 0


def cmd_cases_get(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_record(
        ctx.client().testcases.get(project_key, args.case),
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Case {args.case}",
    )
    return 0


def cmd_cases_steps(ctx: Context, args: argparse.Namespace) -> int:
    steps = ctx.client().testcases.get_steps(args.case)
    columns: list[render.Column] = [
        ("#", ("step_no", "order", "index")),
        ("step", ("steps", "step", "description")),
        ("expected", ("expected_result", "expected", "result")),
    ]
    render.emit_records(steps, columns, ctx.console, json_mode=ctx.json_mode, title="Steps")
    return 0


def cmd_cases_count(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_value(
        ctx.client().testcases.count(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        label="test cases",
    )
    return 0


def cmd_cases_search(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    matches = ctx.client().testcases.search(
        project_key, args.query, limit=args.limit, max_pages=args.max_pages
    )
    render.emit_records(
        matches,
        CASE_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Matches for {args.query!r}",
    )
    return 0


# --------------------------------------------------------------- modules
def cmd_modules_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().modules.get_list(project_key),
        MODULE_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Modules",
    )
    return 0


def cmd_modules_count(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_value(
        ctx.client().modules.count(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        label="modules",
    )
    return 0


# -------------------------------------------------------------- releases
def cmd_releases_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().releases.get_list(project_key),
        RELEASE_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Releases",
    )
    return 0


def cmd_releases_count(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_value(
        ctx.client().releases.count(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        label="releases",
    )
    return 0


# ----------------------------------------------------------- test plans
def cmd_plans_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().testplans.get_list(project_key, name=args.name),
        PLAN_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Test plans",
    )
    return 0


def cmd_plans_count(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_value(
        ctx.client().testplans.count(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        label="test plans",
    )
    return 0


# ------------------------------------------------------------ test runs
def cmd_runs_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().testruns.get_list(project_key, name=args.name, page=args.page),
        RUN_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Test runs",
    )
    return 0


def cmd_runs_get(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_record(
        ctx.client().testruns.get_detail(project_key, args.run),
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Run {args.run}",
    )
    return 0


def cmd_runs_count(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_value(
        ctx.client().testruns.count(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        label="test runs",
    )
    return 0


def cmd_runs_results(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    client = ctx.client()
    if args.all:
        records = client.testruns.collect(
            f"testRunResults/{project_key}/{args.run}", max_pages=args.max_pages
        )
    else:
        records = client.testruns.get_results(project_key, args.run, page=args.page)
    render.emit_records(
        records, RESULT_COLUMNS, ctx.console, json_mode=ctx.json_mode, title=f"Results {args.run}"
    )
    return 0


def cmd_runs_summary(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    summary = ctx.client().testruns.summary(project_key, args.run, max_pages=args.max_pages)
    if ctx.json_mode:
        render.emit_json(summary, ctx.console)
        return 0
    ctx.console.print(
        f"Run [bold]{args.run}[/bold]: {summary['total']} result(s), "
        f"pass rate [bold]{summary['pass_rate']}%[/bold]"
    )
    for status, count in sorted(summary["counts"].items()):
        ctx.console.print(f"  {status}: {count}")
    return 0


def cmd_runs_users(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    columns: list[render.Column] = [
        ("key", ("user_key", "key", "id")),
        ("name", ("name", "user_name", "title")),
        ("email", ("email", "user_email")),
    ]
    render.emit_records(
        ctx.client().testruns.available_users(project_key),
        columns,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Users",
    )
    return 0


def cmd_statuses_list(ctx: Context, args: argparse.Namespace) -> int:
    render.emit_records(
        ctx.client().testruns.get_statuses(),
        STATUS_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Run result statuses",
    )
    return 0


# --------------------------------------------------------------- defects
def cmd_defects_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().defects.get_list(project_key),
        DEFECT_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Defects",
    )
    return 0


def cmd_defects_count(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_value(
        ctx.client().defects.count(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        label="defects",
    )
    return 0


def cmd_defects_meta(ctx: Context, args: argparse.Namespace) -> int:
    metadata = ctx.client().defects.metadata()
    if ctx.json_mode:
        render.emit_json(
            {key: render.to_plain(value) for key, value in metadata.items()}, ctx.console
        )
        return 0
    for name, records in metadata.items():
        render.emit_records(
            records,
            [("value", ("name", "title", "status", "severity", "priority", "key", "id"))],
            ctx.console,
            json_mode=False,
            title=name.replace("_", " ").title(),
        )
    return 0


# ---------------------------------------------------------- requirements
def cmd_requirements_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().requirements.get_list(project_key),
        REQUIREMENT_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Requirements",
    )
    return 0


def cmd_requirements_count(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_value(
        ctx.client().requirements.count(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        label="requirements",
    )
    return 0


def cmd_requirements_documents(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().requirements.get_documents(project_key),
        DOCUMENT_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Requirement documents",
    )
    return 0


# ----------------------------------------------------------- workspaces
def cmd_workspaces_list(ctx: Context, args: argparse.Namespace) -> int:
    render.emit_records(
        ctx.client().workspaces.get_list(),
        WORKSPACE_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Workspaces",
    )
    return 0


# -------------------------------------------------------------- reports
def cmd_reports(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    client = ctx.client()
    handler = {
        "analytics": client.reports.project_analytics,
        "modules": client.reports.module_statistics,
        "issues": client.reports.issue_statistics,
        "requirements": client.reports.requirement_statistics,
    }[args.report_kind]
    render.emit_record(
        handler(project_key),
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"{args.report_kind} report",
    )
    return 0


# --------------------------------------------------------------- export
def cmd_export(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    results = list(
        ctx.client().testruns.iter_results(project_key, args.run, max_pages=args.max_pages)
    )
    if not results:
        raise QATouchValidationError(f"run {args.run} in {project_key} has no results to export")
    suite_name = args.suite_name or f"{project_key} {args.run}"
    options = {"suite_name": suite_name, "project_key": project_key, "run_key": args.run}

    if args.out == "-":
        ctx.console.print(to_xml(results, **options), markup=False, highlight=False, soft_wrap=True)
        return 0

    summary = write_report(results, args.out or f"{args.run}-junit.xml", **options)
    if ctx.json_mode:
        render.emit_json(summary.to_dict(), ctx.console)
    else:
        render.success(
            ctx.console,
            f"wrote {summary.tests} test(s) in {summary.suites} suite(s) to {summary.path} "
            f"({summary.failures} failed, {summary.skipped} skipped)",
        )
    return 0


# ---------------------------------------------------------- attachments
ATTACHMENT_COLUMNS: list[render.Column] = [
    ("name", ("name",)),
    ("size", ("size",)),
    ("source", ("source",)),
    ("url", ("url",)),
]


def cmd_attachments_list(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    found = ctx.client().attachments.list_for_run(project_key, args.run, max_pages=args.max_pages)
    render.emit_records(
        [Record(attachment.to_dict()) for attachment in found],
        ATTACHMENT_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Attachments in run {args.run}",
        empty="The results of this run carry no attachments.",
    )
    return 0


def cmd_attachments_download(ctx: Context, args: argparse.Namespace) -> int:
    path = ctx.client().attachments.download(args.url, args.out, filename=args.name)
    if ctx.json_mode:
        render.emit_json({"path": str(path), "url": args.url}, ctx.console)
    else:
        render.success(ctx.console, f"downloaded {args.url} to {path}")
    return 0


READ_HANDLERS: dict[str, typing.Callable[[Context, argparse.Namespace], int]] = {
    "config show": cmd_config_show,
    "config path": cmd_config_path,
    "doctor": cmd_doctor,
    "projects list": cmd_projects_list,
    "projects get": cmd_projects_get,
    "projects count": cmd_projects_count,
    "projects analytics": cmd_projects_analytics,
    "cases list": cmd_cases_list,
    "cases get": cmd_cases_get,
    "cases steps": cmd_cases_steps,
    "cases count": cmd_cases_count,
    "cases search": cmd_cases_search,
    "modules list": cmd_modules_list,
    "modules count": cmd_modules_count,
    "releases list": cmd_releases_list,
    "releases count": cmd_releases_count,
    "plans list": cmd_plans_list,
    "plans count": cmd_plans_count,
    "runs list": cmd_runs_list,
    "runs get": cmd_runs_get,
    "runs count": cmd_runs_count,
    "runs results": cmd_runs_results,
    "runs summary": cmd_runs_summary,
    "runs users": cmd_runs_users,
    "statuses list": cmd_statuses_list,
    "defects list": cmd_defects_list,
    "defects count": cmd_defects_count,
    "defects meta": cmd_defects_meta,
    "requirements list": cmd_requirements_list,
    "requirements count": cmd_requirements_count,
    "requirements documents": cmd_requirements_documents,
    "workspaces list": cmd_workspaces_list,
    "reports": cmd_reports,
    "export": cmd_export,
    "attachments list": cmd_attachments_list,
    "attachments download": cmd_attachments_download,
}
