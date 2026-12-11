# CI and JUnit

CI already writes a JUnit report. The point of the library in a pipeline is to
turn that report into QA Touch results without a bespoke script.

## GitHub Actions

```yaml
name: tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync
      - run: uv run pytest --junitxml=reports/junit.xml
      - name: Push the results to QA Touch
        if: always()
        run: |
          uv run pyqatouch flows push-junit reports/junit.xml \
            --project "$QATOUCH_PROJECT" \
            --run-name "CI ${GITHUB_REF_NAME} ${GITHUB_RUN_NUMBER}" \
            --filter mode=automation \
            --assign-to "$QATOUCH_ASSIGN_TO" \
            --release "$QATOUCH_MILESTONE"
        env:
          QATOUCH_DOMAIN: ${{ secrets.QATOUCH_DOMAIN }}
          QATOUCH_API_TOKEN: ${{ secrets.QATOUCH_API_TOKEN }}
          QATOUCH_PROJECT: ${{ vars.QATOUCH_PROJECT }}
          QATOUCH_ASSIGN_TO: ${{ vars.QATOUCH_ASSIGN_TO }}
          QATOUCH_MILESTONE: ${{ vars.QATOUCH_MILESTONE }}
```

`--assign-to` and `--release` are not decoration: a run created without an
assignee or a milestone is rejected by QA Touch with HTTP 400. If you would
rather report into a run someone else created, pass `--run-key` instead and
neither is needed.

`if: always()` matters: a failing suite is exactly the report you want to push.
`flows report` exits `1` on a red run, so a second step can gate on the pass
rate.

Or one line, with the reusable action from
[pytest-qatouch](https://github.com/MohamedRaslan/pytest-qatouch), which ships
with the plugin's 1.0 release:

```yaml
      - uses: MohamedRaslan/pytest-qatouch@v1
        with:
          domain: ${{ secrets.QATOUCH_DOMAIN }}
          api-token: ${{ secrets.QATOUCH_API_TOKEN }}
          project-key: ${{ vars.QATOUCH_PROJECT }}
          run-name: "CI ${{ github.ref_name }} #${{ github.run_number }}"
          filter: mode=automation
          assign-to: ${{ vars.QATOUCH_ASSIGN_TO }}
          milestone: ${{ vars.QATOUCH_MILESTONE }}
```

It installs the plugin, runs pytest with the right options, creates the run
and pushes the results. Outputs `run-key` and `pass-rate` are there for a
later step.

## GitLab CI

```yaml
qa-touch:
  image: python:3.12
  script:
    - pip install pyqatouch
    - pytest --junitxml=reports/junit.xml || true
    - pyqatouch flows push-junit reports/junit.xml
      --project "$QATOUCH_PROJECT" --run-name "CI $CI_PIPELINE_ID" --filter mode=automation
  artifacts:
    when: always
    reports:
      junit: reports/junit.xml
```

## Which case does a test belong to?

In order:

1. `--map "test_checkout[TR0028]"=TR0028` (or `--map test_checkout=TR0028`);
2. a property on the test case: `<property name="qatouch" value="TR0028"/>`
   (`qatouch_case`, `case_code` and `tr` are accepted too);
3. a `TR0028` token in the test name or the class name, for example
   `test_checkout[TR0028]` or `test_checkout_tr0028`.

A test that matches nothing stops the push unless you pass `--skip-unmatched`,
so a renamed test fails loudly instead of quietly dropping a result.

```python
import pytest


@pytest.mark.parametrize("case", ["TR0028"])
def test_checkout(case, record_property):
    record_property("qatouch", case)
    ...
```

## From Python

```python
from pyqatouch import CaseFilter, QATouch

with QATouch() as qatouch:
    report = qatouch.flows.push_junit(
        "DEMO",
        "reports/junit.xml",
        run_name="Nightly",
        case_filter=CaseFilter(mode="automation"),
        comments="pushed by the nightly build",
    )
    print(report["run_key"], report["pushed"])
```

Or push into a run you created yourself:

```python
qatouch.results.push_results(
    project_key="DEMO",
    testrun_key="vw8Ml",
    results=[("TR0028", "passed"), ("TR0029", "failed")],
)
```

## Reading a run back as JUnit

The other direction, when QA Touch is the source of truth and a dashboard wants
JUnit XML:

```shell
pyqatouch export --project Payments --run vw8Ml --out reports/vw8Ml-junit.xml
```

```python
with QATouch() as qatouch:
    print(qatouch.flows.export_junit("Payments", "vw8Ml", "reports/vw8Ml-junit.xml"))
```

One `<testsuite>` per module, a `<failure>` for every failed case with its
comments as the message, a `<skipped>` for everything that is not a pass or a
fail. The report round-trips: the exported case codes are what `junit push`
looks for.

## Status mapping

| JUnit | QA Touch |
| --- | --- |
| no failure child | `passed` |
| `<failure>` or `<error>` | `failed` |
| `<skipped>` | `blocked` |

The mapping is a dict you can pass in (`status_map=`), so a team that treats a
skip as `untested` can say so.
