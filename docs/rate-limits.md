# Rate limits and retries

QA Touch throttles per domain and does not publish a fixed number. The client
therefore keeps its own budget and treats the API's `429` as the authority.

## The bucket

- `rate_limit` (default 50) is requests per minute, and `0` turns client-side
  limiting off.
- The bucket holds `min(rate_limit, 10)` tokens, so a handful of quick calls
  goes through immediately and the rest waits at the sustained rate.
- Waiting happens on the calling thread, and the bucket is shared by every
  thread using the client, so a pool of workers cannot spend the budget twice.

```python
qatouch = QATouch(domain="acme", api_token="...", rate_limit=120)
qatouch.rate_limiter.stats()
# {'rate_per_minute': 120, 'burst': 10, 'requests': 3, 'throttles': 0, ...}
```

## When the API says 429

1. The bucket drains, and every request pauses for `Retry-After` when the API
   sends one, or for the exponential backoff when it does not.
2. The sustained rate halves, down to one request per minute.
3. After a minute without another `429` the rate doubles again, one step at a
   time, until it is back at the configured value.

A `429` is retried for any method, including `POST`, because the server
rejected the request rather than applying it. `5xx` responses are retried for
idempotent methods (`GET`, `HEAD`, `OPTIONS`) only.

`qatouch.stats()` reports what happened:

```python
{
    "domain": "acme",
    "retries": 1,
    "rate_limit": {
        "rate_per_minute": 25,
        "configured_rate_per_minute": 50,
        "throttles": 1,
        "waited_seconds": 2.0,
        "recoveries": 0,
    },
}
```

## Choosing a number

| situation | suggestion |
| --- | --- |
| one CLI command, interactive | leave the default 50 |
| a CI job pushing a few thousand results | 60-120; the bulk endpoints chunk anyway |
| a service polling QA Touch | 30 or lower, and let the 429 handling do the rest |
| a test suite against a fake API | `rate_limit=0` |

## Environment

```shell
export QATOUCH_RATE_LIMIT=30
```

The CLI flag `--rate-limit` and the `QATOUCH_RATE_LIMIT` variable are the same
setting; the flag wins.

## Timeouts

`timeout` (default 30s) is per request. A timeout is a
`QATouchConnectionError`, which is retried like a connection reset.
