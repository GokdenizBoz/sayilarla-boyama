"""Zentangle-style drawing engine.

A Canvas holds a map of cell ids. Shapes are boolean masks; filling a shape with a
pattern splits it into many cells (stripes, scales, honeycomb, stained glass...) and
gives every cell a palette color so neighbors differ.
"""

from __future__ import annotations

import math
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

from .puzzle import RGB, Puzzle, build_puzzle_from_cells

# pattern(x, y, mask) -> integer key per masked pixel; equal keys form one cell
Pattern = Callable[[np.ndarray, np.ndarray, np.ndarray], np.ndarray]
Curve = Callable[[np.ndarray], np.ndarray]

# Size of one pixel in drawing units for the canvas being drawn (set by Canvas).
# Distance-based patterns (echo, around) use it so they look the same at any resolution.
_PIXEL = [1.0]


def hex_rgb(value: str) -> RGB:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def _floor(v: np.ndarray) -> np.ndarray:
    return np.floor(v).astype(np.int64)


def _dir(angle: float) -> tuple[float, float]:
    a = math.radians(angle)
    return math.cos(a), math.sin(a)


# ---------------------------------------------------------------- patterns


def solid() -> Pattern:
    return lambda x, y, m: np.zeros(x.shape, dtype=np.int64)


def stripes(width: float, angle: float = 90.0, phase: float = 0.0) -> Pattern:
    """Parallel bands; angle 90 gives horizontal bands, 0 vertical ones."""
    c, s = _dir(angle)
    return lambda x, y, m: _floor((x * c + y * s + phase) / width)


def waves(width: float, amp: float, period: float, angle: float = 90.0, phase: float = 0.0) -> Pattern:
    c, s = _dir(angle)

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        across = x * c + y * s
        along = -x * s + y * c
        return _floor((across + amp * np.sin(2 * math.pi * along / period + phase)) / width)

    return f


def rings(cx: float, cy: float, width: float, offset: float = 0.0) -> Pattern:
    return lambda x, y, m: _floor((np.hypot(x - cx, y - cy) - offset) / width)


def rays(cx: float, cy: float, n: int, rot: float = 0.0, twist: float = 0.0) -> Pattern:
    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        r = np.hypot(x - cx, y - cy)
        t = (np.arctan2(y - cy, x - cx) - math.radians(rot) + twist * r) / (2 * math.pi)
        return _floor((t % 1.0) * n)

    return f


