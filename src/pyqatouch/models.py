"""Lossless containers for QA Touch payloads.

QA Touch answers with plain JSON objects whose key names vary between
endpoints (``project_key`` here, ``ProjectKey`` there). Rather than invent a
model per endpoint and silently drop the keys we did not think of, every
payload is wrapped in :class:`Record`, a ``dict`` that also allows attribute
access, plus a couple of helpers for pagination.
"""

from __future__ import annotations

import typing
from dataclasses import dataclass, field

ITEM_KEYS = (
    "data",
    "items",
    "results",
    "testcases",
    "test_cases",
    "cases",
    "testruns",
    "test_runs",
    "projects",
    "modules",
    "milestones",
    "releases",
    "defects",
    "requirements",
    "documents",
    "statuses",
    "users",
    "workspaces",
    "history",
    "steps",
    "records",
    "list",
)

COUNT_KEYS = ("count", "total", "total_count", "counts")

KEY_CANDIDATES = (
    "project_key",
    "key",
    "case_key",
    "testrun_key",
    "run_key",
    "result_key",
    "module_key",
    "milestone_key",
    "release_key",
    "defect_key",
    "requirement_key",
    "document_key",
    "workspace_key",
    "testplan_key",
    "user_key",
    "projectKey",
    "ProjectKey",
    "id",
    "ID",
)


class Record(dict):
    """A ``dict`` with attribute access and a few QA Touch conveniences."""

    def __getattr__(self, name: str) -> typing.Any:
        try:
            return self[name]
        except KeyError as exc:  # pragma: no cover - defensive
            raise AttributeError(name) from exc

    def pick(self, *keys: str, default: typing.Any = None) -> typing.Any:
        """First non-empty value among ``keys``."""
        for key in keys:
            value = self.get(key)
            if value not in (None, "", [], {}):
                return value
        return default

    @property
    def key(self) -> typing.Any:
        """Best-effort identifier, whatever the endpoint called it."""
        return self.pick(*KEY_CANDIDATES)

    @property
    def case_code(self) -> typing.Any:
        """The case code, which run results call ``code``."""
        return self.pick("case_code", "code", "TR", "tr")

    @property
    def name(self) -> typing.Any:
        return self.pick("name", "title", "case_title", "testrun", "module_name", "milestone")

    @property
    def title(self) -> typing.Any:
        return self.pick("title", "name", "case_title", "issue_summary", "summary")

    @property
    def status(self) -> typing.Any:
        return self.pick("status", "run_status", "case_status")

    def to_dict(self) -> dict[str, typing.Any]:
        return dict(self)


def as_record(payload: typing.Any) -> Record:
    """Wrap a mapping (or an empty payload) in a :class:`Record`."""
    if isinstance(payload, Record):
        return payload
    if isinstance(payload, dict):
        return Record(payload)
    return Record()


def unwrap_one(payload: typing.Any) -> Record:
    """The row inside an envelope such as ``{"success": true, "data": [{...}]}``.

    Several QA Touch endpoints wrap the row they just created in ``data``,
    while others answer with the row itself. This flattens both shapes so a
    caller always gets the record and can read ``testrun_key`` off it.
    """
    record = as_record(payload)
    for key in ("data", "items", "results"):
        value = record.get(key)
        if isinstance(value, dict):
            merged = dict(value)
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            merged = dict(value[0])
        else:
            continue
        for meta in ("success", "message"):
            if meta in record and meta not in merged:
                merged[meta] = record[meta]
        return Record(merged)
    return record


def as_records(items: typing.Iterable[typing.Any]) -> list[Record]:
    return [as_record(item) for item in items]


def extract_items(payload: typing.Any) -> list[typing.Any]:
    """Find the list of items inside whatever envelope the endpoint used."""
    if payload is None:
        return []
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ITEM_KEYS:
            value = payload.get(key)
            if isinstance(value, list):
                return value
        lists = [value for value in payload.values() if isinstance(value, list)]
        if lists:
            return max(lists, key=len)
    return []


def extract_meta(payload: typing.Any) -> dict[str, typing.Any]:
    """The ``meta``/``link`` block of a paginated response, if present."""
    if not isinstance(payload, dict):
        return {}
    meta = payload.get("meta")
    if isinstance(meta, dict):
        return dict(meta)
    link = payload.get("link")
    if isinstance(link, dict):
        return dict(link)
    return {}


def extract_count(payload: typing.Any) -> int:
    """Read a count from ``3``, ``{"count": 3}``, ``{"total": 3}`` and friends."""
    if isinstance(payload, bool):  # bool is an int subclass; not a count
        return 0
    if isinstance(payload, int):
        return payload
    if isinstance(payload, str):
        try:
            return int(payload.strip())
        except ValueError:
            return 0
    if isinstance(payload, dict):
        for key in COUNT_KEYS:
            value = payload.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                return value
            if isinstance(value, str) and value.strip().isdigit():
                return int(value)
        nested = extract_items(payload)
        if nested:
            return len(nested)
    return 0


@dataclass
class Page:
    """One page of a paginated QA Touch endpoint."""

    items: list[Record] = field(default_factory=list)
    current_page: int = 1
    last_page: int = 1
    per_page: int = 0
    total: int = 0
    raw: typing.Any = None

    @property
    def has_next(self) -> bool:
        return self.current_page < self.last_page

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self) -> typing.Iterator[Record]:
        return iter(self.items)


def to_page(payload: typing.Any, requested_page: int = 1) -> Page:
    """Build a :class:`Page` from a payload and its ``meta`` block."""
    meta = extract_meta(payload)
    items = as_records(extract_items(payload))

    def _int(*keys: str, default: int) -> int:
        for key in keys:
            value = meta.get(key)
            if value is None:
                continue
            try:
                return int(value)
            except (TypeError, ValueError):
                continue
        return default

    current = _int("current_page", "page", default=requested_page)
    last = _int("last_page", "total_pages", "pages", default=current)
    per_page = _int("per_page", "limit", default=len(items))
    total = _int("total", "total_count", default=len(items))
    return Page(
        items=items,
        current_page=current,
        last_page=max(last, current),
        per_page=per_page,
        total=total,
        raw=payload,
    )
