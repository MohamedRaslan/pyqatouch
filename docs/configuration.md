# Configuration reference

Every value pyqatouch reads, where it reads it from, what it defaults to, and
what happens when it is missing. If a value is not on this page, pyqatouch does
not read it.

## Where a value can come from

For the connection (domain, token, base URL, rate limit, profile), the first
source that has a value wins:

1. an argument: `QATouch(domain=...)` in Python, `--domain` on the CLI;
2. the process environment (`QATOUCH_*`);
3. a `.env` file: `.env` in the current directory, or the file named by
   `--env-file`;
4. the selected profile in the config file.

Only the five `QATOUCH_*` connection variables are read from a `.env` file. The
`PYQATOUCH_*` logging variables are read from the real environment only.

## Connection

| variable | CLI flag | default | what it does | when it is missing |
| --- | --- | --- | --- | --- |
| `QATOUCH_DOMAIN` | `--domain` | none | your QA Touch subdomain. `acme`, `acme.qatouch.com` and `https://acme.qatouch.com/` all mean `acme` | **error**: "no QA Touch domain configured", CLI exit `2`, `QATouchConfigError` in Python |
| `QATOUCH_API_TOKEN` | `--api-token` | none | the API key from *User, Edit profile, Generate API Key*. Sent as the `api-token` header | **error**: "no QA Touch api-token configured", CLI exit `2` |
| `QATOUCH_BASE_URL` | `--base-url` | `https://api.qatouch.com/api/v1/` | where requests go. Point it at the [local fake](local-fake.md) or a proxy. A missing trailing slash is added | the public QA Touch API is used |
| `QATOUCH_RATE_LIMIT` | `--rate-limit` | `50` | requests per minute the client allows itself. `0` turns the limiter off. A `429` from the API still slows the client down | `50` per minute. A value that is not a whole number is an error, CLI exit `2` |
| `QATOUCH_PROFILE` | `--profile` | the file's `default_profile`, else `default` | which profile of the config file to read | the default profile is used |

Two more CLI-only connection flags: `--timeout` (seconds per request, default
`30`) and `--max-retries` (retries on `429` and `5xx`, default `2`). In Python
these are the `timeout=` and `max_retries=` arguments of `QATouch(...)`, plus
`backoff_factor=` (default `0.5`).

## Config file

| setting | default | what it does |
| --- | --- | --- |
| `PYQATOUCH_CONFIG` (env) or `--config` | `$XDG_CONFIG_HOME/pyqatouch/config.json`, else `~/.config/pyqatouch/config.json` | where the file lives |
| `XDG_CONFIG_HOME` (env) | `~/.config` | base directory used when `PYQATOUCH_CONFIG` is not set |

A missing file is fine and reads as empty. A file that is not valid JSON is an
error (exit `2`). Create one with `pyqatouch config init`, which prompts for the
token without echoing it and writes the file readable by you only.

```json
{
  "default_profile": "acme",
  "profiles": {
    "acme": {
      "domain": "acme",
      "api_token": "xxxxxxxx",
      "base_url": "https://api.qatouch.com/api/v1/",
      "rate_limit": 50
    }
  }
}
```

`base_url` and `rate_limit` are optional. `pyqatouch config show` prints what
resolved, with the token redacted, and `pyqatouch config path` prints the file.

## Logging

| variable | default | what it does |
| --- | --- | --- |
| `PYQATOUCH_ENABLE_LOGGING` | off | `true`, `1`, `yes` or `on` makes the client log to stderr as soon as a `QATouch` is created. Off means silent. The CLI's `-v` turns on debug logging by itself |
| `PYQATOUCH_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`. `-v` forces `DEBUG` |
| `PYQATOUCH_LOG_FORMAT` | `%(asctime)s %(levelname)-8s %(name)s: %(message)s` | a standard `logging` format string |
| `PYQATOUCH_INCLUDE_EXTERNAL_LOGS` | off | also show `httpx` and `httpcore` at the same level |

None of these are required. Tokens are never logged.

## Exit codes

| code | meaning |
| --- | --- |
| `0` | success, and for `flows report` a fully green run |
| `1` | the API said no, or `flows report` found a red run |
| `2` | bad input: missing credentials, a rejected flag, a file that is not there |
| `130` | interrupted |

## The local fake

These configure `python -m pyqatouch.fake` and the Docker Compose service, not
the client. See [Local fake and Docker Compose](local-fake.md).

| variable | default | what it does | when it is missing |
| --- | --- | --- | --- |
| `PYQATOUCH_FAKE_HOST` | `127.0.0.1` (`0.0.0.0` in the image) | interface to listen on | loopback only |
| `PYQATOUCH_FAKE_PORT` | `8080` | port to listen on | `8080` |
| `PYQATOUCH_FAKE_TOKEN` | `demo-token` | the `api-token` header the fake accepts. Empty accepts any token | `demo-token` |
| `PYQATOUCH_FAKE_DOMAIN` | `demo` | the `domain` header the fake accepts. Empty accepts any domain | `demo` |
| `PYQATOUCH_FAKE_SEED` | `true` | `false`, `0` or `no` starts with no data at all | demo data is loaded |
| `PYQATOUCH_FAKE_RATE_LIMIT` | `0` | requests per minute before the fake answers `429` with `Retry-After`. `0` is unlimited | unlimited |
| `PYQATOUCH_FAKE_PUBLISHED_PORT` | `8080` | Compose only: the port on your machine | `8080` |

The `--host`, `--port`, `--token`, `--domain`, `--empty` and `--rate-limit`
flags of `python -m pyqatouch.fake` override these.

## The pytest plugin

The plugin is a separate package, [pytest-qatouch](https://github.com/MohamedRaslan/pytest-qatouch).
Its options are documented in the plugin's own repository: [pytest-qatouch](https://github.com/MohamedRaslan/pytest-qatouch#readme).
