"""Run the CLI against a local fake QA Touch, with no credentials.

    uv run python scripts/demo_offline.py

Every command below goes through the real client and the real CLI: only the
HTTP server is fake, so this is a safe way to see the output and the request
shapes before pointing it at a live domain.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.fake_server import FakeQATouch

from pyqatouch.cli.main import main

PROJECTS = [
    {"project_key": "SHOP", "name": "Shop app", "is_active": 1},
    {"project_key": "PAY", "name": "Payments", "is_active": 1},
]

CASES = [
    {
        "case_key": "TC1",
        "title": "Login with a valid password",
        "priority": "High",
        "module_key": "M1",
        "tags": "smoke,nightly",
        "status": "Untested",
    },
    {
        "case_key": "TC2",
        "title": "Login is blocked after 5 attempts",
        "priority": "Medium",
        "module_key": "M1",
        "tags": "smoke",
        "status": "Passed",
    },
]


def banner(text):
    print("\n$ pyqatouch " + text + "\n" + "-" * 60)


def main_demo():
    server = FakeQATouch().start()
    server.add("GET", "/getAllProjects", PROJECTS)
    server.add("GET", "/count/allProjects", {"count": len(PROJECTS)})
    server.add("GET", "/getAllTestCases/PAY", CASES)
    server.add("GET", "/count/allTestCases/PAY", {"count": len(CASES)})
    server.add(
        "GET",
        "/testRunResults/PAY/TR1",
        [
            {"result_key": "R1", "case_key": "TC1", "status": "Passed"},
            {"result_key": "R2", "case_key": "TC2", "status": "Failed"},
            {"result_key": "R3", "case_key": "TC3", "status": "Passed"},
        ],
    )
    server.add(
        "GET",
        "/testRuns/getAvailableStatuses",
        [{"id": 1, "status": "Passed"}, {"id": 5, "status": "Failed"}],
    )
    server.add("PATCH", "/testRunResults/status/multiple", {"success": True})
    server.add("POST", "/testRun/specific", {"testrun_key": "TR2"})

    os.environ["QATOUCH_DOMAIN"] = "acme"
    os.environ["QATOUCH_API_TOKEN"] = "demo-token"
    os.environ["QATOUCH_BASE_URL"] = server.url

    try:
        banner("doctor")
        main(["doctor"])

        banner("projects list")
        main(["projects", "list"])

        banner("projects count")
        main(["projects", "count"])

        banner("cases list --project Payments")
        main(["cases", "list", "--project", "Payments"])

        banner("cases search --project PAY --query login")
        main(["cases", "search", "--project", "PAY", "--query", "login"])

        banner("runs summary --project PAY --run TR1")
        main(["runs", "summary", "--project", "PAY", "--run", "TR1"])

        banner("results update-many --project PAY --run TR1 --result TR1=passed --dry-run")
        main(
            [
                "results",
                "update-many",
                "--project",
                "PAY",
                "--run",
                "TR1",
                "--result",
                "TR1=passed",
                "--result",
                "TR2=failed",
                "--dry-run",
            ]
        )

        banner("results update-many --project PAY --run TR1 --result TR1=passed")
        main(
            ["results", "update-many", "--project", "PAY", "--run", "TR1", "--result", "TR1=passed"]
        )

        banner('cases filter --project PAY --filter "tag=smoke title~login"')
        main(["cases", "filter", "--project", "PAY", "--filter", "tag=smoke title~login"])

        banner('flows create-run --project PAY --name "Nightly" --filter "tag=smoke" --dry-run')
        main(
            [
                "flows",
                "create-run",
                "--project",
                "PAY",
                "--name",
                "Nightly",
                "--filter",
                "tag=smoke",
                "--dry-run",
            ]
        )

        banner('flows create-run --project PAY --name "Nightly" --filter "tag=smoke"')
        main(
            [
                "flows",
                "create-run",
                "--project",
                "PAY",
                "--name",
                "Nightly",
                "--filter",
                "tag=smoke",
            ]
        )

        banner("flows report --project PAY --run TR1")
        main(["flows", "report", "--project", "PAY", "--run", "TR1"])
    finally:
        server.stop()

    print("\nRequests the CLI made:")
    for request in server.requests:
        print(f"  {request.method:<6} {request.route}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_demo())
