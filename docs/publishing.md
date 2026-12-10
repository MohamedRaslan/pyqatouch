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
