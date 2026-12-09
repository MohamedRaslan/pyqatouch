"""Following the meta block across pages."""

from __future__ import annotations

import typing

import pytest

from pyqatouch import QATouch
from pyqatouch.exceptions import QATouchValidationError
from tests.fake_server import FakeQATouch


def paged(pages: int, per_page: int = 2) -> typing.Any:
    def handler(request: typing.Any) -> tuple[int, typing.Any]:
        page = int(request.param("page") or 1)
        items = [
            {"case_key": f"P{page}C{index}", "title": f"page {page} case {index}"}
            for index in range(per_page)
        ]
        return 200, {
            "data": items,
            "meta": {
                "current_page": page,
                "last_page": pages,
                "per_page": per_page,
                "total": pages * per_page,
            },
        }

    return handler


def test_paginate_walks_every_page(client: QATouch, fake: FakeQATouch) -> None:
    fake.add_handler("GET", "/getAllTestCases/DEMO", paged(pages=3))

    pages = list(client.testcases.paginate("getAllTestCases/DEMO"))
    assert [page.current_page for page in pages] == [1, 2, 3]
    assert [len(page) for page in pages] == [2, 2, 2]
    assert pages[0].last_page == 3
    assert pages[-1].has_next is False


def test_iter_items_flattens_pages(client: QATouch, fake: FakeQATouch) -> None:
    fake.add_handler("GET", "/getAllTestCases/DEMO", paged(pages=3))
    keys = [case.key for case in client.testcases.iter_items("getAllTestCases/DEMO")]
    assert keys == ["P1C0", "P1C1", "P2C0", "P2C1", "P3C0", "P3C1"]


def test_collect_respects_max_pages(client: QATouch, fake: FakeQATouch) -> None:
    fake.add_handler("GET", "/getAllTestCases/DEMO", paged(pages=5))
    assert len(client.testcases.collect("getAllTestCases/DEMO", max_pages=2)) == 4
    assert len(fake.calls("GET")) == 2


def test_single_page_stops_immediately(client: QATouch, fake: FakeQATouch) -> None:
    fake.add_handler("GET", "/getAllTestCases/DEMO", paged(pages=1))
    assert len(list(client.testcases.paginate("getAllTestCases/DEMO"))) == 1
    assert len(fake.calls("GET")) == 1


def test_pagination_sends_the_page_number(client: QATouch, fake: FakeQATouch) -> None:
    fake.add_handler("GET", "/getAllTestCases/DEMO", paged(pages=2))
    list(client.testcases.paginate("getAllTestCases/DEMO"))
    assert [call.param("page") for call in fake.calls("GET")] == ["1", "2"]


def test_case_filters_are_mutually_exclusive(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError, match="not both"):
        client.testcases.get_list("DEMO", module_key="M1", requirement_key="R1")


def test_view_requires_mode(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError, match="view"):
        client.testcases.get_list("DEMO", view="count")


def test_mode_is_validated(client: QATouch) -> None:
    with pytest.raises(QATouchValidationError, match="mode"):
        client.testcases.get_list("DEMO", mode="sometimes")
