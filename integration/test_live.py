"""Tests that talk to a real QA Touch domain.

They are skipped unless ``QATOUCH_DOMAIN`` and ``QATOUCH_API_TOKEN`` are set:

    QATOUCH_DOMAIN=acme QATOUCH_API_TOKEN=... uv run pytest -m live integration
"""

from __future__ import annotations

import os
import typing

import pytest

from pyqatouch import QATouch

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def qatouch() -> typing.Iterator[QATouch]:
    domain = os.environ.get("QATOUCH_DOMAIN", "")
    token = os.environ.get("QATOUCH_API_TOKEN", "")
    if not domain or not token:
        pytest.skip("needs QATOUCH_DOMAIN and QATOUCH_API_TOKEN")
    with QATouch(domain=domain, api_token=token, max_retries=1) as client:
        yield client


def test_projects_are_readable(qatouch: QATouch) -> None:
    assert isinstance(qatouch.projects.get_list(), list)


def test_statuses_have_ids(qatouch: QATouch) -> None:
    statuses = qatouch.testruns.get_statuses()
    assert statuses, "the domain should expose at least one run status"
    assert qatouch.statuses.resolve("passed") >= 1


def test_first_project_reads_back(qatouch: QATouch) -> None:
    projects = qatouch.projects.get_list()
    if not projects:
        pytest.skip("no project in this domain")
    key = projects[0].key
    assert qatouch.projects.get(key).key == key
