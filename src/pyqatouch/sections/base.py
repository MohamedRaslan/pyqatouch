"""Shared plumbing for every section: requests, parsing, pagination."""

from __future__ import annotations

import typing

from pyqatouch.models import (
    Page,
    Record,
    as_record,
    as_records,
    extract_count,
    extract_items,
    to_page,
)


class BaseSection:
    """Base class for the per-area helpers hanging off :class:`pyqatouch.QATouch`."""

    #: Human readable name, used in log lines.
    name: typing.ClassVar[str] = "section"

    def __init__(self, qatouch: typing.Any) -> None:
        self._qatouch = qatouch
        self.logger = qatouch.logger

    # -- transport ------------------------------------------------------
    def _request(self, method: str, path: str, **kwargs: typing.Any) -> typing.Any:
        return self._qatouch.request(method, path, **kwargs)

    def _get(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
    ) -> typing.Any:
        return self._request("GET", path, params=params)

    def _post(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
        files: typing.Any = None,
        data: typing.Any = None,
        json: typing.Any = None,
    ) -> typing.Any:
        return self._request("POST", path, params=params, files=files, data=data, json=json)

    def _patch(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
        json: typing.Any = None,
    ) -> typing.Any:
        return self._request("PATCH", path, params=params, json=json)

    # -- parsing --------------------------------------------------------
    def _list(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
    ) -> list[Record]:
        return as_records(extract_items(self._get(path, params)))

    def _one(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
    ) -> Record:
        return as_record(self._get(path, params))

    def _count(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
    ) -> int:
        return extract_count(self._get(path, params))

    def _post_one(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
        files: typing.Any = None,
        data: typing.Any = None,
    ) -> Record:
        """POST and return the payload as a :class:`Record`."""
        return as_record(self._post(path, params=params, files=files, data=data))

    def _patch_one(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
        json: typing.Any = None,
    ) -> Record:
        """PATCH and return the payload as a :class:`Record`."""
        return as_record(self._patch(path, params=params, json=json))

    # -- pagination -----------------------------------------------------
    def paginate(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
        *,
        page_param: str = "page",
        max_pages: int | None = None,
    ) -> typing.Iterator[Page]:
        """Yield pages until the API says there are no more.

        QA Touch paginates anything that returns more than 50 rows and reports
        the shape in a ``meta`` block, so we follow ``last_page`` rather than
        guessing a page count.
        """
        page_number = 1
        while True:
            query = dict(params or {})
            query[page_param] = page_number
            payload = self._get(path, query)
            page = to_page(payload, page_number)
            self.logger.debug(
                "%s page %s/%s (%s items)",
                self.name,
                page.current_page,
                page.last_page,
                len(page),
            )
            yield page
            if not page.has_next:
                return
            if max_pages is not None and page_number >= max_pages:
                return
            page_number += 1

    def iter_items(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
        *,
        max_pages: int | None = None,
    ) -> typing.Iterator[Record]:
        """Yield every item across every page."""
        for page in self.paginate(path, params, max_pages=max_pages):
            yield from page.items

    def collect(
        self,
        path: str,
        params: typing.Mapping[str, typing.Any] | None = None,
        *,
        max_pages: int | None = None,
    ) -> list[Record]:
        """Every item across every page, as one list."""
        return list(self.iter_items(path, params, max_pages=max_pages))
