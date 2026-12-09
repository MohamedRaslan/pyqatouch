"""The rate limiter: burst, cool-down, adaptive rate and recovery."""

from __future__ import annotations

import threading
import typing

import pytest

from pyqatouch.exceptions import QATouchRateLimitError
from pyqatouch.qatouch import QATouch
from pyqatouch.ratelimit import RECOVERY_SECONDS, RateLimiter
from tests.fake_server import FakeQATouch


class FakeClock:
    """A clock the test drives by hand."""

    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


def make_limiter(rate: int, burst: int | None = None) -> tuple[RateLimiter, FakeClock]:
    fake_clock = FakeClock()
    limiter = RateLimiter(rate, burst=burst, clock=fake_clock.clock, sleep=fake_clock.sleep)
    return limiter, fake_clock


# ------------------------------------------------------------------ bucket
def test_burst_is_free_then_the_rate_applies() -> None:
    limiter, fake_clock = make_limiter(60, burst=2)  # one request per second

    assert limiter.acquire() == 0.0
    assert limiter.acquire() == 0.0
    waited = limiter.acquire()

    assert waited == pytest.approx(1.0, abs=0.01)
    assert fake_clock.slept == [pytest.approx(1.0, abs=0.01)]


def test_try_acquire_never_waits() -> None:
    limiter, _ = make_limiter(60, burst=1)

    assert limiter.try_acquire() is True
    assert limiter.try_acquire() is False
    assert limiter.stats()["requests"] == 1


def test_time_passing_refills_the_bucket() -> None:
    limiter, fake_clock = make_limiter(60, burst=1)

    assert limiter.try_acquire() is True
    assert limiter.try_acquire() is False
    fake_clock.now += 1.0
    assert limiter.try_acquire() is True


def test_zero_rate_means_no_client_side_limit() -> None:
    limiter, fake_clock = make_limiter(0, burst=1)

    assert limiter.enabled is False
    for _ in range(50):
        assert limiter.acquire() == 0.0
    assert fake_clock.slept == []


def test_a_timeout_raises_instead_of_waiting_forever() -> None:
    limiter, _ = make_limiter(1, burst=1)  # one request per minute

    limiter.acquire()
    with pytest.raises(QATouchRateLimitError):
        limiter.acquire(timeout=0.5)


def test_stats_report_what_happened() -> None:
    limiter, _ = make_limiter(60, burst=2)
    limiter.acquire()
    limiter.acquire()
    limiter.acquire()

    stats = limiter.stats()
    assert stats["requests"] == 3
    assert stats["waited_seconds"] == pytest.approx(1.0, abs=0.01)
    assert stats["rate_per_minute"] == 60
    assert stats["configured_rate_per_minute"] == 60


# --------------------------------------------------------------- throttling
def test_a_throttle_drains_the_bucket_and_pauses_everyone() -> None:
    limiter, fake_clock = make_limiter(60, burst=5)

    delay = limiter.throttle(retry_after=30)

    assert delay == 30
    assert limiter.stats()["paused_for_seconds"] == pytest.approx(30, abs=0.01)
    waited = limiter.acquire()
    assert waited == pytest.approx(30, abs=0.01)
    assert fake_clock.now == pytest.approx(30, abs=0.01)


def test_a_throttle_halves_the_sustained_rate() -> None:
    limiter, _ = make_limiter(60, burst=5)

    limiter.throttle(retry_after=1)

    assert limiter.rate == 30
    assert limiter.base_rate == 60


def test_backoff_is_used_when_the_api_sends_no_retry_after() -> None:
    limiter, _ = make_limiter(60, burst=1)

    delay = limiter.throttle(None, backoff=4.0)

    assert delay == 4.0
    assert limiter.stats()["paused_for_seconds"] == pytest.approx(4.0, abs=0.01)


def test_the_rate_climbs_back_after_a_calm_minute() -> None:
    limiter, fake_clock = make_limiter(60, burst=5)

    limiter.throttle(retry_after=1)
    assert limiter.rate == 30

    fake_clock.now += RECOVERY_SECONDS + 1
    assert limiter.stats()["rate_per_minute"] == 60
    assert limiter.stats()["recoveries"] == 1


def test_the_rate_never_drops_below_one_per_minute() -> None:
    limiter, _ = make_limiter(8, burst=2)

    for _ in range(10):
        limiter.throttle(retry_after=0.1)

    assert limiter.rate == 1


def test_pause_can_be_shared_by_threads() -> None:
    limiter = RateLimiter(0)  # unlimited, so the only cost is the lock
    seen: list[int] = []

    def worker() -> None:
        for _ in range(50):
            limiter.acquire()
            seen.append(1)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(seen) == 200
    assert limiter.stats()["requests"] == 200


# ------------------------------------------------------------ the client
def test_the_client_pauses_and_retries_on_429(fake: FakeQATouch, monkeypatch: typing.Any) -> None:
    attempts: list[int] = []

    def handler(request: typing.Any) -> typing.Any:
        attempts.append(1)
        if len(attempts) == 1:
            return 429, {"success": False, "message": "slow down"}, {"Retry-After": "2"}
        return 200, [{"project_key": "DEMO"}], {}

    fake.add_handler("GET", "/getAllProjects", handler)
    client = QATouch(
        domain="acme",
        api_token="secret-token",
        base_url=fake.url,
        rate_limit=600,
        max_retries=1,
        backoff_factor=0.0,
    )
    limiter, fake_clock = make_limiter(600, burst=10)
    client._limiter = limiter
    try:
        projects = client.projects.get_list()
    finally:
        client.close()

    assert [project.key for project in projects] == ["DEMO"]
    assert len(attempts) == 2
    assert client.stats()["retries"] == 1
    assert limiter.stats()["throttles"] == 1
    assert limiter.stats()["rate_per_minute"] == 300
    assert fake_clock.now == pytest.approx(2.0, abs=0.01)


def test_rate_limit_zero_disables_client_side_limiting(fake: FakeQATouch) -> None:
    fake.add("GET", "/count/allProjects", {"count": 2})
    client = QATouch(
        domain="acme",
        api_token="secret-token",
        base_url=fake.url,
        rate_limit=0,
        max_retries=0,
    )
    try:
        assert client.projects.count() == 2
        assert client.rate_limiter.enabled is False
    finally:
        client.close()
