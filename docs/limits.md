# Limits

Everything on this page was found by running this client against a live QA Touch
instance, not by reading the documentation. They are gaps in the QA Touch API,
or in what this client does with it, and they are listed so nobody plans work
around something that cannot happen.

## What the API will not do

- **Test plans are read only.** The client lists and counts them
  (`getAllTestPlan`, `countTestPlan`). There is no way to create one:
  `POST testPlan` answers 404, and so does `POST testPlan/fromRun`. A plan
  cannot be created, linked to cases, linked to runs, or built from a run.
- **Test suites are unreachable.** A case carries a `TestSuites: []` field, so
  suites exist in the UI, but no API route was found that reads or writes them.
- **No case-to-release link.** Cases cannot be attached to a release through the
  API: `testCase/linkMilestone` answers 404. A run carries a milestone at
  creation, which is the only release link there is.
- **No case edit.** A case can be created and read, not changed:
  `testCase/edit` and `testCase/update` both answer 404.
- **No adding a case to an existing run.** A run's cases are fixed when it is
  created; `testRun/add/cases` answers 404.

## What the instance does that you should not trust

- **A bad key is not always an error.** An unknown run answers HTTP 200 with
  `{"msg": "No Test Run found"}`, and an unknown project answers HTTP 400
  `{"msg": "Project ID is required"}`. This client raises on both, but the
  status codes say otherwise, so anything talking to QA Touch directly should
  not treat a 200 as proof that the thing exists.
- **A push can be accepted and dropped.** A result for a case that is not in the
  run comes back as HTTP 200 `{"success": "msg"}`. `push_results` reads the run
  back and raises when the cases it pushed are not there, which is the only
  honest check available.
- **A create is not a read.** Creates answer `{"success": true, "data": ...}`
  with camelCase keys (`moduleKey`, `milestone_id`, `defect_id`), while lists
  and reads answer snake_case. `testcases.create` returns no case key at all, so
  the case has to be found by title afterwards. Run creation unwraps the
  envelope; the other creates return it exactly as the instance sends it.
- **Some counts and lists answer empty rather than failing.**
  `modules.count` fails on the instance used here because the route is missing,
  and `attachments.list_for_run` and `results_for_release` can answer empty even
  when an upload or a release link exists.

## What that means for a plan

If a workflow needs test plans, suites, case edits, or cases attached to
releases, this client cannot build it, and neither can anything else against
the same API today. Everything else in the [API coverage](api-coverage.md)
table works, and the parts that matter for CI, which are runs, results,
comments, attachments on results, defects and JUnit in both directions, are
exercised against a live instance.
