"""Build the static demo: the shipped page plus the Python code it runs in the browser.

    uv run python -m scripts.build_site
    python -m http.server -d _site
"""

from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# GitHub Pages serves the site from a subfolder, so absolute links would miss.
REWRITES = {
    '<link rel="stylesheet" href="/style.css">': '<link rel="stylesheet" href="style.css">',
    '<script src="/app.js"></script>': (
        '<script src="browser-api.js"></script>\n<script src="app.js"></script>'
    ),
}


def build(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    for old, new in REWRITES.items():
        if page.count(old) != 1:
            raise SystemExit(f"web/index.html no longer contains exactly one {old}")
        page = page.replace(old, new)
    (out / "index.html").write_text(page, encoding="utf-8")

    for source in [ROOT / "web" / "app.js", ROOT / "web" / "style.css", *(ROOT / "site").iterdir()]:
        shutil.copy(source, out / source.name)

    with zipfile.ZipFile(out / "connect4.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for source in sorted((ROOT / "src" / "connect4").glob("*.py")):
            archive.write(source, source.relative_to(ROOT).as_posix())
        archive.write(ROOT / "models" / "evaluator.npz", "models/evaluator.npz")


if __name__ == "__main__":  # pragma: no cover - entry point
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site")
