"""HTTP wrapper around :class:`pyqatouch.fake.store.Store`, standard library only."""

from __future__ import annotations

import argparse
import errno
import json
import os
import re
import sys
import threading
import time
import typing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from pyqatouch.fake.seed import build
from pyqatouch.fake.store import Store

API_PREFIX = "/api/v1"

ENV_HOST = "PYQATOUCH_FAKE_HOST"
ENV_PORT = "PYQATOUCH_FAKE_PORT"
ENV_TOKEN = "PYQATOUCH_FAKE_TOKEN"
ENV_DOMAIN = "PYQATOUCH_FAKE_DOMAIN"
ENV_SEED = "PYQATOUCH_FAKE_SEED"
ENV_RATE_LIMIT = "PYQATOUCH_FAKE_RATE_LIMIT"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
DEFAULT_TOKEN = "demo-token"
DEFAULT_DOMAIN = "demo"


class FakeServer:
    """A running fake. ``server.url`` is what to put in ``QATOUCH_BASE_URL``.

    ``port=0`` picks a free port, which is what tests and ``pyqatouch demo`` use.
    ``token`` and ``domain`` are checked against the ``api-token`` and ``domain``
    headers; pass ``None`` to accept anything. ``rate_limit`` (requests per
    minute, ``0`` for none) answers ``429`` with ``Retry-After`` past it.
    """

    def __init__(
        self,
        *,
        host: str = DEFAULT_HOST,
        port: int = 0,
        token: str | None = DEFAULT_TOKEN,
        domain: str | None = DEFAULT_DOMAIN,
        seed: bool = True,
        rate_limit: int = 0,
        verbose: bool = False,
    ) -> None:
        self.verbose = verbose
        self.store: Store = build() if seed else Store()
        self.token = token
        self.domain = domain
        self.seeded = seed
        self.rate_limit = rate_limit
        self.requests: list[tuple[str, str]] = []
        self._window: list[float] = []
        self._lock = threading.Lock()
        handler = type("Handler", (_Handler,), {"fake": self})
        self._server = ThreadingHTTPServer((host, port), handler)
        self._thread: threading.Thread | None = None
        self._serving = False

    # -- lifecycle ------------------------------------------------------
    @property
    def host(self) -> str:
        return str(self._server.server_address[0])

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}{API_PREFIX}/"

    def start(self) -> FakeServer:
        self._serving = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def serve_forever(self) -> None:
        self._serving = True
        self._server.serve_forever()

    def stop(self) -> None:
        if self._serving:
            self._server.shutdown()
        self._server.server_close()
        if self._thread:
            self._thread.join(timeout=5)

    def reset(self) -> None:
        """Throw away what was written and go back to the starting data."""
        with self._lock:
            self.store = build() if self.seeded else Store()
            self.requests.clear()

    def __enter__(self) -> FakeServer:
        return self.start()

    def __exit__(self, *exc: object) -> None:
        self.stop()

    # -- request handling ----------------------------------------------
    def throttled(self) -> float | None:
        """Seconds to wait if the caller is over the limit, else ``None``."""
        if not self.rate_limit:
            return None
        now = time.monotonic()
        with self._lock:
            self._window = [t for t in self._window if now - t < 60]
            if len(self._window) >= self.rate_limit:
                return max(1.0, 60 - (now - self._window[0]))
            self._window.append(now)
        return None

    def dispatch(
        self,
        method: str,
        path: str,
        query: dict[str, list[str]],
        headers: dict[str, str],
        body: bytes,
    ) -> tuple[int, typing.Any, dict[str, str]]:
        if path in ("/", "/health", "/healthz"):
            return 200, {"status": "ok", "service": "pyqatouch-fake", "seeded": self.seeded}, {}
        if method == "POST" and path == "/__reset":
            self.reset()
            return 200, {"status": "reset"}, {}
        if not path.startswith(API_PREFIX + "/"):
            return 404, {"success": False, "message": f"unknown path {path}"}, {}

        if self.token is not None and headers.get("api-token") != self.token:
            return 401, {"success": False, "message": "Invalid or missing api-token"}, {}
        if self.domain is not None and headers.get("domain", "").split(".")[0] != self.domain:
            return 401, {"success": False, "message": "Unknown domain"}, {}

        wait = self.throttled()
        if wait is not None:
            return (
                429,
                {"success": False, "message": "Too many requests"},
                {"Retry-After": str(int(wait))},
            )

        route = path[len(API_PREFIX) + 1 :]
        params = {k: list(v) for k, v in query.items()}
        files = 0
        content_type = headers.get("content-type", "")
        if body:
            if "multipart/form-data" in content_type:
                files = len(re.findall(rb'filename="', body))
                for name, value in re.findall(
                    rb'name="([^"]+)"\r\n\r\n(.*?)\r\n--', body, flags=re.S
                ):
                    params.setdefault(name.decode(), []).append(value.decode("utf-8", "replace"))
            elif "json" in content_type:
                try:
                    data = json.loads(body)
                except ValueError:
                    data = {}
                if isinstance(data, dict):
                    for name, value in data.items():
                        params.setdefault(name, []).append(
                            value if isinstance(value, str) else json.dumps(value)
                        )
            else:
                for name, values in parse_qs(body.decode("utf-8", "replace")).items():
                    params.setdefault(name, []).extend(values)
        with self._lock:
            self.requests.append((method, "/" + route))
            status, payload = self.store.handle(method, route, params, files=files)
        return status, payload, {}


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    fake: FakeServer

    def _respond(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(length) if length else b""
        headers = {k.lower(): v for k, v in self.headers.items()}
        status, payload, extra = self.fake.dispatch(
            self.command, parsed.path, parse_qs(parsed.query, keep_blank_values=True), headers, body
        )
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        for name, value in extra.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = _respond  # noqa: N815

    def log_message(self, fmt: str, *args: typing.Any) -> None:
        if not self.fake.verbose:
            return
        print(f"{self.command:<6} {self.path}", flush=True)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "demo"}


def main(argv: typing.Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m pyqatouch.fake",
        description="Serve a local fake QA Touch API, seeded with demo data.",
    )
    parser.add_argument("--host", default=os.environ.get(ENV_HOST, DEFAULT_HOST))
    parser.add_argument("--port", type=int, default=int(os.environ.get(ENV_PORT) or DEFAULT_PORT))
    parser.add_argument("--token", default=os.environ.get(ENV_TOKEN, DEFAULT_TOKEN))
    parser.add_argument("--domain", default=os.environ.get(ENV_DOMAIN, DEFAULT_DOMAIN))
    parser.add_argument(
        "--empty", action="store_true", help="start with no data instead of the demo"
    )
    parser.add_argument("--rate-limit", type=int, default=int(os.environ.get(ENV_RATE_LIMIT) or 0))
    args = parser.parse_args(argv)

    seed = not args.empty and _env_bool(ENV_SEED, True)
    try:
        server = FakeServer(
            host=args.host,
            port=args.port,
            token=args.token or None,
            domain=args.domain or None,
            seed=seed,
            rate_limit=args.rate_limit,
            verbose=True,
        )
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        print(f"port {args.port} is in use, pick another with --port", file=sys.stderr)
        return 2
    print(f"pyqatouch fake QA Touch on http://{server.host}:{server.port}{API_PREFIX}/", flush=True)
    print(
        f"  domain={server.domain or '(any)'}  api-token={server.token or '(any)'}  seeded={seed}",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")
    finally:
        server.stop()
    return 0
