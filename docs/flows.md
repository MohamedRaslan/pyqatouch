# Flows

Sections mirror endpoints. Flows do the sequences people actually run:

1. pick the cases with a filter,
2. create a run out of them,
3. push the results,
4. read the pass rate back.

Everything below hangs off `qatouch.flows` and is built on the sections, so it
inherits pagination, status resolution, retries and rate limiting.

## CaseFilter

```python
from pyqatouch import CaseFilter

case_filter = CaseFilter(
    modules=["M1"],  # module key or module name, one or more
    mode="automation",  # automation | manual
    requirement=None,  # requirement key, cannot be combined with modules
    title_contains="checkout",  # case-insensitive, title or description
    tags=["smoke"],  # every tag listed must be on the case
    statuses=["untested"],  # case status to keep
    keys=["C1", "C2"],  # explicit keys: nothing is listed
    limit=25,  # stop after this many matches
    max_pages=20,  # how far to page while filtering
)
```

What the server can filter (`moduleKey`, `mode`, `requirementKey`) is sent as
query parameters. Everything else is applied client side as the pages come in,
because QA Touch has no query language for it. A single module with no other
conditions becomes a module run, which is one call no matter how many cases the
module holds.

`CaseFilter.parse` reads a compact expression, which is also what `--filter`
accepts on the CLI:

```python
CaseFilter.parse("module=M1 mode=automation title~checkout tag=smoke limit=25")
```

`~` and `=` both mean "matches"; commas work as separators too. An unknown key
raises instead of being ignored, so a typo cannot quietly widen a run.

## Filter the cases

```python
matches = qatouch.flows.filter_cases("Payments", CaseFilter(tags=["smoke"]))
for case in matches:
    print(case.key, case.title)

keys = qatouch.flows.case_keys("Payments", CaseFilter(mode="automation", limit=10))
```

`filter_cases` returns `Record` objects; `case_keys` returns just the keys.

## Create a run from a filter

```python
plan = qatouch.flows.create_run_from_filter(
    "Payments",  # project key or name
    "Nightly 2026-12-10",
    CaseFilter(modules=["M1"], mode="automation"),
    assign_to="U1",  # required: QA Touch refuses a run with no assignee
    release="REL1",  # required: QA Touch refuses a run with no milestone
    tags="nightly",  # optional, specific runs only
    dry_run=False,
)

print(plan.run_key, plan.endpoint, len(plan.case_keys))
```

A run needs an assignee and a milestone. Both were optional until the first
run against a live instance, which answered `The parameter assignTo is missing`
and then `The parameter milestoneKey is missing` with HTTP 400. Pass both, or
the call raises `QATouchValidationError` before it reaches the network.

It picks the cheapest endpoint that can express the filter:

| filter | endpoint | calls |
| --- | --- | --- |
| one module, nothing else | `POST /testRun/specific/module/mode` | 1 |
| anything else | `POST /testRun/specific` with `caseId[]` | 1 + one per page read |

With `dry_run=True` nothing is sent: `plan.to_dict()` shows the endpoint, the
payload and the exact case keys that would go in, which is what the CLI prints.

`FlowPlan` fields: `action`, `project_key`, `filter`, `endpoint`, `payload`,
`case_keys`, `created`, `run_key`, `run`, `details`.

## Push a JUnit report

```python
report = qatouch.flows.push_junit(
    "Payments",
    "reports/junit.xml",
    run_name="Nightly",  # omit run_name/run_key to name it after the file
    case_filter=CaseFilter(mode="automation"),
    skip_unmatched=False,  # refuse to silently drop tests
    comments="pushed by CI",
)

print(report["run_key"], report["pushed"], report["created_run"])
```

Without `run_key` it creates the run first (from `case_filter`), then pushes.
With `run_key` it pushes into the existing run and creates nothing.

The mapping rules are the ones in [CI and JUnit](ci.md): an explicit map, a
`qatouch` property on the test, or a `TR0028` token in the test name.

## Read a run back

```python
report = qatouch.flows.report_run("Payments", "vw8Ml")
# {'total': 12, 'counts': {'passed': 10, 'failed': 2}, 'pass_rate': 83.33,
#  'failed_cases': ['TR0031', 'TR0034'], 'green': False, ...}
```

`pyqatouch flows report` prints the same thing and exits `1` when the run is not
fully green, so a pipeline can gate on it.

!!! example "Demo slot: filtered run"
    Planned capture: `docs/assets/demos/filtered-run.gif`, `pyqatouch cases
    filter` then `pyqatouch flows create-run --dry-run` and the real run.
    Narration script: [Demos](demos.md#filtered-run).
