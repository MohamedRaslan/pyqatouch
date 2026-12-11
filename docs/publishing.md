# Publishing

The package is ready to go to PyPI; nothing is published yet.

## One-time setup

Two things, both on his side, both once.

1. **The environment with the reviewers.** Settings -> Environments -> New
   environment, named `release-approval`, then tick **Required reviewers** and
   add yourself. This is what makes the approval stage real: the release
   workflow stops before it bumps anything and waits for a person.
2. **The trusted publisher.** On PyPI, Your projects -> Publishing -> Add a new
   pending publisher:

   | field | value |
   | --- | --- |
   | owner | `MohamedRaslan` |
   | repository | `pyqatouch` |
   | workflow | `release.yml` |
   | environment | `pypi` |

   The workflow name matters: trusted publishing binds the OIDC claim to the
   file that does the upload, so a pending publisher naming any other file will
   not authorise `release.yml` and the upload is refused.

No API token is stored anywhere, and no token appears on a command line.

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

Dispatch `.github/workflows/release.yml` from the Actions tab on `main`, with a
bump (`patch`, `minor` or `major`) and the word `PUBLISH`. Then:

1. **Gate.** Install, ruff, mypy, the whole test suite, `uv build`, `twine
   check`, and a check that the version is not already on PyPI. A failure here
   means the approval job never becomes available.
2. **Approve.** The run waits on the `release-approval` environment until one of
   its reviewers approves. Nothing has changed in the repository at this point.
3. **Publish.** Bump the version in `pyproject.toml` and `_version.py`, build,
   and upload to PyPI with trusted publishing over OIDC. Only then does it tag
   `v<version>` and push the tag: the order is PyPI, then the tag, then the
   GitHub Release, so a Release never announces a version nobody can install.
   Only the tag is pushed, because `main` requires a pull request; the release
   commit stays with the tag it is tagged on, and the next release reads its
   starting version from the highest `v` tag.
4. **Release.** A GitHub Release for `v<version>`: the version as its title, the
   body is that version's section of `CHANGELOG.md`, the wheel and the sdist are
   attached, and it is marked latest. Running it again for the same version
   updates the Release instead of failing, and if the upload to PyPI failed the
   step never runs.

The tag is pushed with `GITHUB_TOKEN` and no workflow runs on tags, so the same
version cannot be uploaded twice.

## Rehearsing on TestPyPI

Before a real release, the same artifacts can go to TestPyPI: build with
`uv build`, then

```shell
uv publish --publish-url https://test.pypi.org/legacy/ --check-url https://test.pypi.org/simple/ dist/*
```

with `UV_PUBLISH_TOKEN` set from a TestPyPI API token. Install the result with
`--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/`,
because the dependencies are on PyPI, not on TestPyPI. A version number is spent
once it is uploaded: re-uploading means bumping the patch, never retrying.

## What is in the box

| artifact | contents |
| --- | --- |
| sdist | `src/pyqatouch`, `tests`, `README.md`, `CHANGELOG.md`, `LICENSE` |
| wheel | the `pyqatouch` package, `py.typed` included |

Both are produced by hatchling; the version in `pyproject.toml` and the one in
`src/pyqatouch/_version.py` must match, and the release workflow keeps them in
step when it bumps.

