"""Exceptions raised by pyqatouch."""

from __future__ import annotations

import typing


class QATouchError(Exception):
    """Base class for every error raised by this package."""


class QATouchConfigError(QATouchError):
    """Missing or unusable configuration (domain, token, config file)."""


class QATouchValidationError(QATouchError):
    """A value was rejected before the request was sent."""


class QATouchAPIError(QATouchError):
    """The API answered with an error status or an error payload."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        payload: typing.Any = None,
        method: str | None = None,
        url: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.payload = payload
        self.method = method
        self.url = url

    def __str__(self) -> str:
        parts = [self.message]
        if self.method and self.url:
            parts.append(f"({self.method} {self.url})")
        if self.status_code is not None:
            parts.append(f"[HTTP {self.status_code}]")
        return " ".join(parts)


class QATouchAuthError(QATouchAPIError):
    """401/403: the domain or api-token was rejected."""


class QATouchNotFoundError(QATouchAPIError):
    """404: the project, run, case or result key does not exist."""


class QATouchRateLimitError(QATouchAPIError):
    """429: the API asked us to slow down."""

    def __init__(
        self, message: str, *, retry_after: float | None = None, **kwargs: typing.Any
    ) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class QATouchServerError(QATouchAPIError):
    """5xx: the API failed while handling the request."""


class QATouchConnectionError(QATouchError):
    """The request never completed: DNS, TLS, timeout or connection reset."""


_ERROR_BY_STATUS: dict[int, type[QATouchAPIError]] = {
    401: QATouchAuthError,
    403: QATouchAuthError,
    404: QATouchNotFoundError,
    422: QATouchAPIError,
    429: QATouchRateLimitError,
}


def error_from_response(response: typing.Any) -> QATouchAPIError:
    """Turn an httpx response into the most specific error we have."""
    status_code = int(getattr(response, "status_code", 0) or 0)
    method = getattr(getattr(response, "request", None), "method", None)
    url = str(getattr(getattr(response, "request", None), "url", "") or "")

    payload: typing.Any = None
    message = ""
    try:
        payload = response.json()
    except Exception:
        payload = None
    if isinstance(payload, dict):
        message = str(
            payload.get("error_msg") or payload.get("message") or payload.get("error") or ""
        )
    if not message:
        message = (getattr(response, "text", "") or "").strip()[:500]
    if not message:
        message = f"QA Touch returned HTTP {status_code}"

    error_class: type[QATouchAPIError]
    if status_code >= 500:
        error_class = QATouchServerError
    else:
        error_class = _ERROR_BY_STATUS.get(status_code, QATouchAPIError)

    retry_after: float | None = None
    if error_class is QATouchRateLimitError:
        raw_retry = (
            response.headers.get("retry-after") if getattr(response, "headers", None) else None
        )
        if raw_retry:
            try:
                retry_after = float(raw_retry)
            except ValueError:
                retry_after = None
        return QATouchRateLimitError(
            message,
            retry_after=retry_after,
            status_code=status_code,
            payload=payload,
            method=method,
            url=url,
        )

    return error_class(
        message,
        status_code=status_code,
        payload=payload,
        method=method,
        url=url,
    )
