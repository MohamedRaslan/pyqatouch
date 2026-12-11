"""The version bump, decided from the commits and nothing else."""

from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys

import pytest

SPEC = importlib.util.spec_from_file_location(
    "next_version", pathlib.Path(__file__).resolve().parents[1] / "scripts" / "next_version.py"
)
assert SPEC and SPEC.loader
next_version = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(next_version)


@pytest.mark.parametrize(
    "messages, expected",
    [
        (["fix: tidy a thing"], "patch"),
        (["chore: bump a dep"], "patch"),
        (["docs: explain the thing"], "patch"),
        (["feat: add a thing", "fix: tidy"], "minor"),
        (["feat: add a thing", "feat!: replace the thing"], "major"),
        (["refactor: x\n\nBREAKING CHANGE: the API moved"], "major"),
        (["fix(core)!: change the signature"], "major"),
        (["a plain commit with no type"], "patch"),
        ([], ""),
    ],
)
def test_the_highest_kind_wins(messages: list[str], expected: str) -> None:
    assert next_version.bump_kind(messages) == expected


def test_a_breaking_change_is_never_inferred() -> None:
    """Only ! or a BREAKING CHANGE footer makes a major; nothing else does."""
    assert next_version.bump_kind(["feat: something big and scary"]) == "minor"
    assert next_version.bump_kind(["fix: a rewrite of everything"]) == "patch"


@pytest.mark.parametrize(
    "current, kind, expected",
    [
        ("0.2.0", "patch", "0.2.1"),
        ("0.2.0", "minor", "0.3.0"),
        ("0.2.0", "major", "1.0.0"),
        ("1.9.9", "minor", "1.10.0"),
    ],
)
def test_the_version_moves_one_part(current: str, kind: str, expected: str) -> None:
    assert next_version.next_version(current, kind) == expected


def test_nothing_to_release_is_an_error() -> None:
    with pytest.raises(SystemExit):
        next_version.next_version("0.2.0", "")


def test_a_hand_override_wins_without_reading_the_commits() -> None:
    """The lever is there for a person, and it is explicit, not inferred."""
    assert next_version.bump_kind(["fix: small"]) == "patch"
    assert next_version.next_version("0.2.0", "major") == "1.0.0"


def test_every_commit_is_read() -> None:
    """git separates -z records with NUL. Without -z every record after the
    first starts on a blank line and was skipped as an empty message."""
    log = "feat: one\nbody line\n\x00fix: two\n\x00docs: three\n"
    messages = next_version.messages_from_log(log)
    assert [message.splitlines()[0] for message in messages] == [
        "feat: one",
        "fix: two",
        "docs: three",
    ]
    assert next_version.bump_kind(messages) == "minor"


def test_a_breaking_footer_in_any_commit_counts() -> None:
    log = "fix: one\n\nBREAKING CHANGE: the signature moved\n\x00fix: two\n"
    messages = next_version.messages_from_log(log)
    assert next_version.bump_kind(messages) == "major"
    assert next_version.next_version("0.2.0", "major") == "1.0.0"


def test_a_feat_inside_a_body_is_not_a_feat() -> None:
    log = "fix: one\nthis also mentions feat: something in the body\n"
    assert next_version.bump_kind(next_version.messages_from_log(log)) == "patch"


def test_the_kind_flag_reports_the_kind(tmp_path: pathlib.Path) -> None:
    messages = tmp_path / "log"
    messages.write_text("feat: add a thing\nfix: tidy\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SPEC.origin), "0.2.0", "--message-file", str(messages), "--kind"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "minor"


def test_a_feat_anywhere_in_the_log_is_a_minor(tmp_path: pathlib.Path) -> None:
    messages = tmp_path / "log"
    messages.write_text("fix: tidy\nfeat: add a thing\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SPEC.origin), "0.2.0", "--message-file", str(messages)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.3.0"
