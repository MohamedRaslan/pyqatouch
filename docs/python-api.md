# Python API

One object, one `httpx` session, one rate limiter. Everything the library does
goes through `QATouch.request`, so retries, throttling, logging and error
mapping are written once.

```python
from pyqatouch import QATouch

qatouch = QATouch(
    domain="acme",
    api_token="...",
    rate_limit=50,  # requests per minute, 0 disables client-side limiting
    timeout=30.0,  # per request
    max_retries=2,  # on 429 and 5xx
    backoff_factor=0.5,
)
```

Use it as a context manager so the connection pool is closed for you. The
client is safe to share between threads.

## Sections

Each area of the API is an attribute on the client. Records come back as
`Record`, a `dict` with attribute access, so `project.key` and
`project["project_key"]` both work and nothing in the payload is dropped.

### projects

| method | endpoint |
| --- | --- |
| `get_list()` | `GET /getAllProjects` |
| `count()` | `GET /count/allProjects` |
| `get(project_key)` | `GET /getAllProjects/{project_key}` |
| `create(name)` | `POST /project` |
| `analytics(project_key)` | `GET /getProjectAnalytics/{project_key}` |
| `find(name_or_key)` | client side, over `get_list()` |

`find` matches a key, then a name, then a unique partial name, and raises
`QATouchValidationError` when a name is ambiguous.

### testcases

| method | endpoint |
| --- | --- |
| `get_list(project_key, *, module_key, mode, requirement_key, view, page)` | `GET /getAllTestCases/{project_key}` |
| `iter_all(project_key, *, max_pages, **filters)` | the same, page by page |
| `count(project_key)` | `GET /count/allTestCases/{project_key}` |
| `get(project_key, case_key)` | `GET /getTestCasesDetail/{project_key}/{case_key}` |
| `get_steps(case_key)` | `GET /getTestCasesSteps/{case_key}` |
| `create(project_key, section_key, case_title)` | `POST /testCase` |
| `create_with_steps(...)` | `POST /testCase/steps` |
| `create_text(...)` | `POST /testCase/text` |
| `import_csv(project_key, csv_path)` | `POST /testCase/import` |
| `search(project_key, query, *, limit, max_pages)` | client side |

`get_list` refuses `module_key` together with `requirement_key`, and `view`
without `mode`, because the API does too.

### modules, releases, testplans

```python
qatouch.modules.get_list(project_key)
qatouch.modules.count(project_key)
qatouch.modules.create(project_key, "Checkout", parent_key=None)

qatouch.releases.get_list(project_key)  # milestones in the API
qatouch.releases.count(project_key)
qatouch.releases.create(project_key, "1.4.0")

qatouch.testplans.get_list(project_key, name=None)
qatouch.testplans.count(project_key)
```

### testruns

| method | endpoint |
| --- | --- |
| `get_list(project_key, name=None, page=None)` | `GET /getAllTestRuns/{project_key}` |
| `iter_all(project_key, name=None, *, max_pages)` | the same, page by page |
| `count(project_key)` | `GET /count/allTestRuns/{project_key}` |
| `get_detail(project_key, testrun_key)` | `GET /getTestRundetails/{project_key}/{testrun_key}` |
| `get_results(project_key, testrun_key, page=None)` | `GET /testRunResults/{project_key}/{testrun_key}` |
| `iter_results(project_key, testrun_key, *, max_pages)` | the same, page by page |
| `results_for_release(project_key, release_key, status=None)` | `GET /testRunResults/{project_key}/{release_key}` |
| `result_history(project_key, testrun_key, result_key)` | `GET /testRunResults/history/...` |
| `runs_for_case(case_key)` | `GET /getTestRunlist/{case_key}` |
| `available_users(project_key)` | `GET /testRun/availableUsers/{project_key}` |
| `get_statuses()` | `GET /testRuns/getAvailableStatuses` |
| `create_specific(project_key, test_run, case_ids, ...)` | `POST /testRun/specific` |
| `create_from_modules(project_key, test_run, module_keys, ...)` | `POST /testRun/specific/module/mode` |
| `summary(project_key, testrun_key)` | client side, over `iter_results` |

`summary` returns `{"test_run", "total", "counts", "passed", "pass_rate"}`.

### results

QA Touch has four endpoints for "set the status of a result", and they disagree
about how a case is identified:

| method | endpoint | identifier |
| --- | --- | --- |
| `update_status(project_key, testrun_key, result_key, status)` | `PATCH /testRunResults/status` | run result key |
| `update_by_case_code(project_key, testrun_key, results)` | `PATCH /testRunResults/status/multiple` | case code, no `TR` |
| `update_by_tr_code(project_key, testrun_key, results)` | `POST /testRunResults/testrun/code` | case code with `TR` |
| `update_by_case_key(project_key, testrun_key, results)` | `POST /runresult/updatestatus/multiple` | internal case key |

On top of those:

- `bulk_update(project_key, testrun_key, status)` sets every result in a run.
- `add_results(...)` sets a status with comments, time spent and file
  attachments.
- `update_steps(...)` sets the status of individual steps.
- `push_results(project_key, testrun_key, results, identifier="code",
  comments=None, chunk_size=50, dry_run=False)` picks the endpoint, chunks the
  batch, and resolves every status name to the id your domain uses.
