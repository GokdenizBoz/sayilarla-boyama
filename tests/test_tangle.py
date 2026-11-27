import numpy as np
import pytest

from zenpaint.tangle import (
    Canvas,
    bricks,
    chevron,
    cross,
    curls,
    dots,
    echo,
    hex_rgb,
    hexes,
    rays,
    rings,
    scales,
    stripes,
    voronoi,
    waves,
    web,
)

PALETTE = ["#000000", "#FF0000", "#00FF00", "#0000FF"]


def keys_for(pattern, size: int = 60) -> np.ndarray:
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    mask = np.ones((size, size), dtype=bool)
    return pattern(xx[mask], yy[mask], mask)


def test_hex_rgb() -> None:
    assert hex_rgb("#FF8000") == (255, 128, 0)


def test_stripes_split_into_bands() -> None:
    assert np.unique(keys_for(stripes(10))).size == 6


@pytest.mark.parametrize(
    "pattern",
    [
        waves(10, 3, 30), rings(30, 30, 8), rays(30, 30, 8), web(30, 30, 10, 6, 2), hexes(8),
        scales(8), voronoi(12), echo(6), chevron(8, 30), dots(15, 5), bricks(20, 10),
        cross(stripes(10), stripes(10, 0)), curls(30, 5),
    ],
)
def test_patterns_make_many_cells(pattern) -> None:
    keys = keys_for(pattern)
    assert keys.shape == (3600,)
    assert np.unique(keys).size >= 4


def test_fill_seq_gives_neighbors_different_colors() -> None:
    cv = Canvas(60, 60, PALETTE, scale=1)
    cv.fill(cv.full(), stripes(10), [1, 2])
    assert cv.colors[1:] == [1, 2, 1, 2, 1, 2]


def test_fill_gradient_follows_shade() -> None:
    cv = Canvas(60, 60, PALETTE, scale=1)
    cv.fill(cv.full(), cross(stripes(10), stripes(30, 0)), [1, 2, 3], "gradient", shade=stripes(10))
    top = cv.colors[cv.cells[0, 0]], cv.colors[cv.cells[0, 59]]
    bottom = cv.colors[cv.cells[59, 0]]
    assert top == (1, 1)
    assert bottom == 3


def test_wobble_bends_straight_lines_but_keeps_cells() -> None:
    cv = Canvas(200, 200, PALETTE, seed=3, scale=1)
    cv.fill(cv.full(), stripes(40, 0), [1, 2])
    before = cv.cells.copy()
    cv.wobble(amp=4, wavelength=80)
    assert set(np.unique(cv.cells)) == set(np.unique(before))
    changed = (cv.cells != before).mean()
    assert 0.005 < changed < 0.2
    border_cols = [np.nonzero(np.diff(cv.cells[y]) != 0)[0][0] for y in range(0, 200, 10)]
    assert len(set(border_cols)) > 2, "the first stripe border is no longer a straight line"


def test_canvas_build_and_border() -> None:
    cv = Canvas(120, 120, PALETTE, seed=1)
    cv.solid(cv.full(), 0)
    inner = cv.border(cv.circle(60, 60, 50), 8, [1, 2], rays(60, 60, 8))
    cv.fill(inner, voronoi(15, seed=2), [1, 2, 3], "random")
    p = cv.build(min_area=20)
    assert p.region_count > 10
    assert p.width == 240 and p.height == 240, "default canvas draws at 2x resolution"
