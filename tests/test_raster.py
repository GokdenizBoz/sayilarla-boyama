from pathlib import Path

import numpy as np
from PIL import Image

from zenpaint.puzzle import OUTLINE, build_puzzle_from_cells
from zenpaint.raster import export_png, line_px, render_view

PALETTE = [(0, 0, 255), (255, 255, 0)]


def two_halves():
    cells = np.zeros((40, 40), dtype=np.int32)
    cells[:, 20:] = 1
    return build_puzzle_from_cells(cells, [0, 1], PALETTE, line_width=2)


def test_render_view_draws_crisp_border_at_any_zoom() -> None:
    p = two_halves()
    shown = np.ones(p.region_count + 1, dtype=bool)
    fill, line = p.state_luts(shown, None, False)
    for zoom in (1.0, 4.0, 8.0):
        out = render_view(p, fill, line, 0, 0, zoom, int(40 * zoom), 8)
        row = out[4, :, :3].astype(int)
        left, right = row[2], row[-3]
        assert tuple(left) == PALETTE[0] and tuple(right) == PALETTE[1]
        far_a = np.abs(row - np.array(PALETTE[0])).sum(axis=1) > 120
        far_b = np.abs(row - np.array(PALETTE[1])).sum(axis=1) > 120
        dark = np.nonzero(far_a & far_b)[0]
        assert dark.size > 0, "a line is drawn on the border"
        assert abs(dark.mean() - 20 * zoom) < 2 * zoom, "line sits on the border"
        assert dark.size <= line_px(zoom) + 3, "line width follows the screen size, not the zoom"


def test_render_view_outside_is_transparent() -> None:
    p = two_halves()
    fill, line = p.state_luts(p.new_painted(), None, False)
    out = render_view(p, fill, line, -10, 0, 1.0, 20, 4)
    assert (out[:, :10, 3] == 0).all() and (out[:, 10:, 3] == 255).all()
    assert tuple(out[0, 12, :3]) == (255, 255, 255)
    assert tuple(line[1]) == OUTLINE


def test_export_png_is_4k(tmp_path: Path) -> None:
    p = two_halves()
    path = export_png(p, tmp_path / "sub" / "pic.png", long_side=800)
    with Image.open(path) as img:
        assert img.size == (800, 800)
        px = np.asarray(img.convert("RGB"))
    # paper grain shifts colors slightly
    assert abs(int(px[400, 100, 2]) - 255) < 35
    assert abs(int(px[400, 700, 0]) - 255) < 35