def web(cx: float, cy: float, ring_w: float, n: int, double_every: int = 0, offset: float = 0.0) -> Pattern:
    """Rings crossed with rays; ray count doubles every `double_every` rings."""

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        r = np.hypot(x - cx, y - cy)
        ring = np.maximum(_floor((r - offset) / ring_w), 0)
        sectors = n * (2 ** (ring // double_every)) if double_every else np.full(ring.shape, n)
        t = (np.arctan2(y - cy, x - cx) / (2 * math.pi)) % 1.0
        return ring * 100_000 + _floor(t * sectors)

    return f


def swirl(cx: float, cy: float, width: float, arms: int = 1) -> Pattern:
    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        r = np.hypot(x - cx, y - cy)
        t = np.arctan2(y - cy, x - cx) / (2 * math.pi)
        return _floor(r / width + arms * t)

    return f


def grid(size: float, angle: float = 0.0, size2: float | None = None) -> Pattern:
    c, s = _dir(angle)
    size2 = size2 or size

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        u = _floor((x * c + y * s) / size)
        v = _floor((-x * s + y * c) / size2)
        return u * 100_003 + v

    return f


def diamonds(size: float) -> Pattern:
    return grid(size, 45.0)


def bricks(w: float, h: float) -> Pattern:
    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        row = _floor(y / h)
        col = _floor((x + (row % 2) * w / 2) / w)
        return row * 100_003 + col

    return f


def hexes(size: float) -> Pattern:
    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        q = (math.sqrt(3) / 3 * x - y / 3) / size
        r = (2 / 3 * y) / size
        cx, cz = q, r
        cy = -cx - cz
        rx, ry, rz = np.round(cx), np.round(cy), np.round(cz)
        dx, dy, dz = np.abs(rx - cx), np.abs(ry - cy), np.abs(rz - cz)
        fix_x = (dx > dy) & (dx > dz)
        fix_y = ~fix_x & (dy > dz)
        rx = np.where(fix_x, -ry - rz, rx)
        rz = np.where(~fix_x & ~fix_y, -rx - ry, rz)
        return rx.astype(np.int64) * 100_003 + rz.astype(np.int64)

    return f


def scales(radius: float, angle: float = 0.0) -> Pattern:
    """Overlapping fish scales / roof tiles; lower rows overlap upper ones."""
    c, s = _dir(angle)

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        u = x * c + y * s
        v = -x * s + y * c
        key = np.full(x.shape, -1, dtype=np.int64)
        if x.size == 0:
            return key
        step = radius * 0.85
        r0 = int(math.floor(v.min() / step)) - 1
        r1 = int(math.ceil(v.max() / step)) + 2
        for row in range(r0, r1):
            off = (row % 2) * radius
            col = np.round((u - off) / (2 * radius))
            d2 = (u - off - col * 2 * radius) ** 2 + (v - row * step) ** 2
            inside = d2 < radius * radius
            key[inside] = row * 100_003 + col[inside].astype(np.int64)
        return key

    return f


def voronoi(spacing: float, jitter: float = 0.42, seed: int = 0) -> Pattern:
    """Stained-glass / cobblestone cells."""

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        if x.size == 0:
            return np.zeros(0, dtype=np.int64)
        rng = np.random.default_rng(seed)
        gx = np.arange(x.min() - spacing, x.max() + spacing, spacing)
        gy = np.arange(y.min() - spacing, y.max() + spacing, spacing)
        px, py = np.meshgrid(gx, gy)
        pts = np.column_stack([px.ravel(), py.ravel()])
        pts += rng.uniform(-jitter, jitter, pts.shape) * spacing
        _, idx = cKDTree(pts).query(np.column_stack([x, y]))
        return idx.astype(np.int64)

    return f


def echo(width: float) -> Pattern:
    """Bands that follow the shape's outline inward (nested copies)."""

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        sl = bbox_slices(m, pad=1)
        crop = m[sl]
        d = ndimage.distance_transform_edt(crop, sampling=_PIXEL[0])
        return _floor((d[crop] - 0.01) / width)

    return f


def bbox_slices(mask: np.ndarray, pad: int = 0) -> tuple[slice, slice]:
    """Bounding box of the True pixels (with padding), as slices."""
    rows = np.flatnonzero(mask.any(axis=1))
    cols = np.flatnonzero(mask.any(axis=0))
    if rows.size == 0:
        return slice(0, 0), slice(0, 0)
    h, w = mask.shape
    return (
        slice(max(0, rows[0] - pad), min(h, rows[-1] + 1 + pad)),
        slice(max(0, cols[0] - pad), min(w, cols[-1] + 1 + pad)),
    )


def around(shapes: np.ndarray, width: float) -> Pattern:
    """Bands that echo other shapes outward (for backgrounds)."""
    dist = ndimage.distance_transform_edt(~shapes, sampling=_PIXEL[0])
    return lambda x, y, m: _floor(dist[m] / width)


def follow(curve: Curve, width: float) -> Pattern:
    """Bands parallel to a curve y = curve(x) (hills, dunes)."""
    return lambda x, y, m: _floor((y - curve(x)) / width)


def chevron(width: float, cx: float, slope: float = 0.8) -> Pattern:
    """V-shaped bands around the vertical axis x = cx (leaf veins, pine trees).

    Positive slope points the V up (^), negative points it down (v).
    """
    return lambda x, y, m: _floor((y + np.abs(x - cx) * slope) / width)


def chevron_axis(width: float, x0: float, y0: float, angle: float, slope: float = 0.8) -> Pattern:
    """Chevron bands around an axis through (x0, y0) pointing at `angle` degrees."""
    c, s = _dir(angle)

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        along = (x - x0) * c + (y - y0) * s
        across = -(x - x0) * s + (y - y0) * c
        return _floor((along - np.abs(across) * slope) / width) * 2 + (across > 0)

    return f


def dots(spacing: float, radius: float, seed_offset: float = 0.0) -> Pattern:
    """Circles on a hex grid; background between them is key 0."""

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        h = spacing * math.sqrt(3) / 2
        row = np.round((y - seed_offset) / h)
        off = (row % 2) * spacing / 2
        col = np.round((x - off - seed_offset) / spacing)
        d = np.hypot(x - (col * spacing + off + seed_offset), y - (row * h + seed_offset))
        key = row.astype(np.int64) * 100_003 + col.astype(np.int64) + 1
        return np.where(d < radius, key, 0)

    return f


def curls(spacing: float, width: float, arms: int = 1, seed: int = 0) -> Pattern:
    """Hex-packed little spirals, each split into spiral bands (a curly tangle)."""

    def f(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        h = spacing * math.sqrt(3) / 2
        row = np.round(y / h)
        off = (row % 2) * spacing / 2
        col = np.round((x - off) / spacing)
        cx = col * spacing + off
        cy = row * h
        # alternate the turning direction from cell to cell for a woven look
        turn = np.where((row + col) % 2 == 0, 1, -1)
        r = np.hypot(x - cx, y - cy)
        t = np.arctan2(y - cy, x - cx) / (2 * math.pi)
        band = np.floor(r / width + turn * arms * t + seed * 0.37).astype(np.int64)
        cell = row.astype(np.int64) * 100_003 + col.astype(np.int64)
        return cell * 1000 + band

    return f


def cross(a: Pattern, b: Pattern) -> Pattern:
    return lambda x, y, m: a(x, y, m) * 1_000_003 + b(x, y, m)


# ---------------------------------------------------------------- curves


def ridge(rng: np.random.Generator, base: float, amp: float, scale: float, octaves: int = 3, sharp: bool = False) -> Curve:
    phases = rng.uniform(0, 2 * math.pi, octaves)

    def f(x: np.ndarray) -> np.ndarray:
        v = np.zeros_like(x, dtype=np.float64)
        total = 0.0
        for i in range(octaves):
            k = 2**i
            if sharp:
                t = (x / (scale * math.pi) * k + phases[i] / (2 * math.pi)) % 1.0
                wave = 1 - 2 * np.abs(t - 0.5)  # triangle wave: straight slopes, sharp peaks
            else:
                wave = (np.sin(x / scale * k + phases[i]) + 1) / 2
            v += wave / k
            total += 1 / k
        return base - amp * v / total

    return f


def ellipse_points(cx: float, cy: float, rx: float, ry: float, angle: float = 0.0, steps: int = 72) -> list[tuple[float, float]]:
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def star_points(cx: float, cy: float, r_out: float, r_in: float, tips: int, rot: float = 0.0) -> list[tuple[float, float]]:
    pts = []
    for i in range(tips * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot) + math.pi * i / tips - math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def petal_points(cx: float, cy: float, length: float, width: float, angle: float, steps: int = 40) -> list[tuple[float, float]]:
    """Pointed petal / leaf starting at (cx, cy) pointing at `angle` degrees."""
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    side = []
    for i in range(steps + 1):
        t = i / steps
        side.append((t * length, math.sin(math.pi * t) ** 0.9 * width / 2))
    outline = side + [(u, -v) for u, v in reversed(side)]
    return [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in outline]


# ---------------------------------------------------------------- canvas


class Canvas:
    """Drawing surface. Scene code uses `width` x `height` units; the pixel grid
    is `scale` times denser (scale 2 gives smooth outlines when zooming in).
    `w`/`h` are the pixel dimensions, handy for creating empty masks.
    """

    def __init__(self, width: int, height: int, palette: list[str], seed: int = 0, scale: int = 2) -> None:
        self.width = width
        self.height = height
        self.scale = scale
        self.w = width * scale
        self.h = height * scale
        _PIXEL[0] = 1.0 / scale
        self.palette = [hex_rgb(c) for c in palette]
        self.cells = np.zeros((self.h, self.w), dtype=np.int32)
        self.colors: list[int] = [0]
        self.rng = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.yy = yy / scale
        self.xx = xx / scale
        self.xs = np.arange(self.w, dtype=np.float64) / scale

    # ----- masks
    def full(self) -> np.ndarray:
        return np.ones((self.h, self.w), dtype=bool)

    def empty(self) -> np.ndarray:
        return np.zeros((self.h, self.w), dtype=bool)

    def _draw(self, fn: Callable[[ImageDraw.ImageDraw, float], None]) -> np.ndarray:
        img = Image.new("L", (self.w, self.h), 0)
        fn(ImageDraw.Draw(img), self.scale)
        return np.asarray(img) > 0

    def poly(self, pts: list[tuple[float, float]]) -> np.ndarray:
        return self._draw(lambda d, k: d.polygon([(x * k, y * k) for x, y in pts], fill=255))

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, angle: float = 0.0) -> np.ndarray:
        if angle:
            return self.poly(ellipse_points(cx, cy, rx, ry, angle))
        return ((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2 <= 1.0

    def circle(self, cx: float, cy: float, r: float) -> np.ndarray:
        return (self.xx - cx) ** 2 + (self.yy - cy) ** 2 <= r * r

    def ring(self, cx: float, cy: float, r0: float, r1: float) -> np.ndarray:
        d2 = (self.xx - cx) ** 2 + (self.yy - cy) ** 2
        return (d2 <= r1 * r1) & (d2 > r0 * r0)

    def rect(self, x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
        return (self.xx >= x0) & (self.xx < x1) & (self.yy >= y0) & (self.yy < y1)

    def line(self, pts: list[tuple[float, float]], width: float) -> np.ndarray:
        def draw(d: ImageDraw.ImageDraw, k: float) -> None:
            scaled = [(x * k, y * k) for x, y in pts]
            d.line(scaled, fill=255, width=int(width * k), joint="curve")
            r = width * k / 2
            for px, py in (scaled[0], scaled[-1]):
                d.ellipse((px - r, py - r, px + r, py + r), fill=255)

        return self._draw(draw)

    def below(self, curve: Curve) -> np.ndarray:
        return self.yy >= curve(self.xs)[None, :].astype(np.float32)

    def star(self, cx: float, cy: float, r_out: float, r_in: float, tips: int, rot: float = 0.0) -> np.ndarray:
        return self.poly(star_points(cx, cy, r_out, r_in, tips, rot))

    def petal(self, cx: float, cy: float, length: float, width: float, angle: float) -> np.ndarray:
        return self.poly(petal_points(cx, cy, length, width, angle))

    def cloud(self, cx: float, cy: float, size: float) -> np.ndarray:
        m = self.ellipse(cx, cy + size * 0.25, size * 1.25, size * 0.45)
        for dx, dy, r in [(-0.6, 0.05, 0.42), (-0.1, -0.2, 0.6), (0.5, 0.0, 0.48)]:
            m |= self.circle(cx + dx * size, cy + dy * size, r * size)
        return m

    # ----- filling
    def fill(
        self,
        mask: np.ndarray,
        pattern: Pattern,
        scheme: list[int],
        mode: str = "seq",
        shade: Pattern | None = None,
    ) -> None:
        """Split mask into cells by pattern and color them from scheme.

        mode: "seq" cycles colors in key order, "random" picks randomly,
        "gradient" spreads the scheme over the keys of `shade` (default: the
        pattern itself); seq/random avoid giving touching cells the same color.
        """
        if not mask.any():
            return
        _PIXEL[0] = 1.0 / self.scale
        x, y = self.xx[mask], self.yy[mask]
        keys = pattern(x, y, mask)
        uniq, first, inv = np.unique(keys, return_index=True, return_inverse=True)
        n = uniq.size
        base = len(self.colors)
        if mode == "gradient":
            gkeys = (shade or pattern)(x, y, mask)[first]
            levels, rank = np.unique(gkeys, return_inverse=True)
            k = len(scheme)
            colors = [scheme[min(k - 1, int(r) * k // levels.size)] for r in rank]
        else:
            colors = self._greedy_colors(mask, inv, n, scheme, mode)
        self.cells[mask] = base + inv.astype(np.int32)
        self.colors.extend(colors)

    def _greedy_colors(self, mask: np.ndarray, inv: np.ndarray, n: int, scheme: list[int], mode: str) -> list[int]:
        k = len(scheme)
        if mode == "random":
            pref = self.rng.integers(0, k, n)
        else:
            pref = np.arange(n) % k
        if k == 1 or n == 1:
            return [scheme[int(p)] for p in pref]
        sl = bbox_slices(mask)
        crop = mask[sl]
        tmp = np.full(crop.shape, -1, dtype=np.int64)
        tmp[crop] = inv
        codes = []
        for a, b in ((tmp[:, 1:], tmp[:, :-1]), (tmp[1:, :], tmp[:-1, :])):
            sel = (a >= 0) & (b >= 0) & (a != b)
            lo, hi = np.minimum(a[sel], b[sel]), np.maximum(a[sel], b[sel])
            codes.append(lo * n + hi)
        edges = np.unique(np.concatenate(codes))
        neighbors: list[list[int]] = [[] for _ in range(n)]
        for code in edges.tolist():
            a, b = divmod(code, n)
            neighbors[a].append(b)
            neighbors[b].append(a)
        chosen = [-1] * n
        for i in range(n):
            taken = {chosen[j] for j in neighbors[i]}
            pick = int(pref[i])
            for step in range(k):
                cand = (int(pref[i]) + step) % k
                if cand not in taken:
                    pick = cand
                    break
            chosen[i] = pick
        return [scheme[c] for c in chosen]

    def solid(self, mask: np.ndarray, color: int) -> None:
        self.fill(mask, solid(), [color])

    def border(self, mask: np.ndarray, width: float, scheme: list[int], pattern: Pattern | None = None) -> np.ndarray:
        """Fill a band along the inside edge of mask; returns the remaining inner mask."""
        sl = bbox_slices(mask, pad=1)
        d = np.zeros(mask.shape, dtype=np.float64)
        d[sl] = ndimage.distance_transform_edt(mask[sl], sampling=1.0 / self.scale)
        band = mask & (d <= width)
        self.fill(band, pattern or solid(), scheme)
        return mask & (d > width)

    def wobble(self, amp: float = 2.2, wavelength: float = 110.0) -> None:
        """Bend every line slightly with a smooth random field, like a hand-drawn sketch."""
        rng = np.random.default_rng(int(self.rng.integers(0, 2**31)))
        h, w = self.cells.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        shift = []
        for _ in range(2):
            field = np.zeros((h, w), dtype=np.float32)
            for k in range(4):
                ang = rng.uniform(0, 2 * math.pi)
                lam = wavelength * self.scale * rng.uniform(0.6, 1.4) / (1 + 0.6 * k)
                phase = rng.uniform(0, 2 * math.pi)
                field += np.sin((xx * math.cos(ang) + yy * math.sin(ang)) * (2 * math.pi / lam) + phase) / (1 + k)
            shift.append(field * (amp * self.scale / 2.1))
        sy = np.clip(np.rint(yy + shift[0]), 0, h - 1).astype(np.intp)
        sx = np.clip(np.rint(xx + shift[1]), 0, w - 1).astype(np.intp)
        self.cells = self.cells[sy, sx]

    def build(self, min_area: float = 180, line_width: int | None = None, organic: bool = True) -> Puzzle:
        """min_area is in drawing units; line_width in pixels (default scales with resolution).

        organic adds a gentle hand-drawn wobble to all lines.
        """
        if line_width is None:
            line_width = 2 * self.scale
        if organic:
            self.wobble()
        return build_puzzle_from_cells(
            self.cells, self.colors, self.palette,
            min_area=int(min_area * self.scale * self.scale), line_width=line_width,
            min_radius=1.5 * self.scale,
        )
