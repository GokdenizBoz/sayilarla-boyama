"""Painting state of one picture: strokes, undo history and hints (no pygame)."""

from __future__ import annotations

import numpy as np

from .puzzle import Puzzle


class PaintSession:
    def __init__(self, puzzle: Puzzle, order: list[int] | None = None) -> None:
        self.puzzle = puzzle
        self.painted = puzzle.new_painted()
        self.order: list[int] = []  # region ids in the order they were painted
        for rid in order or []:
            if 1 <= rid <= puzzle.region_count and not self.painted[rid]:
                self.painted[rid] = True
                self.order.append(rid)
        self.strokes: list[list[int]] = []
        self._stroke: list[int] | None = None
        self._hint_seen: set[int] = set()

    # ----- painting
    def begin_stroke(self) -> None:
        self.end_stroke()
        self._stroke = []

    def end_stroke(self) -> None:
        if self._stroke:
            self.strokes.append(self._stroke)
        self._stroke = None

    def can_paint(self, region_id: int, color_index: int) -> bool:
        return (
            1 <= region_id <= self.puzzle.region_count
            and not self.painted[region_id]
            and int(self.puzzle.region_colors[region_id]) == color_index
        )

    def paint(self, region_id: int, color_index: int) -> bool:
        """Paint a region if it matches the color; part of the open stroke."""
        if not self.can_paint(region_id, color_index):
            return False
        self.painted[region_id] = True
        self.order.append(region_id)
        if self._stroke is None:
            self.strokes.append([region_id])
        else:
            self._stroke.append(region_id)
        return True

    def undo(self) -> list[int]:
        """Unpaint the last stroke; returns the region ids that were cleared."""
        self.end_stroke()
        if not self.strokes:
            return []
        ids = self.strokes.pop()
        removed = set(ids)
        for rid in ids:
            self.painted[rid] = False
        self.order = [r for r in self.order if r not in removed]
        return ids

    def reset(self) -> None:
        self.painted[:] = False
        self.order.clear()
        self.strokes.clear()
        self._stroke = None

    # ----- queries
    @property
    def complete(self) -> bool:
        return self.puzzle.is_complete(self.painted)

    def remaining(self, color_index: int) -> int:
        return self.puzzle.remaining(self.painted, color_index)

    def next_color(self, start: int) -> int:
        """First color from start (wrapping) that still has unpainted regions."""
        n = len(self.puzzle.palette)
        for k in range(n):
            ci = (start + k) % n
            if self.remaining(ci) > 0:
                return ci
        return start

    def hint(self, color_index: int) -> int | None:
        """Pick the hardest-to-find unpainted region of a color: smallest first.

        Repeated calls walk through the remaining regions instead of repeating.
        """
        colors = self.puzzle.region_colors
        candidates = np.nonzero((colors == color_index) & ~self.painted)[0]
        if candidates.size == 0:
            return None
        fresh = [int(r) for r in candidates if int(r) not in self._hint_seen]
        if not fresh:
            self._hint_seen.clear()
            fresh = [int(r) for r in candidates]
        best = min(fresh, key=lambda r: (self.puzzle.regions[r - 1].label_radius, r))
        self._hint_seen.add(best)
        return best
