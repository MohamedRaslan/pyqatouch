# Publishing

The package is ready to go to PyPI; nothing is published yet.

## One-time setup

1. Create the project on [PyPI](https://pypi.org/) (or let the first trusted
   publish create it) and on [TestPyPI](https://test.pypi.org/) if you want a
   dry run.
2. On PyPI: **Your projects -> Publishing -> Add a new pending publisher** with

   | field | value |
   | --- | --- |
   | owner | `MohamedRaslan` |
   | repository | `pyqatouch` |
   | workflow | `publish.yml` |
   | environment | `pypi` |

   That is trusted publishing: no API token is stored anywhere.
3. In the GitHub repo, create the `pypi` environment (Settings ->
   Environments), and optionally require a reviewer on it.

## What decides the version

Nobody edits the version by hand. The release workflow reads the commits since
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
publishing the same version again.

`scripts/next_version.py` does that and has its own tests; `uv run pytest
tests/test_next_version.py` runs them. The workflow's `bump` input is `auto` by
default and the other three choices are a deliberate hand on the lever.

## Cutting a release

```shell
# 1. bump the version in both places
$EDITOR src/pyqatouch/_version.py     # __version__ = "0.2.0"
$EDITOR pyproject.toml                # version = "0.2.0"

# 2. refresh the changelog from the commits (git-changelog is a pre-commit hook)
uv run git-changelog --style keepachangelog -o CHANGELOG.md

# 3. prove it builds and the metadata is valid
uv build
uvx twine check dist/*

# 4. tag and push
git commit -am "chore: release 0.2.0"
git tag -a v0.2.0 -m "v0.2.0"
git push origin main --tags
```

The tag starts `.github/workflows/publish.yml`, which builds the sdist and the
wheel, runs `twine check`, and uploads to PyPI through the `pypi` environment.
A `workflow_dispatch` run with `repository: testpypi` publishes to TestPyPI
instead.

## What is in the box

| artifact | contents |
| --- | --- |
| sdist | `src/pyqatouch`, `tests`, `README.md`, `CHANGELOG.md`, `LICENSE` |
| wheel | the `pyqatouch` package, `py.typed` included |

Both are produced by hatchling; the version in `pyproject.toml` and the one in
`src/pyqatouch/_version.py` must match, and the publish workflow checks the tag
against them before it uploads.

## Docs

`.github/workflows/docs.yml` builds this site with MkDocs Material on every push
to `main` and on every pull request that touches the docs, so a broken page
fails the build instead of the publish. Deploying to GitHub Pages is a separate
step: set **Settings -> Pages -> Build and deployment -> Source** to *GitHub
Actions*, then add a repository variable `DEPLOY_DOCS` set to `true` (Settings
-> Secrets and variables -> Actions -> Variables). Until both are in place the
workflow builds and stops, green, and publishes nothing.

!!! note "Private repositories"
    GitHub Pages and branch protection are paid features for private repos on a
    Free plan. Both workflows are written and waiting; they start working when
    the repository is public (or the account moves to Pro).
