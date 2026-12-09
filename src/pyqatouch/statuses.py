"""QA Touch run-result statuses, by name and by numeric id.

QA Touch has two ways of naming a status:

* the string form used by the ``PATCH`` endpoints, e.g. ``passed``,
  ``not-applicable``;
* the numeric id used by the bulk endpoints, where the ids are
  ``1=Passed 2=Untested 3=Blocked 4=Retest 5=Failed 6=Not Applicable
  7=In Progress``.

The numeric ids above are the QA Touch defaults and are used as a fallback.
Because a domain can rename or reorder its statuses, :class:`StatusResolver`
prefers the live list from ``GET /testRuns/getAvailableStatuses`` and only
falls back to the defaults when that call is unavailable.
"""

from __future__ import annotations

import typing

from pyqatouch.exceptions import QATouchValidationError
from pyqatouch.models import Record, as_records

#: Numeric ids used by the bulk-update endpoints.
STATUS_IDS: dict[str, int] = {
    "passed": 1,
    "untested": 2,
    "blocked": 3,
    "retest": 4,
    "failed": 5,
    "not applicable": 6,
    "in progress": 7,
}

#: String values accepted by ``PATCH /testRunResults/status``.
STATUS_SLUGS: dict[str, str] = {
    "passed": "passed",
    "untested": "untested",
    "blocked": "blocked",
    "retest": "retest",
    "failed": "failed",
    "not applicable": "not-applicable",
    "not-applicable": "not-applicable",
    "in progress": "in-progress",
    "in-progress": "in-progress",
}

_ALIASES = {
    "pass": "passed",
    "success": "passed",
    "ok": "passed",
    "fail": "failed",
    "failure": "failed",
    "error": "failed",
    "skip": "blocked",
    "skipped": "blocked",
    "block": "blocked",
    "na": "not applicable",
    "n/a": "not applicable",
    "not_applicable": "not applicable",
    "in_progress": "in progress",
    "inprogress": "in progress",
}


def canonical_name(status: str | int) -> str:
    """Normalise ``Passed``/``passed``/``pass``/``1`` to ``passed``.

    Raises:
        QATouchValidationError: when the value is not a known status.
    """
    if isinstance(status, bool):
        raise QATouchValidationError(f"{status!r} is not a QA Touch status")
    if isinstance(status, int):
        for name, status_id in STATUS_IDS.items():
            if status_id == status:
                return name
        raise QATouchValidationError(
            f"{status} is not a known QA Touch status id "
            f"(expected one of {sorted(STATUS_IDS.values())})"
        )
    cleaned = " ".join(str(status).replace("_", " ").replace("-", " ").split()).lower()
    cleaned = _ALIASES.get(cleaned, cleaned)
    if cleaned in STATUS_IDS:
        return cleaned
    raise QATouchValidationError(
        f"{status!r} is not a known QA Touch status "
        f"(expected one of {sorted(STATUS_IDS)} or their ids)"
    )


def status_id(status: str | int) -> int:
    """Numeric id for a status, using the QA Touch defaults."""
    return STATUS_IDS[canonical_name(status)]


def status_slug(status: str | int) -> str:
    """String form accepted by the ``PATCH`` endpoints."""
    return STATUS_SLUGS[canonical_name(status)]


class StatusResolver:
    """Resolve status names to the ids this domain actually uses."""

    def __init__(self, fetch: typing.Callable[[], typing.Any]) -> None:
        self._fetch = fetch
        self._cache: dict[str, int] | None = None

    def clear(self) -> None:
        self._cache = None

    def as_mapping(self, refresh: bool = False) -> dict[str, int]:
        if self._cache is not None and not refresh:
            return dict(self._cache)

        mapping: dict[str, int] = {}
        try:
            for record in as_records(_iter_records(self._fetch())):
                name = record.pick("status", "name", "title", "status_name")
                identifier = record.pick("id", "status_id", "key", "statusId")
                if name is None or identifier is None:
                    continue
                try:
                    mapping[canonical_name(str(name))] = int(identifier)
                except (QATouchValidationError, TypeError, ValueError):
                    continue
        except Exception:
            mapping = {}

        if not mapping:
            mapping = dict(STATUS_IDS)
        self._cache = mapping
        return dict(mapping)

    def resolve(self, status: str | int) -> int:
        """Numeric id for ``status``, preferring the domain's own mapping."""
        name = canonical_name(status)
        mapping = self.as_mapping()
        if name in mapping:
            return mapping[name]
        return STATUS_IDS[name]


def _iter_records(payload: typing.Any) -> typing.Iterable[typing.Any]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, Record):
        payload = dict(payload)
    if isinstance(payload, dict):
        for key in ("statuses", "data", "status", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                return value
    return []
