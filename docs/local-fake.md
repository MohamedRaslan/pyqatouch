# Local fake and Docker Compose

pyqatouch talks to a QA Touch instance, and you do not always have one: a new
contributor, a CI job, a screen recording, a bug you want to reproduce. The
local fake is a small stateful server that speaks the QA Touch API well enough
for the CLI, the async client and the pytest plugin to run end to end.

It is local only. It never contacts QA Touch, it is not deployed anywhere, and
nothing here is published.

## What it is

- All 48 documented endpoints plus the few undocumented ones the client uses
  (see [API coverage](api-coverage.md)).
- **Stateful.** Create a project, a case, a run, push results, and the next read
  sees them. `POST /__reset` puts the demo data back.
- Checks the `domain` and `api-token` headers, so a wrong token is a real `401`.
- Paginates at 50 rows like the real API, so `--all` and `iter_all` do work.
- Can answer `429` with `Retry-After`, to see the rate limiter react.
- Standard library only.

It is not a copy of QA Touch. Keys are invented, validation is only as strict
as the client needs, and a few responses are simpler than the real ones.

## The demo data

| what | amount |
| --- | --- |
| projects | `PAY` Payments, `SHOP` Shop app, `MOB` Mobile app |
| modules | Checkout, Refunds, Cards, Webhooks (Payments); Catalogue, Basket, Account (Shop); Onboarding, Offline (Mobile) |
| cases | 69 in Payments (so listings paginate), 15 in Shop, 5 in Mobile, each with a code `TR0001`, a module, tags, a mode and steps |
| releases, plans | `2.3.0` and `2.4.0`, plus test plans |
| requirements, defects | a requirements document with three requirements, and four defects |
| runs | `Nightly 2026-12-08` all green, `Nightly 2026-12-09` red (3 failed, 1 blocked, one case that flaps), `Release 2.4 regression` half done, and a Shop smoke run |

The data is invented and identical on every start.

## Without Docker

```shell
uv sync
uv run pyqatouch demo            # a guided tour, then it exits
```

`pyqatouch demo` starts the fake in the same process on a free port and runs
nine steps: doctor, projects, filters, a run summary, a red run (exit `1`) next
to a green one (exit `0`), a dry-run then a real filtered run, a JUnit push, a
JUnit export, and three concurrent async calls. Nothing is left running.

To keep the fake up and use your own commands:

```shell
uv run pyqatouch demo --serve                 # prints the three variables to export
# or, with fixed settings:
uv run python -m pyqatouch.fake --port 8080
```

```shell
export QATOUCH_DOMAIN=demo
export QATOUCH_API_TOKEN=demo-token
export QATOUCH_BASE_URL=http://127.0.0.1:8080/api/v1/
uv run pyqatouch projects list
uv run pyqatouch runs list --project PAY
```

## With Docker Compose

```shell
docker compose up -d fake                  # the fake on http://127.0.0.1:8080
docker compose run --rm cli projects list  # the CLI inside Compose, pointed at it
docker compose run --rm cli runs list --project PAY
docker compose down
```

- `fake` builds the image from the `Dockerfile` and serves the fake. The port is
  published on `127.0.0.1` only.
- `cli` is the same image with `pyqatouch` as its entrypoint and the three
  `QATOUCH_*` variables already pointing at `fake`. Anything after `cli` is a
  `pyqatouch` command.
- From your own shell, use the three exports above with port `8080`.

Change the token, domain, seeding, rate limit or published port with the
`PYQATOUCH_FAKE_*` variables, from your shell or a `.env` file next to
`docker-compose.yml`. The full list is in
[Configuration](configuration.md#the-local-fake).

```shell
PYQATOUCH_FAKE_RATE_LIMIT=5 docker compose up -d fake   # watch the client back off
PYQATOUCH_FAKE_SEED=false docker compose up -d fake     # an empty QA Touch
curl -X POST http://127.0.0.1:8080/__reset              # back to the demo data
```

## In tests

```python
from pyqatouch import QATouch
from pyqatouch.fake import FakeServer

with FakeServer(port=0) as server:           # port 0 picks a free port
    qa = QATouch(domain="demo", api_token="demo-token", base_url=server.url)
    print(qa.projects.count())               # 3
```

`FakeServer(seed=False)` starts empty, `token=None` accepts any token, and
`server.store` is the in-memory data if a test wants to arrange something first.
The project's own suite also keeps `tests/fake_server.py`, a recording fake
where each test registers exactly the response it wants. Use that one to assert
on the requests the client sends, and this one to run a whole workflow.
