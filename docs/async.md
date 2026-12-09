# Async

`AsyncQATouch` is the same client with every call awaitable. Use it inside an
async web app, an async test runner or a CI job that pushes results while it
does other work.

```python
import asyncio
from pyqatouch import AsyncQATouch

async def main():
    async with AsyncQATouch(max_workers=8) as qatouch:
        summary, report = await asyncio.gather(
            qatouch.testruns.summary("DEMO", "vw8Ml"),
            qatouch.flows.report_run("DEMO", "vw8Ml"),
        )
        print(summary["pass_rate"], report["failed_cases"])

asyncio.run(main())
```

## One implementation, two ways to call it

The async client is not a second HTTP stack. Every call runs the synchronous
client on a worker thread pool, so the event loop stays free and the behaviour
you already rely on is the behaviour you get: the same retries, the same
thread-safe rate limiter, the same pagination, the same errors. A fix cannot
land in one client and miss the other.

That is a deliberate trade. `httpx.Client` and the token bucket are both thread
safe, so a thread pool is enough for concurrency here, and it costs one small
module instead of a parallel copy of every section. If you need true async I/O
with one connection per request, use `qatouch.sync.http_client` or call the API
directly; everything the library does on top of the transport is in this
client.

| | `QATouch` | `AsyncQATouch` |
| --- | --- | --- |
| calls | blocking | `await` |
| concurrency | threads you start yourself | `asyncio.gather` over `max_workers` |
| rate limiter | shared, thread safe | the same one |
| sections | all of them | all of them |
| iteration | generators | `await` for a list, `async for` to stream |

## Concurrency

`max_workers` (default 8) is how many calls can be in flight at once. Keep it
in the same range as your `rate_limit`: a pool of 32 threads against 50
requests a minute spends its time queued in the limiter.

```python
async with AsyncQATouch(rate_limit=120, max_workers=12) as qatouch:
    await asyncio.gather(*(qatouch.testruns.get_detail("DEMO", run) for run in run_keys))
```

## Paging through results

Methods that walk pages (`iter_all`, `iter_results`, `iter_items`) return an
`AsyncStream`:

```python
async with AsyncQATouch() as qatouch:
    # a list, when you want the whole run
    results = await qatouch.testruns.iter_results("DEMO", "vw8Ml")

    # or one item at a time, as the pages arrive
    async for result in qatouch.testruns.iter_results("DEMO", "vw8Ml"):
        print(result["case_title"], result["status"])
```

Leaving the loop early stops the producer at the next item instead of paging a
run nobody is reading.

## The rest of the surface

Everything else is the same object with `await` in front: `attachments`,
`flows`, `statuses`, `request`, `ping`, `stats` and `close`.

```python
async with AsyncQATouch() as qatouch:
    await qatouch.attachments.upload_to_result(
        "DEMO", "vw8Ml", ["r1"], "failed", ["shot.png"]
    )
    xml = await qatouch.flows.export_junit("DEMO", "vw8Ml", "reports/vw8Ml.xml")
    print(await qatouch.stats())
```

`qatouch.sync` is the underlying `QATouch`, for the pieces of your code that
are not async.
