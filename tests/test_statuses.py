"""Status names, slugs and the live id mapping."""

from __future__ import annotations

import typing

import pytest

from pyqatouch import QATouch
from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.statuses import (
    STATUS_IDS,
    StatusResolver,
    canonical_name,
    status_id,
    status_slug,
)
from tests.fake_server import FakeQATouch


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Passed", "passed"),
        ("passed", "passed"),
        ("pass", "passed"),
        ("FAILED", "failed"),
        ("failure", "failed"),
        ("error", "failed"),
        ("skipped", "blocked"),
        ("not-applicable", "not applicable"),
        ("in_progress", "in progress"),
        ("retest", "retest"),
        ("untested", "untested"),
        (1, "passed"),
        (5, "failed"),
    ],
)
def test_canonical_name(raw: typing.Any, expected: str) -> None:
    assert canonical_name(raw) == expected


@pytest.mark.parametrize("raw", ["exploded", 99, True, None])
def test_canonical_name_rejects_unknown_values(raw: typing.Any) -> None:
    with pytest.raises(QATouchValidationError):
        canonical_name(raw)


def test_ids_and_slugs() -> None:
    assert status_id("passed") == 1
    assert status_id("failed") == 5
    assert status_slug("not applicable") == "not-applicable"
    assert status_slug("in progress") == "in-progress"
    assert STATUS_IDS["blocked"] == 3


def test_resolver_prefers_the_domain_mapping() -> None:
    def fetch() -> list[dict[str, typing.Any]]:
        return [
            {"id": 11, "status": "Passed"},
            {"id": 12, "status": "Failed"},
        ]

    resolver = StatusResolver(fetch)
    assert resolver.resolve("passed") == 11
    assert resolver.resolve("failed") == 12
    assert resolver.as_mapping()["passed"] == 11


def test_resolver_falls_back_to_defaults_when_the_call_fails() -> None:
    def fetch() -> typing.Any:
        raise RuntimeError("network down")

    resolver = StatusResolver(fetch)
    assert resolver.resolve("passed") == 1
    assert resolver.as_mapping()["failed"] == 5


def test_resolver_ignores_records_it_cannot_read() -> None:
    resolver = StatusResolver(
        lambda: [{"id": "abc", "status": "Weird"}, {"id": 4, "status": "Retest"}]
    )
    assert resolver.as_mapping() == {"retest": 4}


def test_client_exposes_a_resolver(client: QATouch, fake: FakeQATouch) -> None:
    fake.add("GET", "/testRuns/getAvailableStatuses", [{"id": 21, "status": "Passed"}])
    assert client.statuses.resolve("passed") == 21
