"""Client-side rate limiting that follows what the server tells us.

QA Touch throttles per domain and does not publish a fixed number, so the
client keeps a token bucket of its own and treats a ``429`` as authoritative:

* the bucket drains and every request pauses for ``Retry-After`` when the API
  sends one, or for the exponential backoff when it does not;
* the sustained rate drops (it halves, down to one request per minute) and
  climbs back towards the configured rate once a minute has passed without
  another throttle.

The bucket is thread safe, so a CLI run with a thread pool, or a service with
several workers sharing one client, still respects one budget.
"""

from __future__ import annotations

import threading
import time
import typing

from pyqatouch.exceptions import QATouchRateLimitError

#: Tokens the bucket may hold, so a burst of small calls does not wait.
DEFAULT_BURST = 10

#: Seconds of calm before the sustained rate is allowed to climb again.
RECOVERY_SECONDS = 60.0

#: The rate never drops below this, however often we get throttled.
MIN_RATE = 1

Clock = typing.Callable[[], float]
Sleeper = typing.Callable[[float], None]


class RateLimiter:
    """A token bucket with a shared cool-down and an adaptive rate.

    Args:
        rate_per_minute: requests per minute the client allows itself. ``0``
            turns client-side limiting off and leaves throttling to the API.
        burst: tokens the bucket can hold. Defaults to ten, or the rate when
            that is lower.
        clock: monotonic clock, injected in tests.
        sleep: sleeper, injected in tests.
    """

    def __init__(
        self,
        rate_per_minute: int,
        *,
        burst: int | None = None,
        clock: Clock = time.monotonic,
        sleep: Sleeper = time.sleep,
    ) -> None:
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()

        self._base_rate = max(0, int(rate_per_minute))
        self._rate: float = float(self._base_rate)
        self._burst = (
            max(1, int(burst))
            if burst is not None
            else max(1, min(self._base_rate or DEFAULT_BURST, DEFAULT_BURST))
        )
        self._tokens = float(self._burst)
        self._updated = clock()
        self._paused_until = 0.0
        self._last_throttle: float | None = None

        self._requests = 0
        self._waited = 0.0
        self._throttles = 0
        self._recoveries = 0

    # -- introspection --------------------------------------------------
    @property
    def enabled(self) -> bool:
        """Whether the client limits itself at all."""
        return self._base_rate > 0

    @property
    def rate(self) -> float:
        """The rate in force right now, which a throttle may have lowered."""
        return self._rate

    @property
    def base_rate(self) -> int:
        """The rate the client was configured with."""
        return self._base_rate

    @property
    def burst(self) -> int:
        return self._burst

    def stats(self) -> dict[str, typing.Any]:
        """Counters for ``pyqatouch doctor`` and for tests."""
        with self._lock:
            self._refill()
            return {
                "enabled": self.enabled,
                "rate_per_minute": self._rate,
                "configured_rate_per_minute": self._base_rate,
                "burst": self._burst,
                "requests": self._requests,
                "throttles": self._throttles,
                "waited_seconds": round(self._waited, 3),
                "paused_for_seconds": round(max(0.0, self._paused_until - self._clock()), 3),
                "recoveries": self._recoveries,
            }

    def reset(self) -> None:
        """Forget the counters and any cool-down, keeping the configuration."""
        with self._lock:
            self._rate = self._base_rate
            self._tokens = float(self._burst)
            self._updated = self._clock()
            self._paused_until = 0.0
            self._last_throttle = None
            self._requests = 0
            self._waited = 0.0
            self._throttles = 0
            self._recoveries = 0

    # -- the bucket -----------------------------------------------------
    def _refill(self) -> None:
        """Add the tokens that elapsed time earns. Caller holds the lock."""
        now = self._clock()
        elapsed = max(0.0, now - self._updated)
        self._updated = now
        if not self.enabled:
            self._tokens = float(self._burst)
            return
        self._tokens = min(float(self._burst), self._tokens + elapsed * (self._rate / 60.0))
        if (
            self._last_throttle is not None
            and self._rate < self._base_rate
            and now - self._last_throttle >= RECOVERY_SECONDS
        ):
            self._rate = min(float(self._base_rate), self._rate * 2)
            self._last_throttle = now
            self._recoveries += 1

    def acquire(self, timeout: float | None = None) -> float:
        """Take one token, sleeping while the budget is spent.

        Returns the number of seconds spent waiting, which is useful in logs
        and makes the limiter easy to test.

        Raises:
            QATouchRateLimitError: when ``timeout`` would be exceeded.
        """
        waited = 0.0
        while True:
            with self._lock:
                self._refill()
                now = self._clock()
                if now < self._paused_until:
                    delay = self._paused_until - now
                elif not self.enabled or self._tokens >= 1.0:
                    self._tokens = max(0.0, self._tokens - 1.0)
                    self._requests += 1
                    self._waited += waited
                    return waited
                else:
                    delay = (1.0 - self._tokens) / (self._rate / 60.0)
                if timeout is not None and waited + delay > timeout:
                    raise QATouchRateLimitError(
                        f"rate limit reached and waiting {delay:.1f}s would exceed "
                        f"the {timeout:.1f}s budget"
                    )
            delay = max(delay, 0.001)
            self._sleep(delay)
            waited += delay

    def try_acquire(self) -> bool:
        """Take one token if one is free, without waiting."""
        with self._lock:
            self._refill()
            if not self.enabled or self._tokens >= 1.0:
                self._tokens = max(0.0, self._tokens - 1.0)
                self._requests += 1
                return True
            return False

    # -- server signals -------------------------------------------------
    def pause(self, seconds: float) -> float:
        """Stop every request for ``seconds``, whoever asks next."""
        with self._lock:
            now = self._clock()
            self._paused_until = max(self._paused_until, now + max(0.0, float(seconds)))
            return max(0.0, self._paused_until - now)

    def throttle(self, retry_after: float | None = None, *, backoff: float = 1.0) -> float:
        """React to a ``429``: drain the bucket, pause, and slow down.

        ``Retry-After`` wins when the API sends it. Returns the seconds the
        client will wait before the next request.
        """
        with self._lock:
            now = self._clock()
            self._throttles += 1
            self._last_throttle = now
            self._tokens = 0.0
            delay = retry_after if retry_after and retry_after > 0 else max(float(backoff), 1.0)
            self._paused_until = max(self._paused_until, now + delay)
            if self.enabled and self._rate > MIN_RATE:
                self._rate = max(float(MIN_RATE), self._rate / 2)
            return delay


__all__ = ["DEFAULT_BURST", "MIN_RATE", "RECOVERY_SECONDS", "RateLimiter"]
