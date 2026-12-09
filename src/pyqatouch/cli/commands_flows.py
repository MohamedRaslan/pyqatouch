"""Flow commands: filtered runs, JUnit sync, run reports, filtered case lists."""

from __future__ import annotations

import argparse
import typing

from pyqatouch.cli import render
from pyqatouch.cli.commands_read import CASE_COLUMNS, RUN_COLUMNS
from pyqatouch.cli.context import Context
from pyqatouch.flows import CaseFilter
from pyqatouch.models import Record

RUN_RESULT_COLUMNS: list[render.Column] = [
    ("case", ("case_id", "case_key", "case", "code")),
    ("title", ("title", "case_title")),
    ("status", ("status",)),
    ("assigned", ("assigned_user", "assigned_to")),
]


def add_filter_arguments(parser: argparse.ArgumentParser) -> None:
    """Attach the case-filter flags shared by `cases filter` and the flows."""
    group = parser.add_argument_group("case filter")
    group.add_argument(
        "--filter",
        help="filter expression, e.g. 'mode=automation module=Payments title~checkout'",
    )
    group.add_argument("--module", action="append", default=[], help="module key or name")
    group.add_argument("--mode", choices=["automation", "manual"])
    group.add_argument("--requirement", help="requirement key")
    group.add_argument("--title-contains", help="case-insensitive substring of the title")
    group.add_argument("--tag", action="append", default=[], help="tag the case must carry")
    group.add_argument("--status", action="append", default=[], help="case status to keep")
    group.add_argument("--case", action="append", default=[], help="explicit case key")
    group.add_argument("--limit", type=int, help="stop after this many cases")
    group.add_argument(
        "--max-pages", type=int, default=20, help="how far to page while filtering (default 20)"
    )


def build_case_filter(args: argparse.Namespace) -> CaseFilter:
    """Merge the flags with a ``--filter`` expression, flags winning."""
    base = CaseFilter.parse(args.filter) if getattr(args, "filter", None) else CaseFilter()
    return base.replace(
        modules=tuple(args.module) if getattr(args, "module", None) else base.modules,
        mode=args.mode or base.mode,
        requirement=args.requirement or base.requirement,
        title_contains=getattr(args, "title_contains", None) or base.title_contains,
        tags=tuple(args.tag) if getattr(args, "tag", None) else base.tags,
        statuses=tuple(args.status) if getattr(args, "status", None) else base.statuses,
        keys=tuple(args.case) if getattr(args, "case", None) else base.keys,
        limit=args.limit if args.limit is not None else base.limit,
        max_pages=args.max_pages if args.max_pages is not None else base.max_pages,
    )


# ------------------------------------------------------------------ cases
def cmd_cases_filter(ctx: Context, args: argparse.Namespace) -> int:
    case_filter = build_case_filter(args)
    project_key = ctx.resolve_project(args.project)
    matches = ctx.client().flows.filter_cases(project_key, case_filter)
    if not ctx.json_mode:
        render.warn(ctx.console, f"filter: {case_filter.describe()}")
    render.emit_records(
        matches,
        CASE_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Matching cases in {project_key}",
        empty="No case matches that filter.",
    )
    return 0


def cmd_cases_runs(ctx: Context, args: argparse.Namespace) -> int:
    render.emit_records(
        ctx.client().testruns.runs_for_case(args.case),
        RUN_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Runs holding case {args.case}",
    )
    return 0


def cmd_runs_results_for_release(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    render.emit_records(
        ctx.client().testruns.results_for_release(project_key, args.release, status=args.status),
        RUN_RESULT_COLUMNS,
        ctx.console,
        json_mode=ctx.json_mode,
        title=f"Results for release {args.release}",
    )
    return 0


# ------------------------------------------------------------------ flows
def cmd_flows_create_run(ctx: Context, args: argparse.Namespace) -> int:
    case_filter = build_case_filter(args)
    project_key = ctx.resolve_project(args.project)
    plan = ctx.client().flows.create_run_from_filter(
        project_key,
        args.name,
        case_filter,
        assign_to=args.assign_to,
        release=args.release,
        tags=args.tags,
        dry_run=args.dry_run,
    )
    payload = plan.to_dict()
    if ctx.json_mode:
        render.emit_json(payload, ctx.console)
        return 0

    if args.dry_run:
        render.warn(
            ctx.console,
            f"would call {plan.endpoint} with {len(plan.case_keys)} case(s): {case_filter.describe()}",
        )
        if plan.case_keys:
            render.emit_records(
                [Record({"case": key}) for key in plan.case_keys],
                [("case", ("case",))],
                ctx.console,
                json_mode=False,
                title="Cases that would go into the run",
            )
        else:
            render.emit_record(
                Record({"payload": payload["payload"]}),
                ctx.console,
                json_mode=False,
                title="Payload",
            )
        return 0

    render.emit_record(
        plan.run or Record({"run_key": plan.run_key}),
        ctx.console,
        json_mode=False,
        title=f"Created run {plan.run_key} with {len(plan.case_keys)} case(s)",
    )
    return 0


def cmd_flows_push_junit(ctx: Context, args: argparse.Namespace) -> int:
    case_filter = build_case_filter(args)
    project_key = ctx.resolve_project(args.project)
    report = ctx.client().flows.push_junit(
        project_key,
        args.file,
        run_key=args.run,
        run_name=args.run_name,
        case_filter=case_filter,
        comments=args.comments,
        identifier=args.identifier,
        chunk_size=args.chunk_size,
        skip_unmatched=args.skip_unmatched,
        assign_to=args.assign_to,
        release=args.release,
        dry_run=args.dry_run,
    )
    if ctx.json_mode:
        render.emit_json(report, ctx.console)
        return 0
    if args.dry_run:
        render.warn(
            ctx.console,
            f"would push {report['results']} result(s) into a new run "
            f"({case_filter.describe()}); nothing sent",
        )
        return 0
    render.success(
        ctx.console,
        f"pushed {report['pushed']} result(s) into run {report['run_key']}"
        + (" (run created)" if report["created_run"] else ""),
    )
    return 0


def cmd_flows_report(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    report = ctx.client().flows.report_run(project_key, args.run, max_pages=args.max_pages)
    if ctx.json_mode:
        render.emit_json(report, ctx.console)
        return 0
    render.emit_record(
        Record({key: value for key, value in report.items() if key != "failed_cases"}),
        ctx.console,
        json_mode=False,
        title=f"Run {args.run}",
    )
    if report["failed_cases"]:
        ctx.console.print("failed or blocked: " + ", ".join(report["failed_cases"][:20]))
    return 0 if report["green"] else 1


FLOW_HANDLERS: dict[str, typing.Callable[[Context, argparse.Namespace], int]] = {
    "cases filter": cmd_cases_filter,
    "cases runs": cmd_cases_runs,
    "runs results-for-release": cmd_runs_results_for_release,
    "flows create-run": cmd_flows_create_run,
    "flows push-junit": cmd_flows_push_junit,
    "flows report": cmd_flows_report,
}

__all__ = ["FLOW_HANDLERS", "add_filter_arguments", "build_case_filter"]
