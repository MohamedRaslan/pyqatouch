# pylint: disable=missing-module-docstring
class LimiterTimeout(Exception):
    """Timeout exception waiting the rate limiter for so long"""


class QATouchAPIError(Exception):
    """Base exception for QA Touch API errors."""


class QATouchAuthenticationError(QATouchAPIError):
    """Raised when authentication fails (401 or 403)."""


class QATouchNotFoundError(QATouchAPIError):
    """Raised when a requested resource is not found (404)."""


class QATouchRateLimitError(QATouchAPIError):
    """Raised when the API rate limit is exceeded (429)."""


class QATouchServerError(QATouchAPIError):
    """Raised for server-side errors (5xx)."""
