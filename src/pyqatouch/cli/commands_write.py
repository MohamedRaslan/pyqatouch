"""Commands that change something in QA Touch."""

from __future__ import annotations

import argparse
import csv
import getpass
import json
import pathlib
import typing

from pyqatouch.cli import render
from pyqatouch.cli.commands_read import RESULT_COLUMNS
from pyqatouch.cli.context import Context
from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.junit import build_mapping, parse_junit, to_results
from pyqatouch.models import Record


# ---------------------------------------------------------------- config
def cmd_config_init(ctx: Context, args: argparse.Namespace) -> int:
    from pyqatouch.config import write_profile

    domain = args.domain or input("QA Touch domain (e.g. acme): ").strip()
    api_token = args.api_token or getpass.getpass("QA Touch api-token: ").strip()
    if not domain or not api_token:
        raise QATouchValidationError("domain and api-token are both required")

    path = write_profile(
        args.profile or "default",
        domain=domain,
        api_token=api_token,
        base_url=args.base_url,
        rate_limit=args.rate_limit,
        path=args.config,
    )
    if ctx.json_mode:
        render.emit_json(
            {"config_path": str(path), "profile": args.profile or "default"}, ctx.console
        )
    else:
        render.success(ctx.console, f"saved profile {args.profile or 'default'} to {path}")
    return 0


# -------------------------------------------------------------- projects
def cmd_projects_create(ctx: Context, args: argparse.Namespace) -> int:
    if args.dry_run:
        render.warn(ctx.console, f"would create project {args.name!r}")
        return 0
    project = ctx.client().projects.create(args.name)
    render.emit_record(project, ctx.console, json_mode=ctx.json_mode, title="Created project")
    return 0


