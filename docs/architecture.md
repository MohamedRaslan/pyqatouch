# How the package fits together

```
pyqatouch/
├── qatouch.py        the client: auth, retries, JSON decoding, request path
├── ratelimit.py      the token bucket, the 429 cool-down and the adaptive rate
├── sections/         one module per area of the QA Touch API
├── flows.py          CaseFilter, filtered runs, JUnit sync, run reports
├── statuses.py       maps "passed" / "failed" / ... to QA Touch status ids
├── models.py         thin record + page helpers over the raw JSON
├── junit.py          JUnit XML -> QA Touch results
├── config.py         profiles, environment variables, .env, config file
├── exceptions.py     one exception type per failure mode
├── utils.py          query cleaning, logging setup, file handles
└── cli/
    ├── main.py       the argparse tree and the handler table
    ├── context.py    parsed args, console, lazy client, project lookup
    ├── commands_read.py   list / get / count / summary
    ├── commands_write.py  create / update / push
    ├── commands_flows.py  filters, flows, run reports
    └── render.py     rich tables, JSON, quiet mode
```

## The layers

`QATouch` owns the transport. The `sections/` modules are thin: each method is
one endpoint. `flows.py` sits on top of the sections and composes them into the
sequences people actually run. The CLI sits on top of both, and never contains
business logic of its own beyond argument parsing and rendering.

## The request path

Every call goes through one method, `QATouch._request(method, path, ...)`:

1. `_acquire_slot()` asks the client-side rate limiter for a token. When the
   budget is spent it sleeps for exactly as long as the next token needs, and
   when a `429` has paused the client it waits out that pause first.
2. The request is sent with `httpx`. Two headers are always attached:
   `domain: <your subdomain>` and `api-token: <token>`.
3. On a connection error, or on 429/5xx for an idempotent method, it backs off
   (`backoff_factor * 2**attempt`, plus jitter, and `Retry-After` when the API
   sends one) and tries again, up to `max_retries`. A `429` also drains the
   bucket, pauses every thread sharing the client, and halves the sustained
   rate, which then climbs back after a calm minute.
4. `_decode()` turns the response into Python: JSON when it parses, text when it
   does not, and an exception when the status is >= 400 or the body says
   `{"success": false}`.

Because everything funnels through `_request`, retries, rate limiting, logging
and error handling are written once.

## Sections

`sections/base.py` holds `BaseSection`, which gives every area the same verbs:

| helper | what it does |
| --- | --- |
| `_get`, `_post`, `_patch` | one request, raw decoded body |
| `_post_one` / `_patch_one` | same, but return the first record of the reply |
| `_list(path, **params)` | follow `meta.last_page`, return every record |
| `_one(path)` | return the first record, or raise `QATouchNotFound` |
| `_count(path)` | return the `count` field as an int |
| `paginate(...)` / `iter_items(...)` | generators, for big projects |
| `collect(...)` | pull every page, with an optional cap |

Each module then reads like the API docs: `projects.py`, `testcases.py`,
`modules.py`, `releases.py`, `testplans.py`, `workspaces.py`, `testruns.py`,
`results.py`, `defects.py`, `requirements.py`, `reports.py`.

The plan in the original README asked for `get_*` names and section objects
(`qatouch.projects.get_list()`, `qatouch.testruns.add_results(...)`). Those names
are kept. The newer snake_case aliases (`list()`, `get()`, `count()`) sit next to
them, so both styles work.

## Statuses

QA Touch stores a status as an id, not a string. `statuses.py` holds the
documented ids (1 passed, 2 untested, 3 blocked, 4 retest, 5 failed,
6 not applicable, 7 in progress) and `StatusResolver` prefers the live
`getAvailableStatuses` reply for your domain, so a custom status list still
resolves. `qatouch.statuses.resolve("failed")` returns the id; it also accepts
`5`, `"5"` and `"in progress"`.

## The JUnit bridge

`junit.py` reads a JUnit XML report and turns each `<testcase>` into a result:

1. The case code comes from the test name in square brackets
   (`test_login[TR0028]`), or from a `<property name="qatouch_case">`, or from a
   `qatouch_case` attribute.
2. The status comes from the child element: `<failure>`/`<error>` -> failed,
   `<skipped>` -> untested, otherwise passed.
3. `build_mapping()` can fill gaps by matching test names against case titles in
   QA Touch.

`qatouch.junit.push_results(...)` then sends them through `results`, in
batches, with `--dry-run` available from the CLI.

## The CLI

`cli/main.py` builds the argparse tree and dispatches to a handler table
(`cli/commands_read.py` for reads, `cli/commands_write.py` for writes).
Every write handler takes `dry_run` and prints what it would send.
`cli/render.py` owns output: rich tables for people, `--json` for scripts,
`--quiet` to drop the trailing row count.

## Flows

`flows.py` holds three ideas:

- `CaseFilter` is a dataclass that knows which conditions the server can apply
  (`moduleKey`, `mode`, `requirementKey`) and which ones it has to apply itself
  as the pages arrive (title, tags, status, keys, limit).
- `create_run_from_filter` picks the cheapest endpoint that can express the
  filter: a single module with no other conditions becomes
  `POST /testRun/specific/module/mode`, anything else is resolved to case keys
  and sent to `POST /testRun/specific`. `dry_run` returns the same `FlowPlan`
  without sending anything.
- `push_junit` and `report_run` are the CI ends of the same story: create the
  run if needed, push the results, then read the pass rate back.

Because every flow goes through the sections, it inherits pagination, status
resolution, retries and rate limiting for free.

## Adding an endpoint

```python
# src/pyqatouch/sections/attachments.py
from pyqatouch.sections.base import BaseSection


class Attachments(BaseSection):
    """Files attached to a test case."""

    def get_list(self, project_key: str) -> list[dict]:
        return self._list(f"/getAllAttachments/{project_key}")
```

Then register it in `qatouch.py` (`self.attachments = Attachments(self)`) and
add a CLI command in `cli/main.py` plus an entry in `READ_HANDLERS`. The fake
server in `tests/fake_server.py` makes the new call testable without a domain.
