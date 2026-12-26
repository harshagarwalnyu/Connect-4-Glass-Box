"""Call the FastAPI app directly, without a server or threads. Runs in Pyodide."""

import os
import sys

os.environ["CONNECT4_WARM"] = "0"  # thinking ahead needs a second thread
os.environ["CONNECT4_HISTORY"] = ""  # the browser has no disk to keep games on
sys.path.insert(0, "/app/src")

import fastapi.routing


async def _inline(func, *args, **kwargs):
    return func(*args, **kwargs)


# FastAPI runs plain functions in a thread pool, and a browser has no threads.
fastapi.routing.run_in_threadpool = _inline

from connect4.api import app, lifespan

_running = lifespan(app)
await _running.__aenter__()  # noqa: F704, PLE1142 -- Pyodide allows this at the top level


async def request(method: str, url: str, body: str | None) -> list[object]:
    path, _, query = url.partition("?")
    status = 500
    chunks: list[bytes] = []

    async def receive() -> dict[str, object]:
        return {"type": "http.request", "body": (body or "").encode(), "more_body": False}

    async def send(message: dict[str, object]) -> None:
        nonlocal status
        if message["type"] == "http.response.start":
            status = message["status"]
        else:
            chunks.append(message.get("body", b""))

    await app(
        {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "scheme": "https",
            "method": method, "path": path, "raw_path": path.encode(),
            "query_string": query.encode(), "root_path": "",
            "headers": [(b"content-type", b"application/json")],
            "client": ("browser", 0), "server": ("browser", 443),
        },
        receive,
        send,
    )
    return [status, b"".join(chunks).decode()]
