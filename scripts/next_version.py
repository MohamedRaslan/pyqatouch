#!/usr/bin/env python3
"""Work out the next version from the commits since the last tag.

The rule is the one everybody already knows, applied without guessing:

* a commit with ``!`` after its type, or a ``BREAKING CHANGE:`` footer, is a
  major change;
* ``feat:`` is a minor change, because it adds something;
* anything else that is a real commit (``fix:``, ``perf:``, ``refactor:``,
  ``docs:``, ``chore:`` and the rest) is a patch;
* the highest of those wins across every commit since the last tag.

A commit that is not written in the conventional form is counted as a patch,
never as a minor or a major: the history has not said it is bigger, so this
script does not decide it is. Nothing since the last tag means nothing to
release, and that is an error rather than a silent no-op.

    ./scripts/next_version.py 0.2.0 --from-git          # commits since the last tag
    ./scripts/next_version.py 0.2.0 --message-file log  # one subject per line
"""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys

BREAKING_TYPES = re.compile(r"^[a-z]+(\([^)]*\))?!:", re.I)
CONVENTIONAL = re.compile(r"^(?P<type>[a-z]+)(\([^)]*\))?(?P<bang>!)?:", re.I)
RANK = {"patch": 1, "minor": 2, "major": 3}


def parse_version(text: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"\s*v?(\d+)\.(\d+)\.(\d+)\s*", text)
    if not match:
        raise SystemExit(f"not a version: {text!r}")
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def bump_kind(messages: list[str]) -> str:
    """The highest bump the messages justify, or an empty string for none."""
    highest = ""
    for raw in messages:
        message = raw.strip()
        if not message:
            continue
        kind = "patch"
        if BREAKING_TYPES.match(message) or has_breaking_footer(message):
            kind = "major"
        else:
            match = CONVENTIONAL.match(message)
            if match and match.group("type").lower() == "feat":
                kind = "minor"
        if not highest or RANK[kind] > RANK[highest]:
            highest = kind
    return highest


def has_breaking_footer(body: str) -> bool:
    return bool(re.search(r"^BREAKING[ -]CHANGE:", body, re.M | re.I))


def next_version(current: str, kind: str) -> str:
    major, minor, patch = parse_version(current)
    if kind == "major":
        return f"{major + 1}.0.0"
    if kind == "minor":
        return f"{major}.{minor + 1}.0"
    if kind == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise SystemExit("nothing to release: no commit since the last tag")


def messages_from_log(log: str) -> list[str]:
    """One message per commit from ``git log -z --format=%s%n%b`` output.

    Each message keeps the subject and the body, because a ``BREAKING CHANGE:``
    footer lives in the body and decides a major bump.

    ``-z`` matters: without it git separates records with a newline, so every
    record after the first starts with a blank line and its subject was lost.
    """
    return [chunk.strip("\n") for chunk in log.split("\x00") if chunk.strip()]


def messages_from_git() -> tuple[list[str], str]:
    tag = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0", "--match", "v*"],
        capture_output=True,
        text=True,
    )
    last = tag.stdout.strip() if tag.returncode == 0 else ""
    span = f"{last}..HEAD" if last else "HEAD"
    log = subprocess.run(
        ["git", "log", span, "-z", "--format=%s%n%b"], capture_output=True, text=True, check=True
    )
    return messages_from_log(log.stdout), last or "(no tag yet)"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("current", help="the version in pyproject.toml")
    parser.add_argument("--from-git", action="store_true", help="read the commits from git")
    parser.add_argument("--message-file", help="one commit subject per line instead")
    parser.add_argument(
        "--kind", action="store_true", help="only report the kind: patch, minor or major"
    )
    parser.add_argument(
        "--override",
        choices=["patch", "minor", "major"],
        help="bump by this much whatever the commits say; a deliberate hand on the lever",
    )
    args = parser.parse_args()

    if args.from_git:
        messages, last = messages_from_git()
        print(f"commits since {last}: {len(messages)}", file=sys.stderr)
    elif args.message_file:
        messages = pathlib.Path(args.message_file).read_text().splitlines()
    else:
        messages = [line for line in sys.stdin.read().splitlines() if line.strip()]

    if args.override:
        print(f"overridden to {args.override}", file=sys.stderr)
        print(next_version(args.current, args.override))
        return 0

    kind = bump_kind(messages)
    if args.kind:
        print(kind or "none")
        return 0
    version = next_version(args.current, kind)
    print(f"{kind} -> {version}", file=sys.stderr)
    print(version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
