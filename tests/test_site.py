"""The static demo: the page must find its files, and the bridge must reach the real app."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

from scripts.build_site import build

BRIDGE = Path(__file__).resolve().parents[1] / "site" / "bridge.py"

# Pyodide allows `await` at the top level of a script; this asks CPython to.
RUN_BRIDGE = """
import ast, asyncio, json, sys

async def main():
    scope = {}
    source = open(sys.argv[1], encoding="utf-8").read()
    await eval(compile(source, "bridge.py", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), scope)
    request = scope["request"]
    status, text = await request("POST", "/api/games", '{"skill": 0}')
    game = json.loads(text)["game"]["id"]
    print(status)
    for column in (3, 99):
        print((await request("POST", f"/api/games/{game}/moves", json.dumps({"column": column})))[0])
    print((await request("GET", "/api/history?limit=5", None))[0])

asyncio.run(main())
"""


def test_the_built_page_only_points_at_files_that_were_built(tmp_path: Path):
    build(tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'href="/' not in page
    assert 'src="/' not in page
    assert page.index("browser-api.js") < page.index('"app.js"')
    for name in ("app.js", "style.css", "browser-api.js", "worker.mjs", "bridge.py"):
        assert (tmp_path / name).stat().st_size > 0
    with zipfile.ZipFile(tmp_path / "connect4.zip") as archive:
        assert {"src/connect4/api.py", "models/evaluator.npz"} <= set(archive.namelist())


def test_the_bridge_answers_like_the_server_without_threads():
    run = subprocess.run(  # noqa: S603 -- our own code and file
        [sys.executable, "-c", RUN_BRIDGE, str(BRIDGE)],
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert run.stdout.split() == ["200", "200", "422", "200"], run.stderr
