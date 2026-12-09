# pyqatouch

[![PyPI](https://img.shields.io/pypi/v/pyqatouch?color=blue&label=version&logo=python&logoColor=blue)](https://pypi.org/project/pyqatouch/)
[![Python versions](https://img.shields.io/pypi/pyversions/pyqatouch?logo=python&logoColor=blue)](https://pypi.org/project/pyqatouch/)
[![code-test](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml/badge.svg)](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A Python wrapper for the [QA Touch](https://www.qatouch.com/) API, plus a `pyqatouch` CLI built on it.

Every documented QA Touch endpoint is covered: projects, test cases, modules, releases, test plans, test runs, run results, defects, requirements, workspaces and the report endpoints. On top of that you get automatic pagination, retries with backoff, a client-side rate limiter, a JUnit report bridge for CI, and a CLI that prints tables for humans and JSON for scripts.

## Install

```shell
uv add pyqatouch
# or
pip install pyqatouch
```

## Quickstart

```python
from pyqatouch import QATouch

with QATouch(domain="acme", api_token="...") as qatouch:
    for project in qatouch.projects.get_list():
        print(project.key, project.name)

    project_key = qatouch.projects.find("Payments").key
    print(qatouch.testcases.count(project_key))

    run = qatouch.testruns.get_list(project_key)[0]
    print(qatouch.testruns.summary(project_key, run.key))
```

Credentials are picked up from `QATOUCH_DOMAIN` and `QATOUCH_API_TOKEN` when you do not pass them:

```python
from pyqatouch import QATouch

qatouch = QATouch()  # reads the environment, or ~/.config/pyqatouch/config.json
```

## Push test results

The reason most people reach for this package: take the results of a run and put them in QA Touch.

```python
from pyqatouch import QATouch

with QATouch() as qatouch:
    qatouch.results.push_results(
        project_key="DEMO",
        testrun_key="vw8Ml",
        results=[
            ("TR0028", "passed"),
            ("TR0029", "failed"),
            ("TR0030", "blocked"),
        ],
        comments="pushed by the nightly build",
    )
```

`push_results` chunks the batch, resolves each status to the numeric id your domain uses, and picks the right endpoint for you. Four ways to address a case are available:

| method | endpoint | case identifier |
| --- | --- | --- |
| `update_status` | `PATCH /testRunResults/status` | run result key |
| `update_by_case_code` | `PATCH /testRunResults/status/multiple` | case code, no `TR` prefix |
| `update_by_tr_code` | `POST /testRunResults/testrun/code` | case code with `TR` |
| `update_by_case_key` | `POST /runresult/updatestatus/multiple` | internal case key |

Attach evidence with `add_results`, which accepts comments, time spent and files:

```python
qatouch.results.add_results(
    project_key="DEMO",
    testrun_key="vw8Ml",
    run_results=["qzM143"],
    status="failed",
    comments="see the screenshot",
    time_spent="00:00:30",
    files_paths=["screenshots/failure.png"],
)
```

## JUnit to QA Touch

CI already writes a JUnit report. Point the CLI at it:

```shell
pyqatouch junit push reports/junit.xml --project DEMO --run vw8Ml
```

A test is matched to a QA Touch case by, in order:

1. `--map "test_checkout[TR0028]"=TR0028`;
2. a `<property name="qatouch" value="TR0028"/>` on the test case;
3. a `TR0028` token in the test name or class name.

Tests that match nothing stop the push unless you pass `--skip-unmatched`, so a renamed test fails loudly instead of quietly dropping a result.

```yaml
# .github/workflows/tests.yml
- run: pytest --junitxml=reports/junit.xml
- run: pyqatouch junit push reports/junit.xml --project DEMO --run vw8Ml
  env:
    QATOUCH_DOMAIN: ${{ secrets.QATOUCH_DOMAIN }}
    QATOUCH_API_TOKEN: ${{ secrets.QATOUCH_API_TOKEN }}
```

## CLI

```shell
pyqatouch config init          # save a profile, prompts for the token
pyqatouch doctor               # check the credentials and the round trip
pyqatouch projects list
pyqatouch cases list --project DEMO --all
pyqatouch runs summary --project DEMO --run vw8Ml
pyqatouch results update-many --project DEMO --run vw8Ml \
    --result TR0028=passed --result TR0029=failed --dry-run
```

Every command takes `--json` for machine-readable output, `--quiet` to drop the decoration, and `-v` for debug logging. Write commands take `--dry-run` and print exactly what they would send.

Commands are grouped by area:

| group | actions |
| --- | --- |
| `config` | `show`, `path`, `init` |
| `projects` | `list`, `get`, `count`, `analytics`, `create` |
| `cases` | `list`, `get`, `steps`, `count`, `search`, `create`, `import` |
| `modules` | `list`, `count`, `create` |
| `releases` | `list`, `count`, `create` |
| `plans` | `list`, `count` |
| `runs` | `list`, `get`, `count`, `results`, `summary`, `users`, `create` |
| `results` | `update`, `update-many`, `add`, `bulk`, `steps`, `history` |
| `defects` | `list`, `count`, `meta`, `create` |
| `requirements` | `list`, `count`, `documents`, `create-doc`, `create` |
| `workspaces` | `list` |
| `reports` | `analytics`, `modules`, `issues`, `requirements` |
| `junit` | `push` |

`--project` accepts a project key or a project name; the CLI resolves the name for you.

## Configuration

Resolution order, highest first:

1. flags: `--domain`, `--api-token`, `--base-url`, `--rate-limit`;
2. environment: `QATOUCH_DOMAIN`, `QATOUCH_API_TOKEN`, `QATOUCH_BASE_URL`, `QATOUCH_RATE_LIMIT`, `QATOUCH_PROFILE`;
3. a `.env` file in the current directory, or `--env-file`;
4. the selected profile in `~/.config/pyqatouch/config.json` (override with `--config` or `PYQATOUCH_CONFIG`).

```shell
pyqatouch config init --domain acme --profile work
pyqatouch config show --profile work
```

The config file is written with owner-only permissions.

## Statuses

QA Touch names statuses twice: as a string for the `PATCH` endpoints, and as a numeric id for the bulk ones.

| status | id |
| --- | --- |
| Passed | 1 |
| Untested | 2 |
| Blocked | 3 |
| Retest | 4 |
| Failed | 5 |
| Not Applicable | 6 |
| In Progress | 7 |

Those are the QA Touch defaults. The client asks `GET /testRuns/getAvailableStatuses` for the mapping your domain actually uses and only falls back to the table above when that call is not available, so renamed statuses keep working. `pyqatouch statuses list` shows the live mapping.

## Logging

```python
from pyqatouch import configure_logging

configure_logging(level="DEBUG")
```

Or set `PYQATOUCH_ENABLE_LOGGING=true`, `PYQATOUCH_LOG_LEVEL=DEBUG`, `PYQATOUCH_LOG_FORMAT=...` and `PYQATOUCH_INCLUDE_EXTERNAL_LOGS=true` (see `.env.example`). `-v` on the CLI does the same thing.

## Errors

```python
from pyqatouch import QATouchAuthError, QATouchNotFoundError, QATouchRateLimitError

try:
    qatouch.projects.get("NOPE")
except QATouchNotFoundError as exc:
    print(exc.status_code, exc.message)
```

Every exception derives from `QATouchError`. API failures carry `status_code`, `payload`, `method` and `url`; a 429 carries `retry_after`.

## Development

This project uses [uv](https://docs.astral.sh/uv/).

```shell
uv sync                       # create .venv and install everything
uv run pytest                 # the test suite, against a fake QA Touch API
uv run pytest --cov=pyqatouch --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

The suite never touches the network: `tests/fake_server.py` runs a local stand-in for the QA Touch API, and the client is pointed at it. Tests marked `live` are the exception and only run when `QATOUCH_DOMAIN` and `QATOUCH_API_TOKEN` are set:

```shell
uv run pytest -m live integration
```

### Git hooks

```shell
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

That installs ruff, codespell and mypy, plus [git-changelog](https://pawamoy.github.io/git-changelog/usage/) on the commit message, which keeps `CHANGELOG.md` in step with the commits.

### See it run without credentials

`scripts/demo_offline.py` starts a local fake of the QA Touch API and runs the real CLI against it, so you can see the tables, the dry runs and the exact requests the client makes before you point it at a live domain:

```shell
uv run python scripts/demo_offline.py
```

### How the code is laid out

[docs/architecture.md](docs/architecture.md) walks through the request path, the section helpers, status resolution, the JUnit bridge and how to add an endpoint.

## Issues

If you hit a problem, please [file an issue](https://github.com/MohamedRaslan/pyqatouch/issues) with the request, the response and the version.

## Contributing

Contributions are very welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT, see [LICENSE](LICENSE).
