"""A tiny stand-in for the QA Touch API.

Tests run against this instead of the network: it records every request so a
test can assert on the exact method, path, query string and body, and it lets
each test register the payload it wants back.
"""

from __future__ import annotations

import json
import threading
import typing
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

API_PREFIX = "/api/v1"


@dataclass
class RecordedRequest:
    """What the client sent, as the fake server saw it."""

    method: str
    path: str
    query: dict[str, list[str]] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""

    @property
    def route(self) -> str:
        """The path with the ``/api/v1`` prefix removed."""
        return self.path[len(API_PREFIX) :] if self.path.startswith(API_PREFIX) else self.path

    def param(self, name: str) -> str | None:
        values = self.query.get(name)
        return values[-1] if values else None

    def params(self, name: str) -> list[str]:
        return list(self.query.get(name, []))

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")


@dataclass
class RawBody:
    """A response body that is sent as-is instead of being JSON encoded."""

    data: bytes
    content_type: str = "application/octet-stream"


Response = tuple[int, typing.Any]
Route = typing.Callable[[RecordedRequest], Response]


class FakeQATouch:
    """A running fake API: ``fake.url`` is the base URL to point the client at."""

    def __init__(self) -> None:
        self.requests: list[RecordedRequest] = []
        self._routes: dict[tuple[str, str], typing.Any] = {}
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.fake = self  # type: ignore[attr-defined]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    # -- lifecycle ------------------------------------------------------
    def start(self) -> FakeQATouch:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    @property
    def url(self) -> str:
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}{API_PREFIX}/"

    # -- routes ---------------------------------------------------------
    def add(
        self,
        method: str,
        route: str,
        payload: typing.Any = None,
        status: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        """Register a fixed response for one route, with optional headers."""
        self._routes[(method.upper(), route)] = (status, payload, dict(headers or {}))

    def add_raw(
        self,
        method: str,
        route: str,
        body: bytes,
        *,
        status: int = 200,
        content_type: str = "application/octet-stream",
        headers: dict[str, str] | None = None,
    ) -> None:
        """Register a route that answers with raw bytes, e.g. a file download."""
        self._routes[(method.upper(), route)] = (
            status,
            RawBody(body, content_type),
            dict(headers or {}),
        )

    def add_handler(self, method: str, route: str, handler: Route) -> None:
        """Register a callable that returns ``(status, payload)``."""
        self._routes[(method.upper(), route)] = handler

    def resolve(self, method: str, route: str, request: RecordedRequest) -> Response:
        entry = self._routes.get((method.upper(), route))
        if entry is None:
            return 404, {"success": False, "message": f"no route for {method} {route}"}
        if callable(entry):
            return entry(request)
        return entry

    # -- assertions -----------------------------------------------------
    def last(self, method: str | None = None) -> RecordedRequest:
        """The most recent request, optionally the most recent one of a method."""
        if method is None:
            return self.requests[-1]
        for request in reversed(self.requests):
            if request.method == method.upper():
                return request
        raise AssertionError(f"no {method} request was made")

    def calls(self, method: str | None = None) -> list[RecordedRequest]:
        if method is None:
            return list(self.requests)
        return [request for request in self.requests if request.method == method.upper()]

    def reset(self) -> None:
        self.requests.clear()


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _respond(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(length) if length else b""
        request = RecordedRequest(
            method=self.command,
            path=parsed.path,
            query=parse_qs(parsed.query, keep_blank_values=True),
            headers={key.lower(): value for key, value in self.headers.items()},
            body=body,
        )
        fake: FakeQATouch = self.server.fake  # type: ignore[attr-defined]
        fake.requests.append(request)
        result = fake.resolve(self.command, request.route, request)
        status, payload = result[0], result[1]
        headers: dict[str, str] = result[2] if len(result) > 2 else {}
        if isinstance(payload, RawBody):
            data = payload.data
            content_type = payload.content_type
        else:
            data = json.dumps(payload if payload is not None else {}).encode("utf-8")
            content_type = "application/json"
        self.send_response(status)
        self.send_header("content-type", content_type)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = _respond
    do_POST = _respond
    do_PATCH = _respond
    do_PUT = _respond
    do_DELETE = _respond

    def log_message(self, *args: typing.Any) -> None:
        return
