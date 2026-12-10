"""The QA Touch client: one object, one httpx session, one rate limiter."""

from __future__ import annotations

import contextlib
import logging
import random
import time
import typing
from types import TracebackType

import httpx

from pyqatouch._version import __version__
from pyqatouch.config import Settings, load_settings
from pyqatouch.exceptions import (
    QATouchAPIError,
    QATouchConnectionError,
    QATouchError,
    error_from_response,
)
from pyqatouch.flows import Flows
from pyqatouch.ratelimit import RateLimiter
from pyqatouch.sections import (
    Attachments,
    Defects,
    Modules,
    Projects,
    Releases,
    Reports,
    Requirements,
    Results,
    TestCases,
    TestPlans,
    TestRuns,
    Workspaces,
)
from pyqatouch.statuses import StatusResolver
from pyqatouch.utils import (
    DEFAULT_RATE_LIMIT,
    clean_params,
    configure_logging,
    enable_logging_from_environment,
    normalize_base_url,
    pyqatouch_logger,
)


class QATouch:
    """A QA Touch API client.

    ```python
    from pyqatouch import QATouch

    with QATouch(domain="acme", api_token="...") as qatouch:
        for project in qatouch.projects.get_list():
            print(project.key, project.name)
    ```

    Args:
        domain: your QA Touch subdomain, with or without ``.qatouch.com``.
            Falls back to ``QATOUCH_DOMAIN``.
        api_token: the API key from *User -> Edit profile -> Generate API Key*.
            Falls back to ``QATOUCH_API_TOKEN``.
        rate_limit: requests allowed per minute. QA Touch throttles per domain,
            so this is a client-side guard, not a hard API limit.
        base_url: override for tests or a proxy. Defaults to the public API.
        timeout: per-request timeout in seconds.
        max_retries: retries for throttled or failed requests.
        backoff_factor: base for the exponential backoff between retries.
        settings: pass a fully resolved :class:`pyqatouch.config.Settings`
            instead of individual values.
        transport: an ``httpx`` transport, handy for tests.
    """

    #: Statuses that are worth retrying.
    RETRY_STATUSES: typing.ClassVar[tuple[int, ...]] = (429, 500, 502, 503, 504)

    def __init__(
        self,
        domain: str | None = None,
        api_token: str | None = None,
        rate_limit: int | None = None,
        base_url: str | None = None,
        *,
        timeout: float = 30.0,
        max_retries: int = 2,
        backoff_factor: float = 0.5,
        user_agent: str | None = None,
        settings: Settings | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = (
            settings
            if settings is not None
            else load_settings(
                domain=domain,
                api_token=api_token,
                base_url=base_url,
                rate_limit=rate_limit,
            )
        ).validate()

        self.domain = self.settings.domain
        self.api_token = self.settings.api_token
        self.base_url = normalize_base_url(self.settings.base_url)
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.backoff_factor = max(0.0, float(backoff_factor))

        enable_logging_from_environment()
        self.logger: logging.Logger = pyqatouch_logger or logging.getLogger(__name__)
        if not self.logger.handlers:
            self.logger.addHandler(logging.NullHandler())

        self._headers = {
            "domain": self.domain,
            "api-token": self.api_token,
            "user-agent": user_agent or f"QA Touch Python Client/V{__version__}",
            "accept": "application/json",
        }

        self._rate_limit = (
            DEFAULT_RATE_LIMIT if self.settings.rate_limit is None else self.settings.rate_limit
        )
        self._limiter = RateLimiter(self._rate_limit)
        self._retries = 0

        self._client = httpx.Client(
            headers=self._headers,
            base_url=self.base_url,
            timeout=timeout,
            transport=transport,
            follow_redirects=True,
        )

        self.projects = Projects(self)
        self.testcases = TestCases(self)
        self.attachments = Attachments(self)
        self.modules = Modules(self)
        self.testruns = TestRuns(self)
        self.testplans = TestPlans(self)
        self.releases = Releases(self)
        self.results = Results(self)
        self.defects = Defects(self)
        self.requirements = Requirements(self)
        self.workspaces = Workspaces(self)
        self.reports = Reports(self)
        self.flows = Flows(self)
        self.statuses = StatusResolver(self._fetch_statuses)

    # ------------------------------------------------------------------ #
    # transport
    # ------------------------------------------------------------------ #
    @property
    def http_client(self) -> httpx.Client:
        """The underlying httpx client, for advanced use."""
        return self._client

    @property
    def auth_headers(self) -> dict[str, str]:
        """The headers every QA Touch request carries, as a copy."""
        return dict(self._headers)

    def _fetch_statuses(self) -> typing.Any:
        return self.testruns.get_statuses()

    @property
    def rate_limiter(self) -> RateLimiter:
        """The limiter this client uses, for stats and for tests."""
        return self._limiter

    def _acquire_slot(self) -> None:
        """Wait for a slot in the client-side rate limit."""
        waited = self._limiter.acquire()
        if waited:
            self.logger.debug("rate limit reached, waited %.2fs", waited)

    def _sleep_backoff(self, attempt: int, retry_after: float | None = None) -> None:
        delay = retry_after if retry_after is not None else self.backoff_factor * (2**attempt)
        delay += random.uniform(0, 0.1)
        self.logger.info("retrying in %.2fs (attempt %s)", delay, attempt + 1)
        time.sleep(delay)

    def stats(self) -> dict[str, typing.Any]:
        """Requests, retries and rate-limit state, for `doctor` and for logs."""
        return {
            "domain": self.domain,
            "base_url": self.base_url,
            "retries": self._retries,
            "rate_limit": self._limiter.stats(),
        }

    @staticmethod
    def _is_retryable_method(method: str) -> bool:
        return method.upper() in {"GET", "HEAD", "OPTIONS"}

    def request(
        self,
        method: str,
        path: str,
        *,
        params: typing.Mapping[str, typing.Any] | None = None,
        data: typing.Any = None,
        json: typing.Any = None,
        files: typing.Any = None,
        headers: typing.Mapping[str, str] | None = None,
    ) -> typing.Any:
        """Send one request and return the decoded payload.

        Raises:
            pyqatouch.exceptions.QATouchAPIError: for an error status or an
                error payload.
            pyqatouch.exceptions.QATouchConnectionError: when the request
                never completed.
        """
        attempt = 0
        retryable_method = self._is_retryable_method(method)

        while True:
            self._acquire_slot()
            self.logger.debug("%s %s params=%s", method.upper(), path, clean_params(params))
            try:
                response = self._client.request(
                    method,
                    path,
                    params=clean_params(params),
                    data=data,
                    json=json,
                    files=files,
                    headers=dict(headers) if headers else None,
                )
            except httpx.HTTPError as exc:
                if attempt >= self.max_retries:
                    raise QATouchConnectionError(f"{method.upper()} {path} failed: {exc}") from exc
                self._sleep_backoff(attempt)
                self._retries += 1
                attempt += 1
                continue

            retryable_status = response.status_code in self.RETRY_STATUSES
            should_retry = retryable_method or response.status_code == 429
            if retryable_status and should_retry and attempt < self.max_retries:
                retry_after: float | None = None
                raw_retry = response.headers.get("retry-after")
                if raw_retry:
                    with contextlib.suppress(ValueError):
                        retry_after = float(raw_retry)
                if response.status_code == 429:
                    # The API is the authority: drain the bucket, pause every
                    # caller for as long as it asked, and slow the sustained rate.
                    delay = self._limiter.throttle(
                        retry_after, backoff=self.backoff_factor * (2**attempt) or 1.0
                    )
                    self.logger.info("throttled by QA Touch, pausing %.2fs", delay)
                else:
                    self._sleep_backoff(attempt, retry_after)
                self._retries += 1
                attempt += 1
                continue

            return self._decode(response, method, path)

    def _decode(self, response: httpx.Response, method: str, path: str) -> typing.Any:
        if response.status_code >= 400:
            error = error_from_response(response)
            self.logger.debug("request failed: %s", error)
            raise error

        if not response.content:
            return None

        try:
            payload = response.json()
        except ValueError:
            return response.text

        if isinstance(payload, dict) and payload.get("success") is False:
            message = str(payload.get("error_msg") or payload.get("message") or "request failed")
            raise QATouchAPIError(
                message,
                status_code=response.status_code,
                payload=payload,
                method=method.upper(),
                url=str(response.request.url),
            )
        return payload

    # ------------------------------------------------------------------ #
    # lifecycle
    # ------------------------------------------------------------------ #
    def ping(self) -> bool:
        """Cheap credential check: does the domain answer our project list?"""
        try:
            self.projects.count()
        except QATouchError:
            raise
        return True

    def close(self) -> None:
        try:
            self._client.close()
        except Exception as exc:
            self.logger.error("failed to close httpx.Client: %s", exc, exc_info=True)

    def __enter__(self) -> QATouch:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> typing.Literal[False]:
        self.close()
        return False

    def __repr__(self) -> str:
        return f"QATouch(domain={self.domain!r}, base_url={self.base_url!r})"


__all__ = ["QATouch", "configure_logging"]
