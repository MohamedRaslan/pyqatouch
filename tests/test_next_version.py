"""The version bump, decided from the commits and nothing else."""

from __future__ import annotations

import importlib.util
import pathlib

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
