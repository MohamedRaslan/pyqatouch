# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Creating a run now sends the assignee and the milestone as required, because
  a live instance answers `The parameter assignTo is missing` and then
  `The parameter milestoneKey is missing` with HTTP 400. `assign_to` and
  `milestone_key` raise `QATouchValidationError` before the call instead of
  failing after it.
- Run creation returns the created row. The instance wraps it in
  `{"success": true, "data": [...]}`, which the client did not unwrap, so the
  run key was lost even when the run had been created.
- `pyqatouch.fake` now returns that same envelope and refuses a run with no
  assignee or milestone, so the local fake catches what the live instance
  caught.

### Added

- `pyqatouch.fake`: a local, stateful fake QA Touch API with demo data
  (`FakeServer`, `python -m pyqatouch.fake`), so the client, the CLI and a CI
  job can run with no account and nothing leaving the machine.
- `pyqatouch demo`: a guided tour against the fake (doctor, projects, a case
  filter, a run, a red and a green CI gate, a JUnit export and the async
  client), plus `pyqatouch demo --serve` to keep the fake up afterwards.
- `docs/configuration.md`, listing every environment variable, flag and config
  file with its default and what happens when it is missing, alongside
  `docs/local-fake.md` and `docs/pytest-plugin.md`, a full `.env.example`, and
  `examples/pytest-plugin`.
- A `Dockerfile`, `.dockerignore` and `docker-compose.yml` that bring up the
  fake and a CLI pointed at it, published on loopback only.
- `pyqatouch.export`: write a run back out as JUnit XML (`build_report`,
  `to_xml`, `write_report`, `ExportSummary`) and `flows.export_junit`, so a QA
  Touch run can feed a CI dashboard. One `<testsuite>` per module, a
  `<failure>` for every failed case, and the case code on every test, so the
  report round-trips through `junit push`.
- `qatouch.attachments`: the uploads the API actually supports
  (`upload_to_result`, `upload_to_defect`), a clear error from
  `upload_to_case` because there is no such endpoint, plus `list_for_run`,
  `find`, `download` and `download_all` for the attachment references results
  return. The domain headers go only to your own host or `qatouch.com`.
- `AsyncQATouch`: every section awaitable, including flows and iteration
  (`await` for a list, `async for` to stream pages), running the sync client on
  a bounded worker-thread pool so retries, rate limiting and pagination stay
  one implementation.
- CLI: `export`, `attachments upload`, `attachments list` and
  `attachments download`.

- `qatouch.flows`: `CaseFilter` (a filter language for cases, sent to the API
  where it can be and applied client side where it cannot),
  `filter_cases`, `case_keys`, `create_run_from_filter` (picks
  `/testRun/specific` or `/testRun/specific/module/mode`, with a `dry_run`
  plan), `push_junit` (create the run, push the report, in one call) and
  `report_run` (counts, pass rate and the failed cases).
- `pyqatouch.ratelimit`: a thread-safe token bucket that honours `Retry-After`,
  pauses every caller after a `429`, halves the sustained rate and climbs back
  after a calm minute. `rate_limit=0` disables client-side limiting, and
  `qatouch.stats()` reports what happened.
- New CLI commands: `cases filter`, `cases runs`, `runs results-for-release`,
  and the `flows` group (`create-run`, `push-junit`, `report`). `flows report`
  exits `1` on a red run, so a pipeline can gate on it.
- A documentation site (MkDocs Material) with pages for the quickstart, the
  Python API, flows, the CLI, CI, rate limits, API coverage, demos and
  publishing, plus `docs.yml` (build and deploy to GitHub Pages) and
  `publish.yml` (PyPI trusted publishing, TestPyPI on demand).
- `SECURITY.md`, and a demo catalogue with English narration scripts and slots
  for the recorded GIFs and videos.
- A `QATouch` client covering every documented endpoint: projects, test cases,
  modules, releases, test plans, test runs, run results, defects, requirements,
  workspaces and reports.
- Section objects (`projects`, `testcases`, `modules`, `testruns`, `testplans`,
  `releases`, `results`, `defects`, `requirements`, `workspaces`, `reports`).
- Automatic pagination (`paginate`, `iter_items`, `collect`) that follows the
  `meta.last_page` block QA Touch returns.
- Status resolution by name or numeric id, using the domain's own status list
  with the QA Touch defaults as a fallback.
- `results.push_results` for chunked bulk updates, plus `add_results` for
  comments, time spent and file attachments.
- A JUnit XML bridge (`pyqatouch.junit`) so CI reports can be pushed straight
  into a test run.
- A `pyqatouch` CLI with 60+ commands, `--json`, `--dry-run`, project lookup by
  name, profiles and a `doctor` check.
- Retries with exponential backoff on 429/5xx, a client-side rate limiter and
  structured logging driven by `PYQATOUCH_*` environment variables.
- `docs/architecture.md` explaining the request path, the section helpers and
  how to add an endpoint.
- `scripts/demo_offline.py`, which runs the CLI against a local fake API so the
  output can be seen without credentials.

### Changed

- Python 3.11 is now the oldest supported version. `filelock` 4.2 and newer,
  which the dev tooling needs to clear its security advisories, dropped 3.10,
  and 3.10 no longer receives security fixes upstream.
- The rate limiter no longer depends on `pyrate-limiter`; the package now ships
  only `httpx` and `rich` at runtime.
- `--rate-limit 0` now really means "no client-side limit" instead of falling
  back to the default.
- The project now builds with [hatchling](https://hatch.pypa.io/) and manages
  its environment with [uv](https://docs.astral.sh/uv/); the pdm setup, its
  lock file and its scripts are gone.
- Section methods return parsed payloads (`Record` objects, lists and counts)
  instead of raw `httpx.Response` objects. `qatouch.http_client` still exposes
  the underlying session, and `qatouch.request()` returns the decoded payload
  for anything not wrapped yet.

### Fixed

- `PYQATOUCH_ENABLE_LOGGING` was documented in `.env.example` but read by
  nothing; a `QATouch` client now enables logging once when it is true.
- `QATOUCH_API_END_POINT` now ends with a slash, which is what httpx needs to
  join paths without dropping the `/api/v1` prefix.
- `QATouch.__exit__` no longer suppresses exceptions raised inside a `with`
  block.