# --------------------------------------------------------------- modules
def cmd_modules_create(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would create module {args.name!r} in {project_key}")
        return 0
    module = ctx.client().modules.create(project_key, args.name, parent_key=args.parent)
    render.emit_record(module, ctx.console, json_mode=ctx.json_mode, title="Created module")
    return 0


# -------------------------------------------------------------- releases
def cmd_releases_create(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would create release {args.name!r} in {project_key}")
        return 0
    release = ctx.client().releases.create(project_key, args.name)
    render.emit_record(release, ctx.console, json_mode=ctx.json_mode, title="Created release")
    return 0


# ----------------------------------------------------------------- cases
def cmd_cases_create(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    steps: list[dict[str, str]] = []
    if args.steps_file:
        payload = json.loads(pathlib.Path(args.steps_file).read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise QATouchValidationError("--steps-file must contain a JSON list of steps")
        steps = payload
    elif args.step:
        steps = [{"step": step, "expected_result": ""} for step in args.step]

    if args.dry_run:
        render.warn(
            ctx.console,
            f"would create case {args.title!r} in {project_key}/{args.section} ({len(steps)} steps)",
        )
        return 0

    client = ctx.client()
    if steps:
        case = client.testcases.create_with_steps(
            project_key, args.section, args.title, steps, description=args.description
        )
    else:
        case = client.testcases.create(project_key, args.section, args.title)
    render.emit_record(case, ctx.console, json_mode=ctx.json_mode, title="Created case")
    return 0


def cmd_cases_import(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would import {args.file} into {project_key}")
        return 0
    result = ctx.client().testcases.import_csv(project_key, args.file)
    render.emit_record(result, ctx.console, json_mode=ctx.json_mode, title="Import result")
    return 0


# ------------------------------------------------------------------ runs
def cmd_runs_create(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if not args.case and not args.module:
        raise QATouchValidationError("pass at least one --case or --module")
    if args.case and args.module:
        raise QATouchValidationError("use --case or --module, not both")

    if args.dry_run:
        target = f"{len(args.case)} case(s)" if args.case else f"{len(args.module)} module(s)"
        render.warn(ctx.console, f"would create run {args.name!r} from {target} in {project_key}")
        return 0

    client = ctx.client()
    if args.case:
        run = client.testruns.create_specific(
            project_key,
            args.name,
            args.case,
            assign_to=args.assign_to,
            milestone_key=args.release,
            tags=args.tags,
        )
    else:
        run = client.testruns.create_from_modules(
            project_key,
            args.name,
            args.module,
            assign_to=args.assign_to,
            milestone_key=args.release,
            mode=args.mode,
        )
    render.emit_record(run, ctx.console, json_mode=ctx.json_mode, title="Created run")
    return 0


# --------------------------------------------------------------- results
def _parse_result_pairs(pairs: typing.Sequence[str]) -> list[tuple[str, str]]:
    parsed: list[tuple[str, str]] = []
    for raw in pairs:
        if "=" not in raw:
            raise QATouchValidationError(f"--result expects CASE=STATUS, got {raw!r}")
        case, _, status = raw.partition("=")
        parsed.append((case.strip(), status.strip()))
    return parsed


def _load_results_file(path: str) -> list[typing.Any]:
    file_path = pathlib.Path(path)
    if not file_path.exists():
        raise QATouchValidationError(f"no such file: {path}")
    if file_path.suffix.lower() == ".csv":
        with file_path.open(newline="", encoding="utf-8") as handle:
            rows = [row for row in csv.reader(handle) if row]
        if rows and rows[0] and rows[0][0].strip().lower() in {"case", "case_code", "code"}:
            rows = rows[1:]
        return [(row[0].strip(), row[1].strip()) for row in rows if len(row) >= 2]
    payload = json.loads(file_path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        return [(case, status) for case, status in payload.items()]
    if isinstance(payload, list):
        return payload
    raise QATouchValidationError("results file must be a JSON list or object")


def _gather_results(args: argparse.Namespace) -> list[typing.Any]:
    collected: list[typing.Any] = []
    if getattr(args, "result", None):
        collected.extend(_parse_result_pairs(args.result))
    if getattr(args, "file", None):
        collected.extend(_load_results_file(args.file))
    if not collected:
        raise QATouchValidationError("pass --result CASE=STATUS or --file results.json")
    return collected


def cmd_results_update(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(
            ctx.console,
            f"would set {args.result} to {args.status} in run {args.run} ({project_key})",
        )
        return 0
    result = ctx.client().results.update_status(
        project_key, args.run, args.result, args.status, comments=args.comments
    )
    render.emit_record(result, ctx.console, json_mode=ctx.json_mode, title="Result updated")
    return 0


def cmd_results_update_many(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    results = _gather_results(args)
    client = ctx.client()
    described = client.results.describe(results)

    if args.dry_run:
        render.emit_records(
            [Record(row) for row in described],
            [("case", ("case",)), ("status", ("status",)), ("status id", ("status_id",))],
            ctx.console,
            json_mode=ctx.json_mode,
            title="Dry run: nothing sent",
        )
        return 0

    responses = client.results.push_results(
        project_key,
        args.run,
        results,
        identifier=args.identifier,
        comments=args.comments,
        chunk_size=args.chunk_size,
    )
    if ctx.json_mode:
        render.emit_json({"pushed": len(results), "responses": responses}, ctx.console)
    else:
        render.success(
            ctx.console,
            f"pushed {len(results)} result(s) to run {args.run} in {len(responses)} call(s)",
        )
    return 0


def cmd_results_add(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(
            ctx.console,
            f"would add status {args.status} with {len(args.attachment)} attachment(s) "
            f"to {len(args.result)} result(s)",
        )
        return 0
    result = ctx.client().results.add_results(
        project_key,
        args.status,
        args.run,
        args.result,
        files_paths=args.attachment,
        comments=args.comments,
        time_spent=args.time_spent,
    )
    render.emit_record(result, ctx.console, json_mode=ctx.json_mode, title="Result updated")
    return 0


def cmd_results_bulk(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would set every result in run {args.run} to {args.status}")
        return 0
    result = ctx.client().results.bulk_update(project_key, args.run, args.status)
    render.emit_record(result, ctx.console, json_mode=ctx.json_mode, title="Bulk update")
    return 0


def cmd_results_steps(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would set {len(args.step)} step(s) to {args.status}")
        return 0
    result = ctx.client().results.update_steps(
        project_key, args.run, args.step, args.status, comments=args.comments
    )
    render.emit_record(result, ctx.console, json_mode=ctx.json_mode, title="Steps updated")
    return 0


def cmd_results_history(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    columns: list[render.Column] = [
        ("status", ("status",)),
        ("comments", ("comments", "comment")),
        ("by", ("updated_by", "user", "modified_by")),
        ("at", ("updated_at", "modified_at", "date")),
    ]
    render.emit_records(
        ctx.client().testruns.result_history(project_key, args.run, args.result),
        columns,
        ctx.console,
        json_mode=ctx.json_mode,
        title="Result history",
    )
    return 0


# --------------------------------------------------------------- defects
def cmd_defects_create(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would file defect {args.summary!r} ({args.priority})")
        return 0
    defect = ctx.client().defects.create(
        project_key, args.priority, args.summary, files_paths=args.attachment
    )
    render.emit_record(defect, ctx.console, json_mode=ctx.json_mode, title="Filed defect")
    return 0


# ---------------------------------------------------------- requirements
def cmd_requirements_create_doc(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would create requirement document {args.title!r}")
        return 0
    document = ctx.client().requirements.create_document(project_key, args.release, args.title)
    render.emit_record(document, ctx.console, json_mode=ctx.json_mode, title="Created document")
    return 0


def cmd_requirements_create(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    if args.dry_run:
        render.warn(ctx.console, f"would create requirement {args.title!r}")
        return 0
    requirement = ctx.client().requirements.create(
        project_key, args.document, args.title, args.description or ""
    )
    render.emit_record(
        requirement, ctx.console, json_mode=ctx.json_mode, title="Created requirement"
    )
    return 0


# ----------------------------------------------------------------- junit
def cmd_junit_push(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    cases = parse_junit(args.file)
    mapping = build_mapping(args.map or [])
    results, unmatched = to_results(cases, mapping=mapping)

    if not results:
        raise QATouchValidationError(
            "no test in the JUnit report maps to a QA Touch case; "
            "name tests with a TR code or pass --map NAME=CASE_CODE"
        )
    if unmatched:
        render.warn(
            ctx.console,
            f"{len(unmatched)} test(s) have no QA Touch case code: "
            + ", ".join(case.name for case in unmatched[:5])
            + ("..." if len(unmatched) > 5 else ""),
        )
        if not args.skip_unmatched:
            raise QATouchValidationError(
                "refusing to push a partial run; add --map for the tests above or --skip-unmatched"
            )

    described = [Record({"case": case, "status": status}) for case, status in results]
    if args.dry_run:
        render.emit_records(
            described,
            [("case", ("case",)), ("status", ("status",))],
            ctx.console,
            json_mode=ctx.json_mode,
            title="Dry run: nothing sent",
        )
        return 0

    client = ctx.client()
    responses = client.results.push_results(
        project_key,
        args.run,
        results,
        identifier=args.identifier,
        comments=args.comments,
        chunk_size=args.chunk_size,
    )
    if ctx.json_mode:
        render.emit_json({"pushed": len(results), "responses": responses}, ctx.console)
    else:
        render.emit_records(
            described,
            [("case", ("case",)), ("status", ("status",))],
            ctx.console,
            json_mode=False,
            title=f"Pushed to {args.run}",
        )
        render.success(ctx.console, f"{len(results)} result(s) sent in {len(responses)} call(s)")
    return 0


# ---------------------------------------------------------- attachments
def cmd_attachments_upload(ctx: Context, args: argparse.Namespace) -> int:
    project_key = ctx.resolve_project(args.project)
    client = ctx.client()
    files = client.attachments.check_files(args.file)

    if args.target == "case":
        client.attachments.upload_to_case(project_key, args.case or "", files)
        return 2  # pragma: no cover - upload_to_case always raises

    if args.target == "result":
        missing = [
            flag
            for flag, value in (
                ("--run", args.run),
                ("--result", args.result),
                ("--status", args.status),
            )
            if not value
        ]
        if missing:
            raise QATouchValidationError("--target result needs " + ", ".join(missing))
        if args.dry_run:
            render.warn(
                ctx.console,
                f"would upload {len(files)} file(s) to {len(args.result)} result(s) "
                f"in run {args.run} with status {args.status}",
            )
            return 0
        record = client.attachments.upload_to_result(
            project_key,
            args.run,
            args.result,
            args.status,
            files,
            comments=args.comments,
            time_spent=args.time_spent,
        )
        render.emit_record(record, ctx.console, json_mode=ctx.json_mode, title="Result updated")
        return 0

    missing = [
        flag
        for flag, value in (("--priority", args.priority), ("--summary", args.summary))
        if not value
    ]
    if missing:
        raise QATouchValidationError("--target defect needs " + ", ".join(missing))
    if args.dry_run:
        render.warn(
            ctx.console,
            f"would file defect {args.summary!r} ({args.priority}) with {len(files)} file(s)",
        )
        return 0
    defect = client.attachments.upload_to_defect(project_key, args.priority, args.summary, files)
    render.emit_record(defect, ctx.console, json_mode=ctx.json_mode, title="Filed defect")
    return 0


WRITE_HANDLERS: dict[str, typing.Callable[[Context, argparse.Namespace], int]] = {
    "config init": cmd_config_init,
    "projects create": cmd_projects_create,
    "modules create": cmd_modules_create,
    "releases create": cmd_releases_create,
    "cases create": cmd_cases_create,
    "cases import": cmd_cases_import,
    "runs create": cmd_runs_create,
    "results update": cmd_results_update,
    "results update-many": cmd_results_update_many,
    "results add": cmd_results_add,
    "results bulk": cmd_results_bulk,
    "results steps": cmd_results_steps,
    "results history": cmd_results_history,
    "defects create": cmd_defects_create,
    "requirements create-doc": cmd_requirements_create_doc,
    "requirements create": cmd_requirements_create,
    "junit push": cmd_junit_push,
    "attachments upload": cmd_attachments_upload,
}

__all__ = ["RESULT_COLUMNS", "WRITE_HANDLERS"]
