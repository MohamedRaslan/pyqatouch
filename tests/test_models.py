"""The parsing helpers that every section relies on."""

from __future__ import annotations

import pytest

from pyqatouch.models import (
    Record,
    as_record,
    as_records,
    extract_count,
    extract_items,
    extract_meta,
    to_page,
)


def test_record_allows_attribute_access() -> None:
    record = Record({"project_key": "DEMO", "name": "Demo"})
    assert record.project_key == "DEMO"
    assert record.name == "Demo"
    assert record["name"] == "Demo"
    with pytest.raises(AttributeError):
        record.missing


def test_record_pick_skips_empty_values() -> None:
    record = Record({"a": "", "b": None, "c": "value"})
    assert record.pick("a", "b", "c") == "value"
    assert record.pick("a", default="fallback") == "fallback"


def test_record_convenience_properties() -> None:
    assert Record({"project_key": "P1"}).key == "P1"
    assert Record({"id": 7}).key == 7
    assert Record({"title": "Case title"}).name == "Case title"
    assert Record({"issue_summary": "Broken"}).title == "Broken"
    assert Record({"run_status": "Passed"}).status == "Passed"


@pytest.mark.parametrize(
    "payload",
    [
        [{"a": 1}],
        {"data": [{"a": 1}]},
        {"projects": [{"a": 1}]},
        {"something_else": [{"a": 1}]},
    ],
)
def test_extract_items_handles_every_envelope(payload: object) -> None:
    assert extract_items(payload) == [{"a": 1}]


def test_extract_items_on_empty_payloads() -> None:
    assert extract_items(None) == []
    assert extract_items({"message": "ok"}) == []


def test_extract_count_variants() -> None:
    assert extract_count(3) == 3
    assert extract_count("12") == 12
    assert extract_count({"count": 4}) == 4
    assert extract_count({"total": "9"}) == 9
    assert extract_count({"data": [1, 2, 3]}) == 3
    assert extract_count(True) == 0
    assert extract_count(object()) == 0


def test_extract_meta_prefers_meta_over_link() -> None:
    payload = {"meta": {"current_page": 2}, "link": {"next": "x"}}
    assert extract_meta(payload) == {"current_page": 2}
    assert extract_meta({"link": {"next": "x"}}) == {"next": "x"}
    assert extract_meta([1, 2]) == {}


def test_to_page_reads_meta() -> None:
    payload = {
        "data": [{"key": "A"}, {"key": "B"}],
        "meta": {"current_page": 1, "last_page": 3, "per_page": 2, "total": 6},
    }
    page = to_page(payload)
    assert len(page) == 2
    assert page.current_page == 1
    assert page.last_page == 3
    assert page.per_page == 2
    assert page.total == 6
    assert page.has_next is True
    assert [item.key for item in page] == ["A", "B"]


def test_to_page_without_meta_is_a_single_page() -> None:
    page = to_page([{"key": "A"}])
    assert page.current_page == 1
    assert page.last_page == 1
    assert page.has_next is False


def test_as_record_and_as_records() -> None:
    assert as_record({"a": 1}).a == 1
    assert as_record(None) == {}
    assert as_record("text") == {}
    assert [record.a for record in as_records([{"a": 1}, {"a": 2}])] == [1, 2]


def test_record_to_dict_is_a_plain_copy() -> None:
    record = Record({"a": 1})
    copy = record.to_dict()
    copy["a"] = 2
    assert record.a == 1
