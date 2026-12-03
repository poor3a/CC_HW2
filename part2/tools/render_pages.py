"""Render the published page, keeping the tracked HTML unchanged."""

import html
import os
from pathlib import Path

source = Path("part2/site/index.html").read_text(encoding="utf-8")
if source.count("__VERSION__") != 1:
    raise SystemExit("Expected exactly one version placeholder")
target = Path("pages-output/index.html")
target.parent.mkdir(exist_ok=True)
target.write_text(
    source.replace("__VERSION__", html.escape(os.environ["VERSION"])),
    encoding="utf-8",
)