- `describe(results)` is what a dry run prints.

```python
qatouch.results.push_results(
    "DEMO",
    "vw8Ml",
    [("TR0028", "passed"), ("TR0029", "failed"), {"case": "TR0030", "status": "blocked"}],
    comments="pushed by the nightly build",
)
```

### defects

```python
qatouch.defects.get_list(project_key)
qatouch.defects.count(project_key)
qatouch.defects.create(project_key, priority="High", issue_summary="...", files_paths=["shot.png"])
qatouch.defects.statuses()  # and severities(), issue_types(), environments(), priorities()
qatouch.defects.metadata()  # all five lists in one dict
```

### requirements, workspaces, reports

```python
qatouch.requirements.get_list(project_key)
qatouch.requirements.count(project_key)
qatouch.requirements.get_documents(project_key)
qatouch.requirements.create_document(project_key, release_key, title)
qatouch.requirements.create(project_key, document_key, title, desc="")

qatouch.workspaces.get_list()

qatouch.reports.project_analytics(project_key)
qatouch.reports.module_statistics(project_id)
qatouch.reports.issue_statistics(project_id)
qatouch.reports.requirement_statistics(project_id)
```

### flows

The multi-step operations live on their own page: [Flows](flows.md).

## Pagination

QA Touch paginates anything that returns more than 50 rows and reports the
shape in a `meta` block. The client follows `meta.last_page` instead of
guessing.

```python
for page in qatouch.testcases.paginate(f"getAllTestCases/{key}", {"mode": "automation"}):
    print(page.current_page, page.last_page, len(page))

for case in qatouch.testcases.iter_items(f"getAllTestCases/{key}", max_pages=10):
    print(case.key)

everything = qatouch.testcases.collect(f"getAllTestCases/{key}", max_pages=None)
```

## Statuses

QA Touch stores a status as a numeric id in the bulk endpoints and as a string
in the `PATCH` ones. `qatouch.statuses.resolve("failed")` returns the id your
domain uses, asking `getAvailableStatuses` once and caching the answer. It
accepts `"failed"`, `"FAIL"`, `5`, `"5"` and `"in progress"`.

```python
from pyqatouch import canonical_name, status_id, status_slug

canonical_name("Pass")  # "passed"
status_id("blocked")  # 3
status_slug("not applicable")  # "not-applicable"
```

## Attachments

```python
with QATouch() as qatouch:
    qatouch.attachments.upload_to_result(
        "DEMO", "vw8Ml", ["r1"], "failed", ["reports/shot.png"], comments="see the screenshot"
    )
    for attachment in qatouch.attachments.list_for_run("DEMO", "vw8Ml"):
        if attachment.url:
            path = qatouch.attachments.download(attachment.url, "evidence/")
```

`upload_to_result` and `upload_to_defect` are the two uploads the API supports;
`upload_to_case` raises with the reason, because QA Touch has no endpoint for
it. `download` sends the domain headers only to your own host or to
`qatouch.com`, so a link in a payload cannot collect your api-token.

## Exporting a run as JUnit

```python
from pyqatouch import QATouch

with QATouch() as qatouch:
    summary = qatouch.flows.export_junit("DEMO", "vw8Ml", "reports/vw8Ml-junit.xml")
    print(summary["tests"], summary["failures"], summary["skipped"])
```

`pyqatouch.to_xml(results)` gives you the XML as a string when the results are
already in hand. See [CI and JUnit](ci.md#reading-a-run-back-as-junit).

## Async

`AsyncQATouch` awaits the same client on a worker-thread pool, so every section
is available and the retries, rate limiting and pagination are the same code.
See [Async](async.md).

## Errors

```python
from pyqatouch import QATouchNotFoundError, QATouchRateLimitError

try:
    qatouch.projects.get("NOPE")
except QATouchNotFoundError as exc:
    print(exc.status_code, exc.message, exc.method, exc.url)
```

Every exception derives from `QATouchError`:

| exception | when |
| --- | --- |
| `QATouchConfigError` | no domain or token, unreadable config |
| `QATouchValidationError` | a value was rejected before the request |
| `QATouchAuthError` | 401 or 403 |
| `QATouchNotFoundError` | 404 |
| `QATouchRateLimitError` | 429, carries `retry_after` |
| `QATouchServerError` | 5xx |
| `QATouchAPIError` | any other error payload, carries `status_code`, `payload`, `method`, `url` |
| `QATouchConnectionError` | DNS, TLS, timeout, reset |

## Introspection

```python
qatouch.stats()
# {'domain': 'acme', 'base_url': 'https://api.qatouch.com/api/v1/',
#  'retries': 0, 'rate_limit': {'rate_per_minute': 50, 'requests': 3, ...}}
```

`qatouch.http_client` is the underlying `httpx.Client` if you need a transport
tweak, and `qatouch.rate_limiter` is the limiter described in
[Rate limits and retries](rate-limits.md).

## Logging

```python
from pyqatouch import configure_logging

configure_logging(level="DEBUG")
```

Or through the environment: `PYQATOUCH_ENABLE_LOGGING=true`,
`PYQATOUCH_LOG_LEVEL=DEBUG`, `PYQATOUCH_LOG_FORMAT=...`,
`PYQATOUCH_INCLUDE_EXTERNAL_LOGS=true`.
