"""The awaitable client."""

from __future__ import annotations

import asyncio
import time
import typing

import pytest

from pyqatouch import AsyncQATouch
from pyqatouch.aio import AsyncStream
from pyqatouch.exceptions import QATouchAPIError, QATouchValidationError
from tests.fake_server import FakeQATouch


def make(fake: FakeQATouch, **kwargs: typing.Any) -> AsyncQATouch:
    return AsyncQATouch(
        domain="acme",
        api_token="secret-token",
        base_url=fake.url,
        rate_limit=1000,
        max_retries=0,
        backoff_factor=0.0,
        **kwargs,
    )


def test_section_methods_are_awaitable(fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO", "name": "Demo"}])

    async def scenario() -> typing.Any:
        async with make(fake) as client:
            return await client.projects.get_list()

    projects = asyncio.run(scenario())
    assert [project["project_key"] for project in projects] == ["DEMO"]


def test_plain_attributes_are_not_wrapped(fake: FakeQATouch) -> None:
    async def scenario() -> typing.Any:
        async with make(fake) as client:
            return client.testruns.name, client.domain, client.max_workers

    assert asyncio.run(scenario()) == ("testruns", "acme", 8)


def test_gather_runs_calls_concurrently(fake: FakeQATouch) -> None:
    def slow(_: typing.Any) -> tuple[int, typing.Any]:
        time.sleep(0.3)
        return 200, [{"project_key": "DEMO"}]

    def slow_count(_: typing.Any) -> tuple[int, typing.Any]:
        time.sleep(0.3)
        return 200, {"count": 1}

    fake.add_handler("GET", "/getAllProjects", slow)
    fake.add_handler("GET", "/count/allProjects", slow_count)

    async def scenario() -> tuple[typing.Any, typing.Any, float]:
        async with make(fake, max_workers=4) as client:
            started = time.monotonic()
            projects, count = await asyncio.gather(
                client.projects.get_list(), client.projects.count()
            )
            return projects, count, time.monotonic() - started

    projects, count, elapsed = asyncio.run(scenario())
    assert len(projects) == 1
    assert count == 1
    assert elapsed < 0.55  # two 0.3s calls in parallel, not in series


def test_iteration_methods_return_a_stream(fake: FakeQATouch) -> None:
    pages = {
        "1": {"data": [{"result_key": "r1"}, {"result_key": "r2"}], "meta": {"last_page": 2}},
        "2": {"data": [{"result_key": "r3"}], "meta": {"current_page": 2, "last_page": 2}},
    }
    fake.add_handler(
        "GET",
        "/testRunResults/DEMO/vw8Ml",
        lambda request: (200, pages[request.param("page") or "1"]),
    )

    async def scenario() -> tuple[list[str], list[str]]:
        async with make(fake) as client:
            stream = client.testruns.iter_results("DEMO", "vw8Ml")
            assert isinstance(stream, AsyncStream)
            collected = [str(item["result_key"]) for item in await stream]
            streamed = [
                str(item["result_key"])
                async for item in client.testruns.iter_results("DEMO", "vw8Ml")
            ]
            return collected, streamed

    collected, streamed = asyncio.run(scenario())
    assert collected == ["r1", "r2", "r3"]
    assert streamed == ["r1", "r2", "r3"]


def test_a_stream_surfaces_api_errors(fake: FakeQATouch) -> None:
    fake.add("GET", "/testRunResults/DEMO/missing", {"error": "nope"}, status=404)

    async def scenario() -> None:
        async with make(fake) as client:
            async for _ in client.testruns.iter_results("DEMO", "missing"):
                pass

    with pytest.raises(QATouchAPIError):
        asyncio.run(scenario())


def test_a_stream_can_be_left_early(fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/vw8Ml",
        {"data": [{"result_key": "r1"}, {"result_key": "r2"}], "meta": {"last_page": 1}},
    )

    async def scenario() -> str:
        async with make(fake) as client:
            async for result in client.testruns.iter_results("DEMO", "vw8Ml"):
                return str(result["result_key"])
        return ""

    assert asyncio.run(scenario()) == "r1"


def test_validation_errors_come_through_the_await(fake: FakeQATouch) -> None:
    async def scenario() -> None:
        async with make(fake) as client:
            await client.testcases.get_list("DEMO", module_key="M1", requirement_key="R1")

    with pytest.raises(QATouchValidationError):
        asyncio.run(scenario())


def test_flows_and_statuses_are_available(fake: FakeQATouch) -> None:
    fake.add(
        "GET",
        "/testRunResults/DEMO/vw8Ml",
        {
            "data": [
                {"result_key": "r1", "status": "Passed"},
                {"result_key": "r2", "status": "Failed"},
            ],
            "meta": {"last_page": 1},
        },
    )

    async def scenario() -> typing.Any:
        async with make(fake) as client:
            return await client.flows.report_run("DEMO", "vw8Ml")

    report = asyncio.run(scenario())
    assert report["total"] == 2
    assert report["pass_rate"] == 50.0


def test_request_ping_and_stats(fake: FakeQATouch) -> None:
    fake.add("GET", "/count/allProjects", {"count": 2})
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])

    async def scenario() -> typing.Any:
        async with make(fake) as client:
            pinged = await client.ping()
            payload = await client.request("GET", "count/allProjects")
            stats = await client.stats()
            return pinged, payload, stats["domain"]

    pinged, payload, domain = asyncio.run(scenario())
    assert pinged is True
    assert payload == {"count": 2}
    assert domain == "acme"


def test_close_is_idempotent_and_closes_the_pool(fake: FakeQATouch) -> None:
    async def scenario() -> None:
        client = make(fake)
        await client.close()
        await client.close()

    asyncio.run(scenario())


def test_the_sync_client_is_reachable(fake: FakeQATouch) -> None:
    fake.add("GET", "/getAllProjects", [{"project_key": "DEMO"}])

    async def scenario() -> typing.Any:
        async with make(fake) as client:
            return client.sync.projects.get_list()

    assert asyncio.run(scenario())[0]["project_key"] == "DEMO"


def test_repr_names_the_domain_and_the_pool(fake: FakeQATouch) -> None:
    async def scenario() -> str:
        async with make(fake, max_workers=3) as client:
            return repr(client)

    described = asyncio.run(scenario())
    assert "acme" in described
    assert "max_workers=3" in described


def test_unknown_attributes_raise(fake: FakeQATouch) -> None:
    async def scenario() -> None:
        async with make(fake) as client:
            client.projects.not_a_method()

    with pytest.raises(AttributeError):
        asyncio.run(scenario())
