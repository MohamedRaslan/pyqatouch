# Contributing

## Set up

```shell
git clone https://github.com/MohamedRaslan/pyqatouch
cd pyqatouch
uv sync                                  # creates .venv, installs dev and docs groups
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

## The loop

```shell
uv run pytest                            # the whole suite, against a fake API
uv run pytest --cov=pyqatouch --cov-report=term-missing
uv run ruff check .
uv run ruff format .
uv run mypy src
uv run mkdocs serve                      # the docs site on localhost:8000
```

CI runs exactly these, on Python 3.11, 3.12 and 3.13, plus a build and a
`twine check`.

## Tests never touch the network

`tests/fake_server.py` is a local stand-in for the QA Touch API. It records
every request so a test can assert on the method, the path, the query string and
the body, and it lets a test register the payload it wants back.

```python
def test_projects_list(client, fake):
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])

    assert client.projects.get_list()[0].name == "Demo"
    assert fake.last("GET").param("page") is None
```

Tests marked `live` are the exception and only run with real credentials:

```shell
QATOUCH_DOMAIN=acme QATOUCH_API_TOKEN=... uv run pytest -m live integration
```

## Adding an endpoint

1. Add a method to the right module in `src/pyqatouch/sections/`.
2. Register a new section in `qatouch.py` only if the area is new.
3. Add the CLI command in `cli/main.py` and a handler in `cli/commands_read.py`
   or `cli/commands_write.py`.
4. Register the handler in `READ_HANDLERS` / `WRITE_HANDLERS` /
   `FLOW_HANDLERS`.
5. Add a test to `tests/test_sections.py` (or `test_flows.py`).
6. Add the row to [API coverage](api-coverage.md) and to the README table.

[Architecture](architecture.md) walks through the request path and the section
helpers.

## What the commit message decides

Nobody edits the version by hand. The release process reads the commits since
the last tag and applies the rule everybody already knows:

| the commit says | the bump |
| --- | --- |
| `fix:`, `perf:`, `refactor:`, `docs:`, `chore:`, `ci:`, `test:`, anything else | patch |
| `feat: ...` | minor |
| `feat!: ...`, `fix!: ...`, or a `BREAKING CHANGE:` footer | major |

The highest one wins across every commit since the last tag. Two limits keep it
honest: a commit that is not written in the conventional form counts as a patch,
never as a minor or a major, because the history has not said it is bigger; and
a breaking change is only ever a major when the commit says so with a `!` or a
`BREAKING CHANGE:` footer, never because the change looked big. With no commits
since the last tag there is nothing to release, and the gate stops rather than
shipping the same version again.

