# API coverage

Reference: every endpoint in the public QA Touch API reference at
[doc.qatouch.com](https://doc.qatouch.com/), the client method that calls it,
and the CLI command that exposes it. 48 endpoints, in 49 rows, because
`getTestCasesDetail` appears twice in the reference, once addressed by case key
and once by case id. Each row has a test in `tests/test_sections.py` or
`tests/test_flows.py`.

Where the API will not do something, [Limits](limits.md) says so rather than
this table implying it works.

## Projects

| endpoint | Python | CLI |
| --- | --- | --- |
| `GET /getAllProjects` | `projects.get_list()` | `projects list` |
| `GET /getAllProjects/{projectKey}` | `projects.get(key)` | `projects get` |
| `GET /count/allProjects` | `projects.count()` | `projects count` |
| `POST /project` | `projects.create(name)` | `projects create` |

## Test cases and modules

| endpoint | Python | CLI |
| --- | --- | --- |
| `GET /getAllTestCases/{projectKey}` | `testcases.get_list()`, `iter_all()`, `collect()` | `cases list`, `cases list --all` |
| `GET /getTestCasesDetail/{projectKey}/{caseKey}` | `testcases.get()` | `cases get` |
| `GET /getTestCasesDetail/{projectKey}/{caseID}` (custom fields) | `testcases.get()` | `cases get` |
| `GET /count/allTestCases/{projectKey}` | `testcases.count()` | `cases count` |
| `GET /getTestCasesSteps/{caseID}` | `testcases.get_steps()` | `cases steps` |
| `GET /getAllModules/{projectKey}` | `modules.get_list()` | `modules list` |
| `POST /module` | `modules.create()` | `modules create` |
| `POST /testCase` | `testcases.create()` | `cases create` |

## Releases, test plans, workspaces

| endpoint | Python | CLI |
| --- | --- | --- |
| `GET /getAllMilestones/{projectKey}` | `releases.get_list()` | `releases list` |
| `GET /count/allMilestones/{projectKey}` | `releases.count()` | `releases count` |
| `POST /milestone` | `releases.create()` | `releases create` |
| `GET /getAllTestPlan/{projectKey}` | `testplans.get_list()` | `plans list` |
| `GET /countTestPlan/{projectKey}` | `testplans.count()` | `plans count` |
| `GET /getAllWorkspace` | `workspaces.get_list()` | `workspaces list` |

## Test runs and results

| endpoint | Python | CLI |
| --- | --- | --- |
| `GET /getAllTestRuns/{projectKey}` | `testruns.get_list()`, `iter_all()` | `runs list` |
| `GET /getTestRundetails/{projectKey}/{testrunKey}` | `testruns.get_detail()` | `runs get` |
| `GET /count/allTestRuns/{projectKey}` | `testruns.count()` | `runs count` |
| `GET /testRunResults/{projectKey}/{testRunKey}` | `testruns.get_results()`, `iter_results()` | `runs results`, `runs results --all` |
| `GET /testRunResults/{projectKey}/{releaseKey}` | `testruns.results_for_release()` | `runs results-for-release` |
| `GET /testRunResults/history/{projectKey}/{testRunKey}/{resultKey}` | `testruns.result_history()` | `results history` |
| `GET /getTestRunlist/{caseID}` | `testruns.runs_for_case()` | `cases runs` |
| `GET /testRuns/getAvailableStatuses` | `testruns.get_statuses()`, `statuses.resolve()` | `statuses list` |
| `GET /testRun/availableUsers/{projectKey}` | `testruns.available_users()` | `runs users` |
| `POST /testRun/specific` | `testruns.create_specific()`, `flows.create_run_from_filter()` | `runs create --case`, `flows create-run` |
| `POST /testRun/specific/module/mode` | `testruns.create_from_modules()`, `flows.create_run_from_filter()` | `runs create --module`, `flows create-run` |
| `PATCH /testRunResults/status` | `results.update_status()` | `results update` |
| `PATCH /bulkupdate` | `results.bulk_update()` | `results bulk` |
| `PATCH /testRunResults/status/multiple` | `results.update_by_case_code()`, `results.push_results(identifier="code")` | `results update-many`, `junit push`, `flows push-junit` |
| `POST /testRunResults/testrun/code` | `results.update_by_tr_code()`, `push_results(identifier="tr")` | `results update-many --identifier tr` |
| `POST /runresult/updatestatus/multiple` | `results.update_by_case_key()`, `push_results(identifier="key")` | `results update-many --identifier key` |
| `POST /testRunResults/add/results` | `results.add_results()` | `results add` |
| `PATCH /testRunResults/steps/status` | `results.update_steps()` | `results steps` |

## Defects

| endpoint | Python | CLI |
| --- | --- | --- |
| `GET /getAllDefects/{projectKey}` | `defects.get_list()` | `defects list` |
| `GET /count/allDefects/{projectKey}` | `defects.count()` | `defects count` |
| `POST /defects` (with `file[]`) | `defects.create(files_paths=...)` | `defects create --attachment` |
| `GET /defects/status` | `defects.statuses()` | `defects meta` |
| `GET /defects/severity` | `defects.severities()` | `defects meta` |
| `GET /defects/issueType` | `defects.issue_types()` | `defects meta` |
| `GET /defects/environment` | `defects.environments()` | `defects meta` |
| `GET /defects/priority` | `defects.priorities()` | `defects meta` |

## Requirements

| endpoint | Python | CLI |
| --- | --- | --- |
| `GET /getAllRequirements/{projectKey}` | `requirements.get_list()` | `requirements list` |
| `GET /count/allRequirements/{projectKey}` | `requirements.count()` | `requirements count` |
| `GET /getAllRequirementDocuments/{projectKey}` | `requirements.get_documents()` | `requirements documents` |
| `POST /requirement/document` | `requirements.create_document()` | `requirements create-doc` |
| `POST /requirement` | `requirements.create()` | `requirements create` |

!!! note "Two places where the docs disagree with themselves"
    The requirement-documents page is headed `POST` but its canonical line and
    its `curl` sample are both `GET`; the client uses `GET`, which is what the
    API answers.

    The test-case "custom fields" page documents the same URL as "individual
    test case detail", so one method serves both.

## Beyond the public reference

These are in the client and the CLI because QA Touch answers them, but they are
not in the public reference. They are listed here so nobody mistakes them for
documented behaviour:

| endpoint | Python | CLI |
| --- | --- | --- |
| `GET /getProjectAnalytics/{projectKey}` | `projects.analytics()`, `reports.project_analytics()` | `projects analytics`, `reports analytics` |
| `GET /reports/modules/{projectId}` | `reports.module_statistics()` | `reports modules` |
| `GET /reports/issues/{projectId}` | `reports.issue_statistics()` | `reports issues` |
| `GET /reports/requirements/{projectId}` | `reports.requirement_statistics()` | `reports requirements` |
| `POST /testCase/steps` | `testcases.create_with_steps()` | `cases create --step` |
| `POST /testCase/text` | `testcases.create_text()` | - |
| `POST /testCase/import` | `testcases.import_csv()` | `cases import` |

## Attachments

QA Touch's reference takes files as multipart `file[]` on two endpoints:
`POST /testRunResults/add/results` (run results) and `POST /defects` (defects).
It documents nothing that lists, downloads or deletes an attachment, and
nothing that attaches a file to a test case. The client does not invent one:

| what | where it comes from |
| --- | --- |
| `attachments.upload_to_result()` | `POST /testRunResults/add/results` with `file[]` |
| `attachments.upload_to_defect()` | `POST /defects` with `file[]` |
| `attachments.list_for_run()` | the attachments the run's results return |
| `attachments.download(url)` | any URL a payload returned, fetched directly |
| `attachments.upload_to_case()` | raises: the API has no such endpoint |

## What the client adds on top

| helper | what it does |
| --- | --- |
| `paginate` / `iter_items` / `collect` | follow `meta.last_page` on any endpoint |
| `statuses.resolve` | map a status name to the id your domain uses |
| `results.push_results` | pick the endpoint, chunk the batch, resolve statuses |
| `testruns.summary` | counts and pass rate for a run |
| `projects.find` | resolve a project name to its key |
| `flows.*` | filter, create a run, push JUnit, export JUnit, report a run |
| `junit.*` | read a JUnit XML report into `(case, status)` pairs |
| `export.*` | write a run back out as JUnit XML, one suite per module |
| `AsyncQATouch` | every section, awaited, on a worker-thread pool |
| `attachments.*` | uploads the API supports, plus listing and downloading |
