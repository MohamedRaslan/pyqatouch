# pyqatouch

A Python wrapper for the [QA Touch](https://www.qatouch.com/) API, plus a
`pyqatouch` CLI built on the same client.

[![Using pytest? Push results from your test run with pytest-qatouch](assets/uses-pytest-qatouch.png)](https://mohamedraslan.github.io/pytest-qatouch/)

Running pytest? [pytest-qatouch](https://mohamedraslan.github.io/pytest-qatouch/)
sends a pytest session's results into these test runs, and creates the run itself.

<div class="grid cards" markdown>

- **Every documented endpoint.** Projects, test cases, modules, releases, test
  plans, test runs, run results, defects, requirements, workspaces and reports.
- **Flows, not just endpoints.** Create a run out of the cases a filter
  selects, push a JUnit report into it, read the pass rate back.
- **Safe by default.** Pagination that follows the API, retries with backoff, a
  client-side rate limiter that listens to `429`, and a `--dry-run` on every
  write.
- **Typed and tested.** `py.typed`, mypy clean, and a suite that runs against a
  local stand-in instead of the network, so it is fast and hermetic.
- **Honest about the edges.** [Limits](limits.md) lists what the QA Touch API
  will not do, found by running this client against a live instance.

</div>

## Install

```shell
uv add pyqatouch
# or
pip install pyqatouch
```

## Thirty seconds

```python
from pyqatouch import QATouch

with QATouch(domain="acme", api_token="...") as qatouch:
    for project in qatouch.projects.get_list():
        print(project.key, project.name)
```

```shell
export QATOUCH_DOMAIN=acme
export QATOUCH_API_TOKEN=...
pyqatouch doctor
```

## The flow people actually want

```python
from pyqatouch import CaseFilter, QATouch

with QATouch() as qatouch:
    plan = qatouch.flows.create_run_from_filter(
        "Payments",
        "Nightly 2026-12-10",
        CaseFilter(modules=["M1"], mode="automation", title_contains="checkout"),
    )
    print(plan.run_key, len(plan.case_keys))
```

The same thing from a shell, with the CI report pushed in one step:

```shell
pyqatouch flows push-junit reports/junit.xml \
    --project Payments --run-name "Nightly" --filter "mode=automation"
```

[Flows](flows.md) explains the filter language, the two run-creation
endpoints, and what a dry run shows you.

## Where to go next

| page | what is in it |
| --- | --- |
| [Quickstart](quickstart.md) | install, credentials, the first call, the first CLI run |
| [Python API](python-api.md) | the client, every section, the helpers |
| [Flows](flows.md) | filters, filtered runs, JUnit sync, run reports |
| [CLI](cli.md) | every command, with examples |
| [CI and JUnit](ci.md) | GitHub Actions, GitLab CI, pytest |
| [Rate limits and retries](rate-limits.md) | how the client stays inside the budget |
| [API coverage](api-coverage.md) | the endpoint-by-endpoint table |
