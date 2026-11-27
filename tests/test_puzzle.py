import numpy as np
import pytest

from zenpaint.puzzle import BLANK, HIGHLIGHT, OUTLINE, build_puzzle, build_puzzle_from_cells, render

PALETTE = [(0, 0, 255), (255, 255, 0), (0, 255, 0)]


def three_stripes() -> np.ndarray:
    m = np.zeros((30, 30), dtype=np.int32)
    m[:, 10:20] = 1
    m[:, 20:] = 2
    return m


def test_regions_and_numbers() -> None:
    p = build_puzzle(three_stripes(), PALETTE)
    assert p.region_count == 3
    assert sorted(r.number for r in p.regions) == [1, 2, 3]
    for r in p.regions:
        x, y = r.label_pos
        assert p.labels[y, x] == r.id
        assert r.area == 300


def test_same_color_disconnected_areas_are_separate_regions() -> None:
    m = np.zeros((20, 30), dtype=np.int32)
    m[:, 10:20] = 1  # splits color 0 into two areas
    p = build_puzzle(m, PALETTE[:2])
    assert p.region_count == 3
    assert p.total(0) == 2


def test_unused_palette_colors_are_dropped() -> None:
    m = np.zeros((10, 10), dtype=np.int32)
    m[:, 5:] = 2
    p = build_puzzle(m, PALETTE)
    assert p.palette == [PALETTE[0], PALETTE[2]]
    assert sorted(r.color_index for r in p.regions) == [0, 1]


def test_small_regions_are_merged() -> None:
    m = np.zeros((40, 40), dtype=np.int32)
    m[20, 20] = 1
    p = build_puzzle(m, PALETTE, min_area=10)
    assert p.region_count == 1


def test_invalid_index_raises() -> None:
    with pytest.raises(ValueError):
        build_puzzle(np.full((4, 4), 5), PALETTE)


def test_region_at_and_progress() -> None:
    p = build_puzzle(three_stripes(), PALETTE)
    assert p.region_at(25, 5).color_index == 2
    assert p.region_at(-1, 5) is None
    painted = p.new_painted()
    assert p.progress(painted) == 0
    painted[p.region_at(0, 0).id] = True
    assert p.remaining(painted, 0) == 0
    assert p.progress(painted) == pytest.approx(1 / 3)
    painted[1:] = True
    assert p.is_complete(painted)


def test_render_highlight_and_paint() -> None:
    p = build_puzzle(three_stripes(), PALETTE)
    painted = p.new_painted()
    img = render(p, painted, selected=1)
    assert tuple(img[5, 15]) == HIGHLIGHT
    assert tuple(img[5, 5]) == BLANK
    assert tuple(img[5, 10]) == OUTLINE
    painted[p.region_at(5, 5).id] = True
    img = render(p, painted, selected=1)
    assert tuple(img[5, 5]) == PALETTE[0]
    done = render(p, painted, finished=True)
    assert tuple(done[5, 15]) == PALETTE[1]


def test_cells_keep_border_between_same_colored_neighbors() -> None:
    cells = np.zeros((20, 20), dtype=np.int32)
    cells[:, 10:] = 1
    p = build_puzzle_from_cells(cells, [0, 0], PALETTE)
    assert p.region_count == 2
    assert p.total(0) == 2
    assert p.outline[:, 10].all()


def test_cells_split_disconnected_parts_and_merge_tiny_ones() -> None:
    cells = np.zeros((40, 40), dtype=np.int32)
    cells[:, 15:25] = 1  # splits cell 0 into two parts
    cells[5, 5] = 2  # one-pixel speck gets absorbed
    p = build_puzzle_from_cells(cells, [0, 1, 2], PALETTE, min_area=10)
    assert p.region_count == 3
    assert len(p.palette) == 2


def test_bboxes_and_pixel_colors() -> None:
    p = build_puzzle(three_stripes(), PALETTE)
    for r in p.regions:
        ys, xs = p.region_slice(r.id)
        assert (p.labels[ys, xs] == r.id).sum() == r.area
    rid = p.region_at(5, 5).id
    assert p.pixel_color(rid, True, None)[0] == PALETTE[0]
    assert p.pixel_color(rid, False, 0)[0] == HIGHLIGHT
    assert p.pixel_color(rid, False, 1)[0] == BLANK


def test_finished_texture_is_subtle() -> None:
    p = build_puzzle(three_stripes(), PALETTE)
    painted = p.new_painted()
    plain = render(p, painted, finished=True).astype(int)
    grain = render(p, painted, finished=True, texture=True).astype(int)
    diff = np.abs(plain - grain)
    assert 0 < diff.mean() < 12


def test_thin_slivers_are_merged() -> None:
    cells = np.zeros((40, 40), dtype=np.int32)
    cells[:, 20:] = 1
    cells[:, 19:21] = 2  # a 2px sliver between the halves
    kept = build_puzzle_from_cells(cells, [0, 1, 0], PALETTE, line_width=2)
    merged = build_puzzle_from_cells(cells, [0, 1, 0], PALETTE, line_width=2, min_radius=3)
    assert kept.region_count == 3
    assert merged.region_count == 2
    assert min(r.label_radius for r in merged.regions) >= 3


def test_line_width_four_is_thicker() -> None:
    cells = np.zeros((20, 20), dtype=np.int32)
    cells[:, 10:] = 1
    p = build_puzzle_from_cells(cells, [0, 1], PALETTE, line_width=4)
    assert p.outline[10, 8:12].all()


def test_line_width_two_marks_both_sides() -> None:
    cells = np.zeros((10, 10), dtype=np.int32)
    cells[:, 5:] = 1
    thin = build_puzzle_from_cells(cells, [0, 1], PALETTE, line_width=1)
    thick = build_puzzle_from_cells(cells, [0, 1], PALETTE, line_width=2)
    assert thin.outline[:, 4:6].sum() == 10
    assert thick.outline[:, 4:6].sum() == 20
