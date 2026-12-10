# pytest plugin

[pytest-qatouch](https://github.com/MohamedRaslan/pytest-qatouch) marks pytest
tests with the QA Touch case they cover, creates a test run, pushes the results
and can fail the session when the run is red. It uses pyqatouch for all the
HTTP, so it inherits pagination, retries and the rate limiter.

## Try it with no account

Needs pyqatouch from this repository and the plugin from its feature branch
(it needs pyqatouch 0.2.0, which is not on PyPI yet):

```shell
uv sync
uv pip install "pytest-qatouch @ git+https://github.com/MohamedRaslan/pytest-qatouch@feat/pyqatouch-client"
uv run python -m pyqatouch.fake --port 8080 &     # the fake, with demo data

# the plugin needs its own options; these three are for the pyqatouch commands below
export QATOUCH_DOMAIN=demo QATOUCH_API_TOKEN=demo-token
export QATOUCH_BASE_URL=http://127.0.0.1:8080/api/v1/
uv run pytest examples/pytest-plugin \
    --qatouch=true --qatouch-subdomain=demo --qatouch-api-token=demo-token \
    --qatouch-project-key=PAY \
    --qatouch-testrun-name="pytest {date}" \
    --qatouch-filter="mode=automation tag=smoke" \
    --qatouch-summary-file=qatouch-summary.json
```

The example has four tests marked `@TR(1)`, `@TR(2)`, `@TR(11)` and `@TR(18)`,
which are cases in the demo Payments project, and one of them fails on purpose.
The plugin creates a run from the filter, pushes four results, and prints the
run key and a 75% pass rate. Look at it afterwards:

```shell
uv run pyqatouch runs list --project PAY
uv run pyqatouch runs results --project PAY --run r0021
```

`QATOUCH_BASE_URL` is read by pyqatouch, which is how the plugin finds the
fake. The plugin has no base URL option of its own.

## What the plugin needs

The three connection options are required when the plugin is on, and the plugin
stops with a usage error that names the missing ones. The environment variables
`QATOUCH_DOMAIN` and `QATOUCH_API_TOKEN` are **not** a substitute for
`--qatouch-subdomain` and `--qatouch-api-token`; pass the options (or put them
in `pytest.ini`). `QATOUCH_BASE_URL` and `QATOUCH_RATE_LIMIT` are read by
pyqatouch as usual.

| option | pytest.ini key | default | when it is missing |
| --- | --- | --- | --- |
| `--qatouch` | `qatouch` | `false` | the plugin does nothing |
| `--qatouch-subdomain` | `qatouch-subdomain` | none | usage error when the plugin is on |
| `--qatouch-api-token` | `qatouch-api-token` | none | usage error when the plugin is on |
| `--qatouch-project-key` | `qatouch-project-key` | none | usage error when the plugin is on |
| `--qatouch-testrun-key` | `qatouch-testrun-key` | none | the plugin creates a run |
| `--qatouch-testrun-name` | `qatouch-testrun-name` | `pytest run {date} {time}` | the default title is used |
| `--qatouch-filter` | `qatouch-filter` | `mode=automation` | all automation cases |
| `--qatouch-auto-testrun` | `qatouch-auto-testrun` | `false`, but a run is created whenever no run key is given | see above |
| `--qatouch-fail-on-red` | `qatouch-fail-on-red` | `false` | the pytest exit code is not changed by QA Touch |
| `--qatouch-comments` | `qatouch-comments` | `Status changed by pytest-qatouch plugin.` | the default comment |
| `--qatouch-identifier` | `qatouch-identifier` | `code` | cases addressed by code (`code`, `tr` or `key`) |
| `--qatouch-summary-file` | `qatouch-summary-file` | none | no file is written |

The command line wins over `pytest.ini`, and `--qatouch=false` turns the plugin
off even when the ini file turns it on.

If pushing fails (network, bad token, no matching case), the plugin prints why,
writes `"status": "error"` to the summary file, and sets the pytest exit code
to failure. Tests without a marker are ignored. If no test carries a marker,
nothing is pushed and the summary says `no-results`.

The plugin's own README has the filter language and the GitHub Action inputs.
