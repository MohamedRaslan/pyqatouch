# Quickstart

## Install

```shell
uv add pyqatouch
# or
pip install pyqatouch
```

Python 3.10 or newer. The only runtime dependencies are `httpx` and `rich`.

## Get an api-token

In QA Touch: **User -> Edit profile -> General settings -> Generate API Key**.
The API itself is a Professional and Enterprise plan feature on the QA Touch
side; the client works the same either way.

## Point the client at your domain

Resolution order, highest first:

1. what you pass to `QATouch(...)`;
2. the environment: `QATOUCH_DOMAIN`, `QATOUCH_API_TOKEN`, `QATOUCH_BASE_URL`,
   `QATOUCH_RATE_LIMIT`, `QATOUCH_PROFILE`;
3. a `.env` file in the current directory (or `--env-file` on the CLI);
4. a profile in `~/.config/pyqatouch/config.json` (override with `--config` or
   `PYQATOUCH_CONFIG`).

```shell
export QATOUCH_DOMAIN=acme          # acme.qatouch.com works too
export QATOUCH_API_TOKEN=xxxxxxxx
```

```python
from pyqatouch import QATouch

qatouch = QATouch()  # reads the environment
print(qatouch.ping())  # True when the domain answers
qatouch.close()
```

Or save a profile once and forget about it:

```shell
pyqatouch config init --domain acme
pyqatouch config show
```

`config init` prompts for the token without echoing it, and writes the file
with owner-only permissions.

## The first reads

```python
from pyqatouch import QATouch

with QATouch() as qatouch:
    project = qatouch.projects.find("Payments")  # by name or by key
    key = project.key
    print(qatouch.testcases.count(key))
    print(qatouch.modules.get_list(key))
    for run in qatouch.testruns.get_list(key):
        print(run.key, run.name)
```

## The first writes

Every write in the library takes a `dry_run`, and the CLI has `--dry-run` on
every command that changes something:

```shell
pyqatouch results update-many --project DEMO --run vw8Ml \
    --result TR0028=passed --result TR0029=failed --dry-run
```

When the plan looks right, drop `--dry-run`.

## See it without credentials

`scripts/demo_offline.py` starts a local fake of the QA Touch API and runs the
real CLI against it:

```shell
uv run python scripts/demo_offline.py
```

!!! example "Demo slot: offline demo"
    Planned capture: `docs/assets/demos/offline-demo.gif`. Narration script:
    [Demos](demos.md#offline-demo).

## Next

- [Flows](flows.md) for the multi-step operations.
- [CLI](cli.md) for the full command list.
- [CI and JUnit](ci.md) to wire it into a pipeline.
