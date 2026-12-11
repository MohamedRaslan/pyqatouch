# pyqatouch

A Python client and CLI for the [QA Touch](https://www.qatouch.com/) API.

<img src="https://raw.githubusercontent.com/MohamedRaslan/pyqatouch/main/docs/assets/filtered-run.gif" width="760" alt="pyqatouch in the terminal: cases filter, a run created from that filter, then the run read back">

[![PyPI version](https://img.shields.io/pypi/v/pyqatouch)](https://pypi.org/project/pyqatouch/)
[![Tests and lint](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml/badge.svg)](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml)
[![Docs site](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/docs.yml/badge.svg)](https://mohamedraslan.github.io/pyqatouch/)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](https://github.com/MohamedRaslan/pyqatouch/blob/main/pyproject.toml)
[![License](https://img.shields.io/badge/license-MIT-green)](https://github.com/MohamedRaslan/pyqatouch/blob/main/LICENSE)

[![Using pytest? Push results from your test run with pytest-qatouch](https://raw.githubusercontent.com/MohamedRaslan/pyqatouch/main/docs/assets/uses-pytest-qatouch.png)](https://github.com/MohamedRaslan/pytest-qatouch) · [the plugin's docs](https://mohamedraslan.github.io/pytest-qatouch/)

## Install

```shell
pip install pyqatouch
```

Python 3.11 or newer. Two dependencies, `httpx` and `rich`.

## Quick start

Two variables, both from your QA Touch profile:

```shell
export QATOUCH_DOMAIN=acme          # acme.qatouch.com -> acme
export QATOUCH_API_TOKEN=...        # User menu -> Edit profile -> Generate API Key
```

Then one command, to prove the credentials work and print something real:

```shell
pyqatouch doctor
pyqatouch projects list
```

That is the whole setup. Every command in the CLI takes the same two variables,
and `pyqatouch config init` writes them to a file instead if you would rather not
export them. If `doctor` fails, it says which half is wrong: the domain, the
token, or the network.

## What you get

All 48 endpoints in the public QA Touch API reference are covered: projects,
test cases, modules, releases, test plans, test runs, run results, defects,
requirements, workspaces.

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

A few things the QA Touch API does not expose cannot be done from here either.
[Limits](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/limits.md) lists every one of them, found by running this client
against a live instance.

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
    --filter "mode=automation tag=smoke" \
    --assign-to U1 --release R1 --dry-run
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

## Configuration

Credentials resolve in this order: arguments, then the environment, then a
`.env` file, then a profile in `~/.config/pyqatouch/config.json`.

| variable | default | what it does | if missing |
| --- | --- | --- | --- |
| `QATOUCH_DOMAIN` | none | your subdomain (`acme` or `acme.qatouch.com`) | error, CLI exit `2` |
| `QATOUCH_API_TOKEN` | none | the API key from *User, Edit profile, Generate API Key* | error, CLI exit `2` |
| `QATOUCH_BASE_URL` | `https://api.qatouch.com/api/v1/` | where requests go; use it for the local fake or a proxy | the public API |
| `QATOUCH_RATE_LIMIT` | `50` | client-side requests per minute, `0` disables | `50` |
| `QATOUCH_PROFILE` | the file's default profile | which profile to read from the config file | default profile |
| `PYQATOUCH_CONFIG` | `~/.config/pyqatouch/config.json` | path of the config file | the default path; a missing file is fine |
| `PYQATOUCH_ENABLE_LOGGING` | off | log to stderr from the first client on | silent |
| `PYQATOUCH_LOG_LEVEL` | `INFO` | log level | `INFO` |
| `PYQATOUCH_LOG_FORMAT` | timestamp, level, name, message | a `logging` format string | the default format |
| `PYQATOUCH_INCLUDE_EXTERNAL_LOGS` | off | also show `httpx` and `httpcore` | hidden |

The full reference (config file layout, CLI flags, the fake's variables) is in
[docs/configuration.md](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/configuration.md). `.env.example` is a template.

Exit codes are a contract you can script against: `0` success (and a green run
for `flows report`), `1` the API said no or the run is red, `2` bad input or
missing credentials, `130` interrupted.

## Rate limits and retries

The client keeps its own token bucket (default 50 requests per minute, `0`
disables it) and treats a `429` as the authority: the bucket drains, every
request waits for `Retry-After` when the API sends one, the sustained rate
halves, and it climbs back after a calm minute. `qatouch.stats()` shows what
happened.

```python
qatouch = QATouch(rate_limit=120, max_retries=3, timeout=30.0)
```

## Use it from Python

```python
from pyqatouch import QATouch

with QATouch(domain="acme", api_token="...") as qatouch:
    for project in qatouch.projects.get_list():
        print(project.key, project.name)
```

The same credentials the CLI uses, in the same order: the arguments, the
environment, a `.env` file, then a profile in `~/.config/pyqatouch/config.json`.

## Local fake and Docker Compose

`pyqatouch.fake` is a stateful stand-in for the QA Touch API: all documented
endpoints, writes kept in memory, `domain` and `api-token` checked, pages of 50,
and seeded with three projects, 89 cases and four runs (one green, one red, one
half done). It is for local work: demos, CI without secrets, bug reports. It never
contacts QA Touch.

```shell
uv run python -m pyqatouch.fake --port 8080
```

```shell
docker compose up -d fake                    # http://127.0.0.1:8080
docker compose run --rm cli projects list    # the CLI, pointed at it
docker compose run --rm cli runs list --project PAY
docker compose down
```

Then point anything at it:

```shell
export QATOUCH_DOMAIN=demo QATOUCH_API_TOKEN=demo-token
export QATOUCH_BASE_URL=http://127.0.0.1:8080/api/v1/
```

See [docs/local-fake.md](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/local-fake.md) for the demo data, the
`PYQATOUCH_FAKE_*` settings, resetting, and using `FakeServer` in tests. Nothing
is deployed or published by any of this.

### The guided tour

No QA Touch account and no Docker needed. This starts the fake in the same
process and walks through the CLI, the filters, a red and a green run, a JUnit
push and export, and the async client:

```shell
uv sync
uv run pyqatouch demo
uv run pyqatouch demo --serve       # keep the fake up afterwards, printing the variables to export
```

Nothing leaves your machine. The tour and the fake are for working from a
checkout: neither is in what `pip install pyqatouch` gives you.

## Documentation

The full documentation lives in [`docs/`](https://github.com/MohamedRaslan/pyqatouch/tree/main/docs) and is built with MkDocs
Material:

| page | what is in it |
| --- | --- |
| [Quickstart](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/quickstart.md) | install, credentials, first call |
| [Configuration](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/configuration.md) | every variable, flag and file, with defaults |
| [Local fake and Docker](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/local-fake.md) | the fake QA Touch, the demo data, Compose |
| [Python API](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/python-api.md) | the client, every section, pagination, errors |
| [Flows](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/flows.md) | `CaseFilter`, filtered runs, JUnit sync, run reports |
| [CLI](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/cli.md) | every command with its flags |
| [CI and JUnit](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/ci.md) | GitHub Actions, GitLab CI, pytest |
| [Rate limits](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/rate-limits.md) | the bucket, the cool-down, tuning |
| [API coverage](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/api-coverage.md) | the endpoint-by-endpoint audit |

```shell
uv sync
uv run mkdocs serve
```

The `docs` workflow builds the site with `--strict` on every pull request and
deploys it to GitHub Pages from `main`.

## API coverage

All 48 documented endpoints are implemented, tested and exposed on the CLI;
[docs/api-coverage.md](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/api-coverage.md) has the row-by-row table, plus the
handful of endpoints QA Touch answers but does not document.

## Limits

Everything below was found by running this client against a live QA Touch
instance, not by reading the docs. They are gaps in the API or in this client,
listed so nobody discovers them by surprise. The same list, with what each one
means in practice, is on the docs site at [Limits](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/limits.md).

- **Test plans are read only.** The client lists and counts them
  (`getAllTestPlan`, `countTestPlan`). There is no way to create one:
  `POST testPlan` answers 404, and so does `POST testPlan/fromRun`, so a plan
  cannot be created, linked to cases, linked to runs, or built from a run.
- **Test suites are unreachable.** A case carries a `TestSuites: []` field, so
  suites exist in the UI, but no API route was found that reads or writes them.
- **No case-to-release link.** Cases cannot be attached to a release through
  the API (`testCase/linkMilestone` answers 404). A run carries a milestone at
  creation, which is the only release link there is.
- **No case edit.** A case can be created and read, not changed:
  `testCase/edit` and `testCase/update` both answer 404.
- **No adding a case to an existing run.** A run's cases are fixed when it is
  created; `testRun/add/cases` answers 404.
- **Create responses are inconsistent.** Creates answer
  `{"success": true, "data": ...}` with camelCase keys (`moduleKey`,
  `milestone_id`, `defect_id`), while lists and reads answer snake_case.
  `testcases.create` returns no case key at all, so the case has to be found by
  title afterwards. Run creation unwraps the envelope; the others return it as
  the instance sends it.
- **A bad key is not always an error.** An unknown run answers HTTP 200 with
  `{"msg": "No Test Run found"}` and an unknown project answers HTTP 400
  `{"msg": "Project ID is required"}`. The client raises on both now, but the
  instance's own status codes say otherwise, so anything talking to QA Touch
  directly should not trust a 200.
- **`modules.count` fails** on the instance used here: the count route the
  client calls is not there.
- **`attachments.list_for_run` and `results_for_release` can answer empty**
  even when an upload or a release link exists.

## Development

```shell
uv sync
uv run pytest                 # 330+ tests against a fake QA Touch API
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

The suite never touches the network: `tests/fake_server.py` runs a local stand-in
for the QA Touch API. Tests marked `live` only run when `QATOUCH_DOMAIN` and
`QATOUCH_API_TOKEN` are set.

To try it without credentials, see [Local fake and Docker Compose](#local-fake-and-docker-compose).

## Status and roadmap

Shipped: full endpoint coverage, `flows`, the adaptive rate limiter, the filter
language, the CLI to parity, the async client, attachments, JUnit export, this
documentation, and the Pages and PyPI workflows.

Next, in the order that makes sense:

1. **Attachments beyond results and defects**: the API takes files on those two
   endpoints only, so anything more has to start on the QA Touch side.

## Contributing

See [CONTRIBUTING.md](https://github.com/MohamedRaslan/pyqatouch/blob/main/CONTRIBUTING.md). The commit message decides the next
version, so it is load-bearing: `feat:` is a
minor, `fix:` a patch, `feat!:` or a `BREAKING CHANGE:` footer a major.

## License

MIT, see [LICENSE](https://github.com/MohamedRaslan/pyqatouch/blob/main/LICENSE).
