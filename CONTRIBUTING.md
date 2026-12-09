# Contributing

Thanks for taking the time to contribute.

## Set up

```shell
git clone https://github.com/MohamedRaslan/pyqatouch
cd pyqatouch
uv sync
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

## Before you open a pull request

```shell
uv run ruff check .
uv run ruff format .
uv run mypy src
uv run pytest --cov=pyqatouch --cov-report=term-missing
```

All four run in CI on Python 3.9 through 3.13, so a green local run is a good
predictor of a green build.

## Tests

The suite is offline by default. `tests/fake_server.py` starts a small HTTP
server that speaks the QA Touch API and records what it receives, so a test can
assert on the exact method, path, query string and body a section produced.

If you are adding an endpoint:

1. add the method to the right section in `src/pyqatouch/sections/`;
2. add a route to `tests/fake_server.py`;
3. add a test in `tests/` that asserts the request the client made;
4. add the CLI command if the endpoint is useful from a terminal;
5. update the table in `README.md`.

## Commit messages

Commits feed `CHANGELOG.md` through git-changelog, so write them as
`type(scope): summary` where type is one of `feat`, `fix`, `docs`, `test`,
`refactor`, `build`, `ci` or `chore`.
