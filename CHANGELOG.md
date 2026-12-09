# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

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
- A `pyqatouch` CLI with 40+ commands, `--json`, `--dry-run`, project lookup by
  name, profiles and a `doctor` check.
- Retries with exponential backoff on 429/5xx, a client-side rate limiter and
  structured logging driven by `PYQATOUCH_*` environment variables.
- `docs/architecture.md` explaining the request path, the section helpers and
  how to add an endpoint.
- `scripts/demo_offline.py`, which runs the CLI against a local fake API so the
  output can be seen without credentials.

### Changed

- The project now builds with [hatchling](https://hatch.pypa.io/) and manages
  its environment with [uv](https://docs.astral.sh/uv/); the pdm setup, its
  lock file and its scripts are gone.
- Section methods return parsed payloads (`Record` objects, lists and counts)
  instead of raw `httpx.Response` objects. `qatouch.http_client` still exposes
  the underlying session, and `qatouch.request()` returns the decoded payload
  for anything not wrapped yet.

### Fixed

- `QATOUCH_API_END_POINT` now ends with a slash, which is what httpx needs to
  join paths without dropping the `/api/v1` prefix.
- `QATouch.__exit__` no longer suppresses exceptions raised inside a `with`
  block.
