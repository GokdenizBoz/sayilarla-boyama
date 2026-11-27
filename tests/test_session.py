import numpy as np

from zenpaint.puzzle import build_puzzle_from_cells
from zenpaint.session import PaintSession

PALETTE = [(0, 0, 255), (255, 255, 0)]


def make_puzzle():
    # four vertical stripes alternating colors 0,1,0,1 plus a small square of color 0
    cells = np.zeros((40, 80), dtype=np.int32)
    for k in range(4):
        cells[:, k * 20:(k + 1) * 20] = k
    cells[2:8, 22:28] = 4
    return build_puzzle_from_cells(cells, [0, 1, 0, 1, 0], PALETTE)


def ids_of(p, color):
    return [r.id for r in p.regions if r.color_index == color]


def test_paint_only_matching_color() -> None:
    p = make_puzzle()
    s = PaintSession(p)
    zero, one = ids_of(p, 0), ids_of(p, 1)
    assert not s.paint(one[0], 0)
    assert s.paint(zero[0], 0)
    assert not s.paint(zero[0], 0), "already painted"
    assert s.order == [zero[0]]


def test_stroke_is_undone_as_one_step() -> None:
    p = make_puzzle()
    s = PaintSession(p)
    zero = ids_of(p, 0)
    s.begin_stroke()
    for rid in zero:
        s.paint(rid, 0)
    s.end_stroke()
    one = ids_of(p, 1)[0]
    s.paint(one, 1)  # single click outside a stroke is its own step
    assert s.undo() == [one]
    assert sorted(s.undo()) == sorted(zero)
    assert not s.painted.any()
    assert s.order == []
    assert s.undo() == []


def test_restore_order_and_completion() -> None:
    p = make_puzzle()
    all_ids = [r.id for r in p.regions]
    s = PaintSession(p, list(reversed(all_ids)) + [999, all_ids[0]])
    assert s.complete
    assert s.order == list(reversed(all_ids))
    assert s.strokes == [], "restored paint cannot be undone"


def test_next_color_skips_finished_colors() -> None:
    p = make_puzzle()
    s = PaintSession(p)
    for rid in ids_of(p, 0):
        s.paint(rid, 0)
    assert s.remaining(0) == 0
    assert s.next_color(0) == 1


def test_hint_starts_with_smallest_and_cycles() -> None:
    p = make_puzzle()
    s = PaintSession(p)
    zero = ids_of(p, 0)
    smallest = min(zero, key=lambda r: p.regions[r - 1].label_radius)
    first = s.hint(0)
    assert first == smallest
    seen = {first}
    for _ in range(len(zero) - 1):
        seen.add(s.hint(0))
    assert seen == set(zero)
    for rid in zero:
        s.paint(rid, 0)
    assert s.hint(0) is None
