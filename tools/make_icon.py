"""Create assets/icon.png and assets/icon.ico from a finished mandala."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from zenpaint.puzzle import render  # noqa: E402
from zenpaint.scenes.patterns import mandala_3  # noqa: E402


def main() -> None:
    puzzle = mandala_3().build(min_area=200)
    image = Image.fromarray(render(puzzle, puzzle.new_painted(), finished=True))
    size = min(image.size)
    image = image.crop((0, 0, size, size)).resize((512, 512), Image.LANCZOS)
    mask = Image.new("L", (512, 512), 0)
    ImageDraw.Draw(mask).ellipse((8, 8, 504, 504), fill=255)
    icon = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    icon.paste(image, (0, 0), mask)
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    icon.resize((256, 256), Image.LANCZOS).save(assets / "icon.png")
    icon.save(assets / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    print("icon written:", assets / "icon.ico", np.asarray(icon).shape)


if __name__ == "__main__":
    main()
