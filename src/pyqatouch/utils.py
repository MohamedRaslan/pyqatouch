"""Small helpers shared across the package: constants, logging, parsing, chunking."""

from __future__ import annotations

import contextlib
import logging
import os
import typing

QATOUCH_API_END_POINT = "https://api.qatouch.com/api/v1/"

#: Environment variables read by :class:`pyqatouch.config.Settings` and the CLI.
ENV_DOMAIN = "QATOUCH_DOMAIN"
ENV_API_TOKEN = "QATOUCH_API_TOKEN"
ENV_BASE_URL = "QATOUCH_BASE_URL"
ENV_RATE_LIMIT = "QATOUCH_RATE_LIMIT"
ENV_PROFILE = "QATOUCH_PROFILE"

ENV_ENABLE_LOGGING = "PYQATOUCH_ENABLE_LOGGING"
ENV_LOG_LEVEL = "PYQATOUCH_LOG_LEVEL"
ENV_LOG_FORMAT = "PYQATOUCH_LOG_FORMAT"
ENV_INCLUDE_EXTERNAL_LOGS = "PYQATOUCH_INCLUDE_EXTERNAL_LOGS"

DEFAULT_LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
DEFAULT_RATE_LIMIT = 50

pyqatouch_logger: logging.Logger = logging.getLogger("pyqatouch")
pyqatouch_logger.addHandler(logging.NullHandler())


def _env_flag(name: str, default: bool = False) -> bool:
    """Read a boolean-ish environment variable."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def configure_logging(
    level: str | None = None,
    log_format: str | None = None,
    include_external: bool | None = None,
) -> logging.Logger:
    """Attach a stream handler to the ``pyqatouch`` logger.

    The defaults come from the environment so a CLI run can be turned verbose
    without touching code: ``PYQATOUCH_ENABLE_LOGGING=true``,
    ``PYQATOUCH_LOG_LEVEL=DEBUG`` and ``PYQATOUCH_INCLUDE_EXTERNAL_LOGS=true``.
    """
    resolved_level = (level or os.environ.get(ENV_LOG_LEVEL) or "INFO").upper()
    resolved_format = log_format or os.environ.get(ENV_LOG_FORMAT) or DEFAULT_LOG_FORMAT
    if include_external is None:
        include_external = _env_flag(ENV_INCLUDE_EXTERNAL_LOGS)

    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(resolved_format))

    for existing in list(pyqatouch_logger.handlers):
        if isinstance(existing, logging.NullHandler):
            pyqatouch_logger.removeHandler(existing)

    pyqatouch_logger.addHandler(handler)
    pyqatouch_logger.setLevel(resolved_level)
    pyqatouch_logger.propagate = False

    if include_external:
        logging.basicConfig(level=resolved_level, format=resolved_format)
        for noisy in ("httpx", "httpcore"):
            logging.getLogger(noisy).setLevel(resolved_level)

    return pyqatouch_logger


def enable_logging_from_environment() -> bool:
    """Turn logging on when ``PYQATOUCH_ENABLE_LOGGING`` is true, once.

    Returns whether logging is now on. Calling it again, or after
    :func:`configure_logging`, does not stack a second handler.
    """
    if not _env_flag(ENV_ENABLE_LOGGING):
        return False
    if not any(not isinstance(h, logging.NullHandler) for h in pyqatouch_logger.handlers):
        configure_logging()
    return True


def normalize_domain(domain: str) -> str:
    """Accept ``acme``, ``acme.qatouch.com`` or ``https://acme.qatouch.com/``."""
    cleaned = domain.strip()
    for prefix in ("https://", "http://"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :]
    cleaned = cleaned.split("/", 1)[0]
    if cleaned.lower().endswith(".qatouch.com"):
        cleaned = cleaned[: -len(".qatouch.com")]
    return cleaned


def normalize_base_url(base_url: str | None) -> str:
    """QA Touch base URL, always with the trailing slash httpx needs."""
    resolved = (base_url or QATOUCH_API_END_POINT).strip()
    if not resolved.endswith("/"):
        resolved += "/"
    return resolved


def clean_params(params: typing.Mapping[str, typing.Any] | None) -> dict[str, typing.Any]:
    """Drop ``None`` values so they never reach the query string."""
    if not params:
        return {}
    return {key: value for key, value in params.items() if value is not None}


def chunked(items: typing.Iterable[typing.Any], size: int) -> typing.Iterator[list[typing.Any]]:
    """Yield lists of at most ``size`` items."""
    if size < 1:
        raise ValueError("size must be at least 1")
    batch: list[typing.Any] = []
    for item in items:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


def redact(token: str | None) -> str:
    """Show just enough of a token to recognise it, never the whole thing."""
    if not token:
        return "<unset>"
    if len(token) <= 8:
        return "*" * len(token)
    return f"{token[:4]}...{token[-4:]}"


def guess_mime_type(path: str) -> str:
    """Content type for an attachment, defaulting to a safe binary type."""
    import mimetypes

    guessed, _ = mimetypes.guess_type(path)
    return guessed or "application/octet-stream"


@contextlib.contextmanager
def open_files(
    paths: typing.Iterable[str] | None,
    field_name: str = "file[]",
) -> typing.Iterator[list[tuple[str, tuple[str, typing.IO[bytes], str]]]]:
    """Open attachments for a multipart upload and close them afterwards.

    QA Touch expects every attachment under the repeated ``file[]`` key:

    ```python
    with open_files(["evidence.png"]) as files:
        client.results.add_results(..., files=files)
    ```
    """
    import os

    handles: list[typing.IO[bytes]] = []
    payload: list[tuple[str, tuple[str, typing.IO[bytes], str]]] = []
    try:
        for raw_path in paths or ():
            path = str(raw_path)
            handle: typing.IO[bytes] = open(path, "rb")  # noqa: SIM115 - closed below
            handles.append(handle)
            payload.append((field_name, (os.path.basename(path), handle, guess_mime_type(path))))
        yield payload
    finally:
        for handle in handles:
            with contextlib.suppress(OSError):  # pragma: no cover - defensive
                handle.close()
