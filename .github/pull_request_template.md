## What changed

## Why

## What proves it

- [ ] `uv run pytest -q`
- [ ] `uv run ruff check .` and `uv run ruff format --check .`
- [ ] `uv run mypy src`
- [ ] `uv run mkdocs build --strict` (if a page changed)
- [ ] a test that fails without this change

If this changes behaviour, say what a user would notice, and whether the commit
message says so: `feat:` for new behaviour, `feat!:` or a `BREAKING CHANGE:`
footer for a break. The release version is read from those messages.
