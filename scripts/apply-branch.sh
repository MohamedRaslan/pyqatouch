#!/usr/bin/env bash
# Put this release on a new branch of the pyqatouch repo.
#
#   ./scripts/apply-branch.sh /path/to/pyqatouch
#
# It checks out `wip`, creates `feat/uv-full-api-cli`, drops the pdm-era files,
# copies the new tree over, and stages everything. Nothing is committed or
# pushed: review `git status`, then commit and push.
set -euo pipefail

REPO=${1:-.}
SRC=$(cd "$(dirname "$0")/.." && pwd)
BRANCH=${2:-feat/uv-full-api-cli}

cd "$REPO"
git rev-parse --git-dir >/dev/null

git checkout wip
git checkout -b "$BRANCH"

git rm -q --ignore-unmatch pdm.lock tox.ini .coveragerc .github/scripts/tasks.sh

tar -C "$SRC" --exclude=.git --exclude=.venv --exclude=__pycache__ --exclude=dist \
    --exclude=.pytest_cache --exclude=.ruff_cache --exclude=.mypy_cache -cf - . \
  | tar -C "$REPO" -xf -

git add -A
echo
echo "On branch $BRANCH. Review with: git status && git diff --cached --stat"
echo "Then: git commit -m 'feat: uv build, full API client, CLI' && git push -u origin $BRANCH"
