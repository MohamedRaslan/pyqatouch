# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0]

The first public release. 0.1.0 and 0.2.0 were rehearsal builds on TestPyPI and
were never published on PyPI, so nothing before this one is in the history.

### What is in it

- A `QATouch` client for the 48 endpoints in the public QA Touch API reference:
  projects, test cases, modules, releases, test plans, test runs, run results,
  defects, requirements, workspaces and reports, as section objects
  (`client.testcases`, `client.testruns`, `client.results`, and so on).
- Automatic pagination (`paginate`, `iter_items`, `collect`) that follows the
  `meta.last_page` block the API returns, and status resolution by name or by
  numeric id using the instance's own status list.
- Retries with exponential backoff on 429 and 5xx, and a thread-safe token
  bucket that honours `Retry-After`, pauses every caller after a 429, halves the
  sustained rate and climbs back after a calm minute. `rate_limit=0` turns
  client-side limiting off.
- `pyqatouch.flows`: `CaseFilter` (a filter language for cases, sent to the API
  where it can be and applied client side where it cannot), `filter_cases`,
  `case_keys`, `create_run_from_filter` with a `dry_run` plan, `push_junit`, and
  `report_run`.
- A JUnit bridge in both directions: `pyqatouch.junit` to push a report into a
  run, `pyqatouch.export` to write a run back out as JUnit XML.
- `pyqatouch.attachments`: upload to a result or to a defect, list, find,
  download. `upload_to_case` raises, because the API has no such endpoint.
- `AsyncQATouch`: every section awaitable, `async for` to stream pages, with the
  sync client underneath so retries, rate limiting and pagination stay one
  implementation.
- The `pyqatouch` CLI over the same client: `--json`, `--dry-run`, project
  lookup by name, profiles, a `doctor` check, and the `flows` group whose
  `flows report` exits non-zero on a red run so a pipeline can gate on it.
- Configuration from a flag, the environment, a `.env` file or
  `~/.config/pyqatouch/config.json`, with the file written owner-only.
- Python 3.11 or newer. Two runtime dependencies: `httpx` and `rich`.
- A documentation site built from `docs/` with MkDocs Material, and a release
  workflow that publishes over OIDC trusted publishing after a person approves
  it.

### Fixed before the first release, found by running it against a live instance

- Creating a run sends `assign_to` and `milestone_key`. The instance answers 400
  with `The parameter assignTo is missing` and then `The parameter milestoneKey
  is missing`, so the client now raises `QATouchValidationError` before the call
  instead of failing after it.
- Run creation unwraps `{"success": true, "data": [...]}`, which the client did
  not do, so the created run's key was lost even when the run existed.
- The calls that used to look like they worked now raise: an unknown run (which
  answers 200 with `No Test Run found`), a result for a case that is not in the
  run, an unknown project, and an unknown case (which makes the instance answer
  with a PHP 500).
- `QATouch.__exit__` no longer suppresses an exception raised inside a `with`
  block.

### Not part of the package

`pyqatouch/fake/`, `pyqatouch/demo.py`, `examples/` and `integration/` stay in
the repository: the fake is what the test suite runs against, and the demos are
recorded from it. `scripts/check_artifacts.py` fails the build if any of them
reaches the wheel or the sdist.

`docs/limits.md` lists what the QA Touch API does not expose, so you do not have
to find out by trying.
