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

A few things the QA Touch API does not expose cannot be done from here either.
[Limits](docs/limits.md) lists every one of them, found by running this client
against a live instance.

## Install

```shell
pip install pyqatouch
```

Python 3.11+. Two dependencies, `httpx` and `rich`.

## Configure

Two environment variables, both from QA Touch: the subdomain of your instance
and an API key from your own profile.

```shell
export QATOUCH_DOMAIN=acme          # acme.qatouch.com -> acme
export QATOUCH_API_TOKEN=...        # User menu -> Edit profile -> Generate API Key
```

Check it before writing anything:

```shell
pyqatouch doctor
```

## Push a pytest run

```shell
pip install pytest-qatouch
```

```ini
# pytest.ini
[pytest]
qatouch = true
qatouch-project-key = ACME
qatouch-testrun-key = vw8Ml
```

```python
import pytest

@pytest.mark.qatouch(TR=12)      # TR= and the case number. Not code=.
def test_checkout():
    assert True
```

`pytest` now pushes one result per marked test into run `vw8Ml` and prints the
run's pass rate. Add `--qatouch-fail-on-red` to fail the build when the run is
not green. To let the plugin create the run instead, drop `qatouch-testrun-key`
and add `qatouch-assign-to` and `qatouch-milestone`: QA Touch refuses a run with
neither.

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

## Try it in two commands

No QA Touch account needed. This starts a local fake QA Touch with demo data and
walks through the CLI, the filters, a red and a green run, a JUnit push and
export, and the async client. Both commands need [uv](https://docs.astral.sh/uv/);
without it, install pyqatouch from the repository instead (see [Install](#install)).

```shell
uv sync
uv run pyqatouch demo
```

Nothing leaves your machine. An 80-second recording of this run is
[in the repository](https://github.com/MohamedRaslan/pyqatouch/blob/main/docs/assets/demos/pyqatouch-demo.mp4).
Want the fake to stay up so you can poke at it? `uv run pyqatouch demo --serve`
prints the three variables to export. Prefer Docker? See
[Local fake and Docker Compose](#local-fake-and-docker-compose).

## Install

```shell
uv add pyqatouch
# or
pip install pyqatouch
```

Python 3.11+. Runtime dependencies: `httpx`, `rich`.

> With `uv`: `uv add pyqatouch`.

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
    --filter "mode=automation tag=smoke" \
    --assign-to b92R --release kXKe --dry-run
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
[docs/configuration.md](docs/configuration.md). `.env.example` is a template.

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

See [docs/local-fake.md](docs/local-fake.md) for the demo data, the
`PYQATOUCH_FAKE_*` settings, resetting, and using `FakeServer` in tests. Nothing
is deployed or published by any of this.

## The pytest plugin

[pytest-qatouch](https://github.com/MohamedRaslan/pytest-qatouch) marks each
test with the QA Touch case it covers, creates the run for you, pushes the
results and can fail the session when the run is not green. It speaks to QA
Touch through this library, so it inherits the pagination, the retries and the
rate limiter instead of keeping its own copy of the API.

A 41-second recording of the whole loop, with the fake standing in for QA Touch:
[pytest-plugin-demo.mp4](docs/assets/demos/pytest-plugin-demo.mp4), poster
[pytest-plugin-demo-poster.png](docs/assets/demos/pytest-plugin-demo-poster.png).
Nothing real is on screen: every request in it goes to `127.0.0.1`.

Run the example in this repository, with no account:

```shell
uv sync
uv pip install pytest-qatouch
python -m pyqatouch.fake --port 8931 &
export QATOUCH_BASE_URL=http://127.0.0.1:8931/api/v1/
pytest examples/pytest-plugin
```

The four tests in `examples/pytest-plugin` are marked `@TR(1)`, `@TR(2)`,
`@TR(11)` and `@TR(18)`, which are cases in the fake's Payments project, and one
of them fails on purpose. The plugin reads `examples/pytest-plugin/pytest.ini`,
creates a run from `qatouch-filter`, pushes four results and prints `75.0%` with
the failing case named. Fix the assertion and run it again for a green run; add
`--qatouch-fail-on-red` to make the session fail whenever the run is not green.
[docs/pytest-plugin.md](docs/pytest-plugin.md) has every option and its default.

## Documentation

The full documentation lives in [`docs/`](docs/) and is built with MkDocs
Material:

| page | what is in it |
| --- | --- |
| [Quickstart](docs/quickstart.md) | install, credentials, first call |
| [Configuration](docs/configuration.md) | every variable, flag and file, with defaults |
| [Local fake and Docker](docs/local-fake.md) | the fake QA Touch, the demo data, Compose |
| [pytest plugin](docs/pytest-plugin.md) | the plugin options, and a run against the fake |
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

## Limits

Everything below was found by running this client against a live QA Touch
instance, not by reading the docs. They are gaps in the API or in this client,
listed so nobody discovers them by surprise. The same list, with what each one
means in practice, is on the docs site at [Limits](docs/limits.md).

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

Want to see it without credentials? `uv run pyqatouch demo`. The older
`scripts/demo_offline.py` does the same against the recording fake the tests use.

## Status and roadmap

Shipped: full endpoint coverage, `flows`, the adaptive rate limiter, the filter
language, the CLI to parity, the async client, attachments, JUnit export, this
documentation, and the Pages and PyPI workflows.

Next, in the order that makes sense:

1. **Release 0.2.0**: tag it and publish it.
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
