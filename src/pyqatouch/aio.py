"""An awaitable client for async programs.

QA Touch calls are ordinary blocking HTTP. Inside an async application you
want to fire several of them at once without blocking the event loop, and you
want retries, the rate limiter and pagination to behave exactly as they do in
:class:`pyqatouch.QATouch`. :class:`AsyncQATouch` gives you both: every call
runs the synchronous client on a worker thread pool, so the event loop stays
free and ``asyncio.gather`` gives you real concurrency.

There is deliberately one implementation. The async client is the sync client
on a thread, not a second HTTP stack, so a fix or a behaviour change cannot
land in one and miss the other. ``httpx.Client`` and the rate limiter are both
thread safe, which is what makes this work.

```python
import asyncio
from pyqatouch import AsyncQATouch

async def main():
    async with AsyncQATouch(max_workers=8) as qatouch:
        summary, plan = await asyncio.gather(
            qatouch.testruns.summary("DEMO", "vw8Ml"),
            qatouch.flows.report_run("DEMO", "vw8Ml"),
        )
        print(summary["pass_rate"], plan["failed_cases"])

asyncio.run(main())
```

Every section method is awaitable. Methods that page through results
(``iter_all``, ``iter_results``, ``iter_items``) return an
:class:`AsyncStream`: ``await`` it for a list, or ``async for`` over it to
stream the pages as they arrive.
"""

from __future__ import annotations

import asyncio
import functools
import inspect
import typing
from concurrent.futures import Executor, ThreadPoolExecutor

from pyqatouch.qatouch import QATouch

#: Sections that get an awaitable proxy.
SECTION_NAMES = (
    "projects",
    "testcases",
    "modules",
    "testruns",
    "testplans",
    "releases",
    "results",
    "defects",
    "requirements",
    "workspaces",
    "reports",
    "attachments",
    "flows",
    "statuses",
)

#: Threads the client may use at once. Enough for a CI push, small enough to
#: stay inside the client-side rate limit rather than queue behind it.
DEFAULT_MAX_WORKERS = 8


class _ThreadError:
    """An exception raised by the producer thread, handed to the consumer."""

    __slots__ = ("error",)

    def __init__(self, error: BaseException) -> None:
        self.error = error


class AsyncStream:
    """What a paginating section method returns.

    ``await stream`` collects every item into a list. ``async for item in
    stream`` yields items as the pages arrive, which is what you want on a run
    with thousands of results.
    """

    __slots__ = ("_client", "_factory")

    def __init__(
        self,
        client: AsyncQATouch,
        factory: typing.Callable[[], typing.Iterator[typing.Any]],
    ) -> None:
        self._client = client
        self._factory = factory

    async def collect(self) -> list[typing.Any]:
        """Every item, as a list."""
        return typing.cast(
            "list[typing.Any]", await self._client.run(lambda: list(self._factory()))
        )

    def __await__(self) -> typing.Generator[typing.Any, None, list[typing.Any]]:
        return self.collect().__await__()

    def __aiter__(self) -> typing.AsyncIterator[typing.Any]:
        return self._stream()

    async def _stream(self) -> typing.AsyncIterator[typing.Any]:
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[typing.Any] = asyncio.Queue()
        finished = object()
        state = {"stop": False}

        def produce() -> None:
            try:
                for item in self._factory():
                    if state["stop"]:
                        return
                    loop.call_soon_threadsafe(queue.put_nowait, item)
            except BaseException as exc:
                loop.call_soon_threadsafe(queue.put_nowait, _ThreadError(exc))
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, finished)

        loop.run_in_executor(self._client.executor, produce)
        try:
            while True:
                item = await queue.get()
                if item is finished:
                    return
                if isinstance(item, _ThreadError):
                    raise item.error
                yield item
        finally:
            # Leaving the loop early stops the producer at its next item
            # instead of paging a run nobody is reading.
            state["stop"] = True

    def __repr__(self) -> str:
        return f"<AsyncStream {self._factory!r}>"


