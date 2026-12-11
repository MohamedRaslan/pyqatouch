# Contributing

## Set up

```shell
git clone https://github.com/MohamedRaslan/pyqatouch
cd pyqatouch
uv sync
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

Python 3.11 or newer. `uv sync` creates `.venv` with the dev and docs groups.

## Run what CI runs

```shell
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest -q
uv run mkdocs build --strict
```

All five run on Python 3.11, 3.12 and 3.13, plus a build of the wheel and the
sdist and a `twine check`. A green local run is a good predictor of a green
build.

## Tests never touch QA Touch

`tests/fake_server.py` speaks the API well enough for the client and the CLI and
records every request, so a test can assert on the method, the path, the query
string and the body:

```python
def test_projects_list(client, fake):
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])

    assert client.projects.get_list()[0].name == "Demo"
    assert fake.last("GET").param("page") is None
```

Tests marked `live` are the exception: they need a real subdomain and token and
are skipped unless you run them on purpose. Do not add one that writes to an
instance you do not own.

## Propose a change

1. Open an issue for anything larger than a fix, so the shape can be agreed
   before the code exists.
2. One pull request per change. A pull request that also reformats unrelated
   files is hard to review and hard to revert.
3. Add a test that fails without your change. If the change is to an endpoint,
   add the route to `tests/fake_server.py` and a test that asserts the request
   the client made.
4. If behaviour changes, update the page in `docs/` that describes it. The site
   is built with `--strict`, so a broken internal link fails the build.
5. Fill in the pull request template: what changed, why, and what proves it.

## Commit messages decide the version

The release workflow reads the commits since the last tag and works out the next
version from them, so the message is load-bearing, not decoration:

| the commit says | the bump |
| --- | --- |
| `fix:`, `perf:`, `refactor:`, `docs:`, `test:`, `ci:`, `chore:`, anything else | patch |
| `feat: ...` | minor |
| `feat!: ...`, `fix!: ...`, or a `BREAKING CHANGE:` footer | major |

The highest one wins across every commit since the last tag. Write
`type(scope): summary`. A commit that does not follow that form counts as a
patch and never as a minor or a major, and nothing infers a breaking change from
the size of a diff: if your change breaks the API, the message has to say so.

## What ships

The wheel and the sdist carry the client, the CLI and the docs. `pyqatouch/fake/`,
`pyqatouch/demo.py`, `examples/` and `integration/` stay in the repository: the
fake is what the suite runs against. `scripts/check_artifacts.py` fails the build
if the fake, the demo or the integration tests get into an artifact, so a change
that needs one of those modules at runtime belongs somewhere else.
