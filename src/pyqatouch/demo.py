"""``pyqatouch demo``: a guided tour against the local fake QA Touch.

No account, no network, no credentials. It starts :class:`pyqatouch.fake.FakeServer`
on a free port, points this process's environment at it, and runs real CLI
commands and a few client calls, printing each one before its output. Nothing
leaves the machine.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import shlex
import tempfile
import textwrap
import typing
from pathlib import Path

from rich.console import Console

from pyqatouch.fake import FakeServer
from pyqatouch.fake.server import DEFAULT_DOMAIN, DEFAULT_TOKEN
from pyqatouch.utils import ENV_API_TOKEN, ENV_BASE_URL, ENV_DOMAIN

console = Console()


def _banner(title: str) -> None:
    console.print(f"\n[bold cyan]# {title}[/bold cyan]")


def _run(argv: list[str], *, expect: int = 0, note: str | None = None) -> int:
    from pyqatouch.cli.main import main

    console.print(f"[bold]$ pyqatouch {shlex.join(argv)}[/bold]")
    code = main(argv)
    if code != expect:
        raise SystemExit(f"demo step failed: exit {code}, expected {expect}: {shlex.join(argv)}")
    if note:
        console.print(f"[dim]exit {code}: {note}[/dim]")
    return code


def _find_run(client: typing.Any, project: str, title: str) -> str:
    for run in client.testruns.get_list(project):
        if run.get("testrun") == title:
            return str(run["testrun_key"])
    raise SystemExit(f"demo data changed: no run called {title!r}")


def tour(server: FakeServer) -> int:
    """Run the walkthrough against ``server``."""
    from pyqatouch import AsyncQATouch, QATouch

    saved = {k: os.environ.get(k) for k in (ENV_DOMAIN, ENV_API_TOKEN, ENV_BASE_URL)}
    os.environ.update(
        {
            ENV_DOMAIN: server.domain or DEFAULT_DOMAIN,
            ENV_API_TOKEN: server.token or DEFAULT_TOKEN,
            ENV_BASE_URL: server.url,
        }
    )
    try:
        with QATouch() as client, tempfile.TemporaryDirectory() as tmp:
            red = _find_run(client, "PAY", "Nightly 2026-12-09")
            green = _find_run(client, "PAY", "Nightly 2026-12-08")

            console.print(
                f"[bold]pyqatouch demo[/bold]: a fake QA Touch at {server.url} "
                "with invented data. Nothing leaves this machine."
            )

            _banner("1. Is the connection good?")
            _run(["doctor"])

            _banner("2. What is in the account?")
            _run(["projects", "list"])
            _run(["modules", "list", "--project", "PAY"])

            _banner("3. Pick the cases a run should contain")
            _run(["cases", "filter", "--project", "PAY", "--filter", "mode=automation tag=smoke"])

            _banner("4. Runs, and how they went")
            _run(["runs", "list", "--project", "PAY"])
            _run(["runs", "summary", "--project", "PAY", "--run", red])

            _banner("5. A CI gate: a red run exits 1, a green run exits 0")
            _run(
                ["flows", "report", "--project", "PAY", "--run", red],
                expect=1,
                note="the run has failures, so a pipeline step stops here",
            )
            _run(["flows", "report", "--project", "PAY", "--run", green])

            _banner("6. Create a run from a filter, with a dry run first")
            name = "Demo smoke run"
            _run(
                [
                    "flows",
                    "create-run",
                    "--project",
                    "PAY",
                    "--name",
                    name,
                    "--filter",
                    "mode=automation tag=smoke",
                    "--dry-run",
                ]
            )
            # the instance wants a run to have an assignee and a milestone,
            # so the tour takes the project's first of each
            assignee = client.testruns.available_users("PAY")[0]["user_key"]
            milestone = client.releases.get_list("PAY")[0]["milestone_key"]
            _run(
                [
                    "flows",
                    "create-run",
                    "--project",
                    "PAY",
                    "--name",
                    name,
                    "--filter",
                    "mode=automation tag=smoke",
                    "--assign-to",
                    assignee,
                    "--release",
                    milestone,
                ]
            )
            run_key = _find_run(client, "PAY", name)

            _banner("7. Push a CI report (JUnit XML) into that run")
            results = client.testruns.get_results("PAY", run_key)
            report = Path(tmp) / "junit.xml"
            cases = "".join(
                f'<testcase classname="tests.payments" name="test_{r["case_code"].lower()}" time="0.{i + 2}">'
                f'<properties><property name="qatouch" value="{r["case_code"]}"/></properties>'
                + ('<failure message="assert 402 == 200"/>' if i == 1 else "")
                + "</testcase>"
                for i, r in enumerate(results)
            )
            report.write_text(
                f'<testsuite name="payments" tests="{len(results)}">{cases}</testsuite>',
                encoding="utf-8",
            )
            _run(["junit", "push", str(report), "--project", "PAY", "--run", run_key])
            _run(["runs", "results", "--project", "PAY", "--run", run_key])

            _banner("8. Write the run back out as JUnit for a dashboard")
            exported = Path(tmp) / "run.xml"
            _run(["export", "--project", "PAY", "--run", run_key, "--out", str(exported)])
            head = exported.read_text(encoding="utf-8").splitlines()[:4]
            console.print(
                textwrap.indent("\n".join(head), "  "), style="dim", highlight=False, soft_wrap=True
            )

            _banner("9. The same client, awaitable")

            async def concurrent() -> None:
                aclient: typing.Any
                async with AsyncQATouch() as aclient:
                    projects, pay_cases, summary = await asyncio.gather(
                        aclient.projects.count(),
                        aclient.testcases.count("PAY"),
                        aclient.testruns.summary("PAY", run_key),
                    )
                console.print(
                    f"  3 calls at once: {projects} projects, {pay_cases} Payments cases, "
                    f"run {run_key} at {summary['pass_rate']}% ({summary['counts']})"
                )

            asyncio.run(concurrent())

        console.print(
            f"\n[bold green]Done.[/bold green] The fake answered {len(server.requests)} requests. "
            "To keep it running and poke around: [bold]pyqatouch demo --serve[/bold]"
        )
        return 0
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def serve(server: FakeServer) -> int:
    """Keep the fake running and print how to point the CLI at it."""
    console.print(
        f"[bold]Fake QA Touch is running.[/bold] Seeded with demo data. Ctrl+C to stop.\n\n"
        f"  export QATOUCH_DOMAIN={server.domain or DEFAULT_DOMAIN}\n"
        f"  export QATOUCH_API_TOKEN={server.token or DEFAULT_TOKEN}\n"
        f"  export QATOUCH_BASE_URL={server.url}\n\n"
        "then, in another terminal:  pyqatouch projects list",
        highlight=False,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        console.print("stopped")
    return 0


def cmd_demo(_ctx: typing.Any, args: argparse.Namespace) -> int:
    """Handler for ``pyqatouch demo``."""
    server = FakeServer(
        host=args.host,
        port=args.port,
        token=DEFAULT_TOKEN,
        domain=DEFAULT_DOMAIN,
        seed=True,
    )
    try:
        return serve(server) if args.serve else tour(server.start())
    finally:
        server.stop()
