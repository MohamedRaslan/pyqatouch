import json
import urllib

from httpx import Response


def print_response(res: Response) -> None:
    req = res.request
    print(
        "{}\n{}\r\n{}\r\n\r\n{}".format(
            "-----------Request-----------",
            req.method + " " + urllib.parse.unquote(str(req.url)),
            "\r\n".join("{}: {}".format(k, v) for k, v in req.headers.items()),
            req.content.decode("utf-8"),
        )
    )

    try:
        print(
            "{}\n{}\r\n{}\r\n\r\n{}".format(
                "-----------Response-----------",
                json.dumps(json.loads(res.text), indent=4),
                "\r\n".join("{}: {}".format(k, v) for k, v in res.headers.items()),
                req.content.decode("utf-8"),
            )
        )
    except Exception:
        print(
            "{}\n{}\r\n{}\r\n\r\n{}".format(
                "-----------Response-----------",
                res.text,
                "\r\n".join("{}: {}".format(k, v) for k, v in res.headers.items()),
                req.content.decode("utf-8"),
            )
        )
