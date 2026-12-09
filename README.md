# pyqatouch

[![code-test](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml/badge.svg)](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml)
[![docs](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/docs.yml/badge.svg)](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/docs.yml)
[![PyPI](https://img.shields.io/pypi/v/pyqatouch?color=blue&label=pypi&logo=pypi&logoColor=white)](https://pypi.org/project/pyqatouch/)
[![Python versions](https://img.shields.io/pypi/pyversions/pyqatouch?logo=python&logoColor=white)](https://pypi.org/project/pyqatouch/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Typed](https://img.shields.io/badge/typing-py.typed-blue)](src/pyqatouch/py.typed)
[![Ruff](https://img.shields.io/badge/lint-ruff-261230)](https://github.com/astral-sh/ruff)
[![mypy](https://img.shields.io/badge/types-mypy-blueviolet)](https://mypy-lang.org/)

A Python wrapper for the [QA Touch](https://www.qatouch.com/) API, and a
`pyqatouch` CLI built on the same client.

All 48 endpoints in the public QA Touch API reference are covered: projects,
test cases, modules, releases, test plans, test runs, run results, defects,
requirements, workspaces. On top of the endpoints you get the things a test
suite actually needs: automatic pagination, retries with backoff, a rate
limiter that listens to `429`, a JUnit bridge that works in both directions,
filters that select the cases a run should contain, an awaitable client for
async programs, and a CLI with the same reach as the library.

## Why this one

- **Flows, not just endpoints.** "Create a run from the automation cases in
  these modules, push last night's JUnit report into it, tell me the pass rate"
  is three calls, or one with `flows`.
- **Safe writes.** Every write has a `dry_run`, and the CLI has `--dry-run` on
  every command that changes something, printing the exact endpoint and payload.
- **No surprises in a pipeline.** Pagination follows `meta.last_page`, statuses
  resolve against the ids your domain actually uses, a renamed test fails the
  push instead of silently dropping a result, and `flows report` exits `1` when
  the run is red.
- **Both directions of JUnit.** `flows push-junit` turns a CI report into QA
  Touch results; `export` writes a run back out as JUnit XML for a dashboard,
  with the case codes intact so the file round-trips.
- **Async where you need it.** `AsyncQATouch` makes every section awaitable,
  with the same retries, rate limiter and pagination, so a CI job can push
  results without blocking its event loop.
- **Tested without a network.** The suite runs against a local fake of the QA
  Touch API, so it is fast and hermetic.

## Install

```shell
uv add pyqatouch
# or
pip install pyqatouch
```

Python 3.10+. Runtime dependencies: `httpx`, `rich`.

> Not on PyPI yet. Until the first release, install from the repository:
> `uv add "pyqatouch @ git+https://github.com/MohamedRaslan/pyqatouch"`.

## Quickstart

```python
from pyqatouch import QATouch

with QATouch(domain="acme", api_token="...") as qatouch:
    for project in qatouch.projects.get_list():
        print(project.key, project.name)
```

Credentials come from `QATOUCH_DOMAIN` and `QATOUCH_API_TOKEN` when you do not
pass them, then from a `.env` file, then from a profile in
`~/.config/pyqatouch/config.json`.

```shell
pyqatouch config init        # prompts for the token, writes an owner-only file
pyqatouch doctor             # one round trip: domain, token, latency, rate limit
pyqatouch projects list
```

## Create a run from a filter

```python
from pyqatouch import CaseFilter, QATouch

with QATouch() as qatouch:
    plan = qatouch.flows.create_run_from_filter(
        "Payments",  # project key or name
        "Nightly 2026-12-10",
        CaseFilter(
            modules=["M1"],
            mode="automation",
            title_contains="checkout",
            tags=["smoke"],
            limit=50,
        ),
    )
    print(plan.run_key, len(plan.case_keys))
```

The filter sends what the API understands (`moduleKey`, `mode`,
`requirementKey`) as query parameters and applies the rest as the pages arrive.
One module with no other conditions becomes a module run, a single call; any
other filter is resolved to case keys and sent as a specific run. With
`dry_run=True` you get the endpoint, the payload and the exact case keys and
nothing is sent.

The same thing from a shell:

```shell
pyqatouch cases filter --project Payments --filter "mode=automation tag=smoke"
pyqatouch flows create-run --project Payments --name "Nightly" \
    --filter "mode=automation tag=smoke" --dry-run
```

## Push a CI report

```shell
pyqatouch flows push-junit reports/junit.xml \
    --project Payments --run-name "Nightly" --filter mode=automation
```

That creates the run from the filter and sets every result from the report. A
test is matched to a QA Touch case by an explicit `--map`, a
`<property name="qatouch" value="TR0028"/>`, or a `TR0028` token in the test
name. Tests that match nothing stop the push unless you pass
`--skip-unmatched`.

```yaml
- run: pytest --junitxml=reports/junit.xml
- run: pyqatouch flows push-junit reports/junit.xml --project "$QATOUCH_PROJECT" --run-name "CI $GITHUB_RUN_NUMBER" --filter mode=automation
  if: always()
  env:
    QATOUCH_DOMAIN: ${{ secrets.QATOUCH_DOMAIN }}
    QATOUCH_API_TOKEN: ${{ secrets.QATOUCH_API_TOKEN }}
```

## Push results without a report

```python
qatouch.results.push_results(
    project_key="DEMO",
    testrun_key="vw8Ml",
    results=[("TR0028", "passed"), ("TR0029", "failed"), ("TR0030", "blocked")],
    comments="pushed by the nightly build",
)
```

`push_results` picks the right one of QA Touch's four status endpoints, chunks
the batch, and resolves each status name to the numeric id your domain uses.

## CLI

```shell
pyqatouch --help
```

| group | commands |
| --- | --- |
| `config` | `show`, `path`, `init` |
| `doctor` | credential and connectivity check |
| `projects` | `list`, `get`, `count`, `analytics`, `create` |
| `cases` | `list`, `get`, `steps`, `count`, `search`, `filter`, `runs`, `create`, `import` |
| `modules` | `list`, `count`, `create` |
| `releases` | `list`, `count`, `create` |
| `plans` | `list`, `count` |
| `runs` | `list`, `get`, `count`, `results`, `results-for-release`, `summary`, `users`, `create` |
| `results` | `update`, `update-many`, `add`, `bulk`, `steps`, `history` |
| `defects` | `list`, `count`, `meta`, `create` |
| `requirements` | `list`, `count`, `documents`, `create-doc`, `create` |
| `workspaces` | `list` |
| `reports` | `analytics`, `modules`, `issues`, `requirements` |
| `flows` | `create-run`, `push-junit`, `report` |
| `junit` | `push` |
| `statuses` | `list` |

Every command takes `--json` for scripts, `--quiet` to drop decoration, and
`-v` for debug logging. `--project` accepts a project key or a project name.

## Rate limits and retries

The client keeps its own token bucket (default 50 requests per minute, `0`
disables it) and treats a `429` as the authority: the bucket drains, every
request waits for `Retry-After` when the API sends one, the sustained rate
halves, and it climbs back after a calm minute. `qatouch.stats()` shows what
happened.

```python
qatouch = QATouch(rate_limit=120, max_retries=3, timeout=30.0)
```

## Documentation

The full documentation lives in [`docs/`](docs/) and is built with MkDocs
Material:

| page | what is in it |
| --- | --- |
| [Quickstart](docs/quickstart.md) | install, credentials, first call |
| [Python API](docs/python-api.md) | the client, every section, pagination, errors |
| [Flows](docs/flows.md) | `CaseFilter`, filtered runs, JUnit sync, run reports |
| [CLI](docs/cli.md) | every command with its flags |
| [CI and JUnit](docs/ci.md) | GitHub Actions, GitLab CI, pytest |
| [Rate limits](docs/rate-limits.md) | the bucket, the cool-down, tuning |
| [API coverage](docs/api-coverage.md) | the endpoint-by-endpoint audit |
| [Demos](docs/demos.md) | the demo catalogue and the recording scripts |
| [Publishing](docs/publishing.md) | how a release is cut |

```shell
uv sync
uv run mkdocs serve
```

The `docs` workflow builds the site with `--strict` on every pull request and
deploys it to GitHub Pages from `main`.

## API coverage

All 48 documented endpoints are implemented, tested and exposed on the CLI;
[docs/api-coverage.md](docs/api-coverage.md) has the row-by-row table, plus the
handful of endpoints QA Touch answers but does not document.

## Development

```shell
uv sync
uv run pytest                 # 300+ tests against a fake QA Touch API
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

The suite never touches the network: `tests/fake_server.py` runs a local stand-in
for the QA Touch API. Tests marked `live` only run when `QATOUCH_DOMAIN` and
`QATOUCH_API_TOKEN` are set.

Want to see it without credentials?

```shell
uv run python scripts/demo_offline.py
```

## Status and roadmap

Shipped in this branch: full endpoint coverage, `flows`, the adaptive rate
limiter, the filter language, the CLI to parity, the async client, attachments,
JUnit export, this documentation, and the Pages and PyPI workflows.

Next, in the order that makes sense:

1. **Release 0.2.0**: tag it, publish to TestPyPI, then PyPI.
2. **`pytest-qatouch` 1.0**: the plugin now creates the run itself and ships a
   reusable GitHub Action, so a pipeline is one `uses:` line.
3. **Recorded demos**: the slots and the English scripts are ready in
   [docs/demos.md](docs/demos.md).
4. **Attachments beyond results and defects**: the API takes files on those two
   endpoints only, so anything more has to start on the QA Touch side.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The changelog is generated from the
commit messages, so keep them in the Conventional Commits shape.

## License

MIT, see [LICENSE](LICENSE).
