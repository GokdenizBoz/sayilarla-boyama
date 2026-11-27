"""Resolution-independent rendering.

Outlines are drawn from the puzzle's edge-distance field with bilinear
interpolation and anti-aliasing, so they stay smooth at any zoom level and
in 4K exports, while the region map itself keeps a modest size.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .puzzle import Puzzle, paper_texture


def line_px(zoom: float) -> float:
    """Outline thickness on screen: grows gently with zoom, never hairline."""
    return max(1.1, 3.2 * zoom**0.5)


def _axis(start: float, count: int, zoom: float, size: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Sample positions along one axis: nearest index, bilinear pair + weight, inside mask."""
    pos = start + (np.arange(count, dtype=np.float32) + 0.5) / zoom
    inside = (pos >= 0) & (pos < size)
    nearest = np.clip(pos.astype(np.int64), 0, size - 1)
    u = np.clip(pos - 0.5, 0, size - 1)
    i0 = np.floor(u).astype(np.int64)
    i1 = np.minimum(i0 + 1, size - 1)
    return nearest, i0, i1, (u - i0).astype(np.float32), inside


def _bilinear(field: np.ndarray, ax: tuple, ay: tuple) -> np.ndarray:
    _, x0, x1, fx, _ = ax
    _, y0, y1, fy, _ = ay
    top = field[y0[:, None], x0[None, :]].astype(np.float32) * (1 - fx) + field[y0[:, None], x1[None, :]] * fx
    bot = field[y1[:, None], x0[None, :]].astype(np.float32) * (1 - fx) + field[y1[:, None], x1[None, :]] * fx
    return top * (1 - fy)[:, None] + bot * fy[:, None]


def render_view(
    puzzle: Puzzle,
    fill_lut: np.ndarray,
    line_lut: np.ndarray,
    x0: float,
    y0: float,
    zoom: float,
    width: int,
    height: int,
    texture: bool = False,
    line_width: float | None = None,
) -> np.ndarray:
    """Render a (height, width, 4) RGBA view whose top-left is picture point (x0, y0).

    zoom is screen pixels per picture pixel; pixels outside the picture are transparent.
    """
    h, w = puzzle.labels.shape
    ax = _axis(x0, width, zoom, w)
    ay = _axis(y0, height, zoom, h)
    labels = puzzle.labels
    _, xa, xb, fx, _ = ax
    _, ya, yb, fy, _ = ay
    # Blend the four surrounding pixels for both fill and line colors, so neither
    # color borders nor the two halves of an outline show a pixel staircase.
    wx = fx[None, :, None]
    wy = fy[:, None, None]
    l00 = labels[ya[:, None], xa[None, :]]
    l01 = labels[ya[:, None], xb[None, :]]
    l10 = labels[yb[:, None], xa[None, :]]
    l11 = labels[yb[:, None], xb[None, :]]

    def blend(lut: np.ndarray) -> np.ndarray:
        top = lut[l00] * (1 - wx) + lut[l01] * wx
        bottom = lut[l10] * (1 - wx) + lut[l11] * wx
        return (top * (1 - wy) + bottom * wy).astype(np.float32)

    fill = blend(fill_lut)
    line = blend(line_lut)
    dist = _bilinear(puzzle.edge_dist, ax, ay) / 16.0
    half = (line_width if line_width is not None else line_px(zoom)) / (2 * zoom)
    alpha = np.clip((half - dist) * zoom + 0.5, 0.0, 1.0)[..., None]
    rgb = fill + (line - fill) * alpha
    if texture:
        rgb *= paper_texture((h, w))[ay[0][:, None], ax[0][None, :]][..., None]
    out = np.empty((height, width, 4), dtype=np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = np.where(ay[4][:, None] & ax[4][None, :], 255, 0)
    return out


def export_png(
    puzzle: Puzzle,
    path: Path,
    long_side: int = 3840,
    chunk_rows: int = 256,
) -> Path:
    """Save the finished picture as a high-resolution PNG (4K by default)."""
    fill, line = puzzle.state_luts(np.ones(puzzle.region_count + 1, dtype=bool), None, True)
    zoom = long_side / max(puzzle.width, puzzle.height)
    out_w, out_h = round(puzzle.width * zoom), round(puzzle.height * zoom)
    image = np.empty((out_h, out_w, 3), dtype=np.uint8)
    for top in range(0, out_h, chunk_rows):
        rows = min(chunk_rows, out_h - top)
        part = render_view(puzzle, fill, line, 0.0, top / zoom, zoom, out_w, rows, texture=True, line_width=max(2.0, 2.2 * zoom))
        image[top:top + rows] = part[..., :3]
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(image).save(path, optimize=False, compress_level=6)
    return path