class _AsyncProxy:
    """Turns every public method of a sync section into an awaitable one."""

    __slots__ = ("_client", "_target")

    def __init__(self, target: typing.Any, client: AsyncQATouch) -> None:
        self._target = target
        self._client = client

    def __getattr__(self, name: str) -> typing.Any:
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        attribute = getattr(self._target, name)
        if not callable(attribute):
            return attribute

        if inspect.isgeneratorfunction(attribute):

            @functools.wraps(attribute)
            def stream(*args: typing.Any, **kwargs: typing.Any) -> AsyncStream:
                return AsyncStream(self._client, functools.partial(attribute, *args, **kwargs))

            return stream

        @functools.wraps(attribute)
        async def call(*args: typing.Any, **kwargs: typing.Any) -> typing.Any:
            return await self._client.run(attribute, *args, **kwargs)

        return call

    def __dir__(self) -> list[str]:
        return sorted(set(dir(type(self)) + dir(self._target)))

    def __repr__(self) -> str:
        return f"<async {self._target!r}>"


class AsyncQATouch:
    """A :class:`pyqatouch.QATouch` you can ``await``.

    Args:
        domain: your QA Touch subdomain, with or without ``.qatouch.com``.
        api_token: the API key from *User -> Edit profile -> Generate API Key*.
        rate_limit: requests allowed per minute, ``0`` to disable the client's
            own limiting.
        base_url: override for tests or a proxy.
        max_workers: threads the client may use at once (default 8).
        **kwargs: anything else :class:`pyqatouch.QATouch` accepts, such as
            ``timeout``, ``max_retries`` or ``settings``.

    Every section of the sync client is available and awaitable: ``projects``,
    ``testcases``, ``modules``, ``testruns``, ``testplans``, ``releases``,
    ``results``, ``defects``, ``requirements``, ``workspaces``, ``reports``,
    ``attachments``, ``flows`` and ``statuses``.
    """

    def __init__(
        self,
        domain: str | None = None,
        api_token: str | None = None,
        rate_limit: int | None = None,
        base_url: str | None = None,
        *,
        max_workers: int = DEFAULT_MAX_WORKERS,
        **kwargs: typing.Any,
    ) -> None:
        self._client = QATouch(domain, api_token, rate_limit, base_url, **kwargs)
        self.max_workers = max(1, int(max_workers))
        self._executor = ThreadPoolExecutor(
            max_workers=self.max_workers, thread_name_prefix="pyqatouch"
        )
        self._closed = False
        for name in SECTION_NAMES:
            setattr(self, name, _AsyncProxy(getattr(self._client, name), self))

    # -- plumbing -------------------------------------------------------
    @property
    def executor(self) -> Executor:
        """The pool every call runs on."""
        return self._executor

    @property
    def sync(self) -> QATouch:
        """The synchronous client underneath, for code that is not async."""
        return self._client

    @property
    def domain(self) -> str:
        return self._client.domain

    @property
    def base_url(self) -> str:
        return self._client.base_url

    @property
    def settings(self) -> typing.Any:
        return self._client.settings

    @property
    def rate_limiter(self) -> typing.Any:
        return self._client.rate_limiter

    async def run(
        self, function: typing.Callable[..., typing.Any], *args: typing.Any, **kwargs: typing.Any
    ) -> typing.Any:
        """Run any blocking callable on the pool and await it."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            self._executor, functools.partial(function, *args, **kwargs)
        )

    # -- the client itself ----------------------------------------------
    async def request(self, method: str, path: str, **kwargs: typing.Any) -> typing.Any:
        """Send one request; see :meth:`pyqatouch.QATouch.request`."""
        return await self.run(self._client.request, method, path, **kwargs)

    async def ping(self) -> bool:
        """Cheap credential check."""
        return typing.cast("bool", await self.run(self._client.ping))

    async def stats(self) -> dict[str, typing.Any]:
        """Requests, retries and rate-limit state."""
        return typing.cast("dict[str, typing.Any]", await self.run(self._client.stats))

    async def close(self) -> None:
        """Close the HTTP pool and stop the thread pool. Safe to call twice."""
        if self._closed:
            return
        self._closed = True
        try:
            await self.run(self._client.close)
        finally:
            self._executor.shutdown(wait=False)

    async def __aenter__(self) -> AsyncQATouch:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: typing.Any,
    ) -> typing.Literal[False]:
        await self.close()
        return False

    def __repr__(self) -> str:
        return (
            f"AsyncQATouch(domain={self._client.domain!r}, "
            f"base_url={self._client.base_url!r}, max_workers={self.max_workers})"
        )


__all__ = ["DEFAULT_MAX_WORKERS", "AsyncQATouch", "AsyncStream"]
