"""Render docs/gallery.png (finished pictures) for the README from the prebuilt cache."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from zenpaint.pictures import BUILTIN_BY_ID, load_puzzle  # noqa: E402
from zenpaint.puzzle import render  # noqa: E402

PICKS = ["lake_sunset", "owl", "mandala_3", "lighthouse", "koi_pond", "zen_leaf", "peacock", "tangle_tiles"]
TILE = 360


def main(cache: Path) -> None:
    sheet = Image.new("RGB", (TILE * 4 + 50, TILE * 2 + 30), (244, 241, 236))
    for i, pid in enumerate(PICKS):
        puzzle = load_puzzle(BUILTIN_BY_ID[pid], cache)
        img = Image.fromarray(render(puzzle, puzzle.new_painted(), finished=True, texture=True))
        img.thumbnail((TILE, TILE), Image.LANCZOS)
        x = 10 + (i % 4) * (TILE + 10) + (TILE - img.width) // 2
        y = 10 + (i // 4) * (TILE + 10) + (TILE - img.height) // 2
        sheet.paste(img, (x, y))
    out = ROOT / "docs" / "gallery.png"
    out.parent.mkdir(exist_ok=True)
    sheet.save(out, optimize=True)
    print("written", out, sheet.size)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "cache")
