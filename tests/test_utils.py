"""Small helpers: chunking, domain normalisation, logging, attachments."""

from __future__ import annotations

import logging
import os

import pytest

from pyqatouch import utils


def test_chunked_splits_evenly() -> None:
    assert list(utils.chunked([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]
    assert list(utils.chunked([], 3)) == []
    with pytest.raises(ValueError):
        list(utils.chunked([1], 0))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("acme", "acme"),
        ("acme.qatouch.com", "acme"),
        ("https://acme.qatouch.com/", "acme"),
        ("http://acme.qatouch.com/api", "acme"),
        ("  acme  ", "acme"),
    ],
)
def test_normalize_domain(raw: str, expected: str) -> None:
    assert utils.normalize_domain(raw) == expected


def test_normalize_base_url_adds_trailing_slash() -> None:
    assert utils.normalize_base_url(None) == utils.QATOUCH_API_END_POINT
    assert utils.normalize_base_url("https://api.example.com/api/v1").endswith("/api/v1/")
    assert utils.QATOUCH_API_END_POINT.endswith("/")


def test_clean_params_drops_none() -> None:
    assert utils.clean_params({"a": 1, "b": None}) == {"a": 1}
    assert utils.clean_params(None) == {}


def test_redact_keeps_only_the_edges() -> None:
    assert utils.redact("abcdefghijkl") == "abcd...ijkl"
    assert utils.redact("short") == "*****"
    assert utils.redact(None) == "<unset>"


def test_configure_logging_replaces_the_null_handler() -> None:
    logger = utils.configure_logging(level="DEBUG", log_format="%(message)s")
    assert logger.level == logging.DEBUG
    assert logger.handlers
    assert not any(isinstance(handler, logging.NullHandler) for handler in logger.handlers)
    assert logger.propagate is False


def test_open_files_returns_multipart_parts(tmp_path: object) -> None:
    path = os.path.join(str(tmp_path), "evidence.txt")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("hello")

    with utils.open_files([path]) as files:
        assert len(files) == 1
        field, (name, handle, mime) = files[0]
        assert field == "file[]"
        assert name == "evidence.txt"
        assert mime.startswith("text/plain")
        assert handle.read() == b"hello"

    assert handle.closed is True


def test_guess_mime_type_falls_back() -> None:
    assert utils.guess_mime_type("thing.unknownext") == "application/octet-stream"
