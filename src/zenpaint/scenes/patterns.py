"""Mandalas and abstract zentangle patterns, plus endless random variants."""

from __future__ import annotations

import colorsys
import math

import numpy as np

from ..tangle import (
    Canvas,
    Pattern,
    around,
    bricks,
    chevron_axis,
    cross,
    curls,
    diamonds,
    dots,
    echo,
    hexes,
    rays,
    rings,
    scales,
    stripes,
    swirl,
    voronoi,
    waves,
    web,
)

MANDALA_PALETTES = [
    ["#FBF8F3", "#EFE6DA", "#264653", "#2A9D8F", "#8AB17D", "#E9C46A", "#F4A261", "#E76F51", "#B56576", "#6D597A", "#FFFFFF"],
    ["#F8F7FF", "#E7E6F7", "#22223B", "#4A4E69", "#9A8C98", "#C9ADA7", "#F2E9E4", "#5E60CE", "#48BFE3", "#72EFDD", "#FFD6A5"],
    ["#FFFBF0", "#FDEBD3", "#7B2CBF", "#C77DFF", "#E0AAFF", "#FF6D00", "#FF9E00", "#FFD000", "#3A0CA3", "#4CC9F0", "#06D6A0"],
    ["#F4FAF7", "#DCEFE6", "#03045E", "#0077B6", "#00B4D8", "#90E0EF", "#E63946", "#F1FAEE", "#A8DADC", "#FFB703", "#FB8500"],
]


def random_palette(rng: np.random.Generator, accents: int = 10) -> list[str]:
    """Two pale background tones plus a harmonious set of accent colors."""
    base = float(rng.uniform(0, 1))
    scheme = rng.choice(["analogous", "complement", "triad"])
    if scheme == "analogous":
        offsets = [0.0, 0.06, -0.06, 0.12, -0.12, 0.18]
    elif scheme == "complement":
        offsets = [0.0, 0.05, -0.05, 0.5, 0.55, 0.45]
    else:
        offsets = [0.0, 0.33, 0.67, 0.05, 0.38, 0.72]

    def hex_of(h: float, s: float, v: float) -> str:
        r, g, b = colorsys.hsv_to_rgb(h % 1.0, min(1, max(0, s)), min(1, max(0, v)))
        return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))

    colors = [hex_of(base, 0.04, 0.99), hex_of(base + 0.5, 0.08, 0.95)]
    for i in range(accents):
        h = base + offsets[i % len(offsets)] + float(rng.uniform(-0.02, 0.02))
        tone = i // len(offsets)
        s = float(rng.uniform(0.45, 0.85)) - 0.25 * tone
        v = [0.95, 0.75, 0.55][i % 3] + 0.05 * tone
        colors.append(hex_of(h, s, v))
    return colors


def _mandala(seed: int, palette: list[str]) -> Canvas:
    cv = Canvas(1000, 1000, palette, seed=seed)
    rng = cv.rng
    c = 500.0
    colors = list(range(2, len(palette)))

    def pick(k: int) -> list[int]:
        return [int(v) for v in rng.choice(colors, size=k, replace=False)]

    disk = cv.circle(c, c, 480)
    cv.fill(~disk, cross(around(disk, 30), rays(c, c, 16)), [0, 1])
    radii = [480, 410, 340, 275, 210, 150, 95]
    kinds = ["petals", "scallops", "web", "star", "petals", "scallops", "curls"]
    rng.shuffle(kinds)
    for i, r1 in enumerate(radii):
        r0 = radii[i + 1] if i + 1 < len(radii) else 45
        band = cv.ring(c, c, r0, r1)
        n = int(rng.choice([8, 12, 16])) if r1 > 200 else int(rng.choice([6, 8, 10]))
        kind = kinds[i % len(kinds)]
        bg = pick(2)
        cv.fill(band, cross(rays(c, c, n * 2, rot=90 / n), rings(c, c, (r1 - r0) / 2, r0)), bg)
        if kind == "petals":
            scheme = pick(3)
            for k in range(n):
                ang = 360 * k / n
                px, py = c + r0 * math.cos(math.radians(ang)), c + r0 * math.sin(math.radians(ang))
                petal = cv.petal(px, py, r1 - r0, 2 * math.pi * r0 / n * 0.95, ang) & band
                cv.fill(petal, chevron_axis(max(16, (r1 - r0) / 5), px, py, ang, 0.5), scheme)
        elif kind == "scallops":
            scheme = pick(3)
            rm = (r0 + r1) / 2
            rad = (r1 - r0) / 2
            count = max(6, int(2 * math.pi * rm / (rad * 2.1)))
            for k in range(count):
                a = 2 * math.pi * k / count
                sx, sy = c + rm * math.cos(a), c + rm * math.sin(a)
                cv.fill(cv.circle(sx, sy, rad * 0.92), rings(sx, sy, max(12, rad / 2.5)), scheme)
        elif kind == "star":
            scheme = pick(2)
            cv.fill(cv.star(c, c, r1, r0, n), cross(echo((r1 - r0) / 4), rays(c, c, n * 2)), scheme)
        elif kind == "curls":
            cv.fill(band, curls(max(40, (r1 - r0) * 0.9), 13), pick(3), "random")
        else:
            cv.fill(band, web(c, c, (r1 - r0) / 3, n * 2, offset=r0), pick(3))
    cv.fill(cv.circle(c, c, 45), cross(rings(c, c, 15), rays(c, c, 8)), pick(2))
    return cv


def mandala_1() -> Canvas:
    return _mandala(101, MANDALA_PALETTES[0])


def mandala_2() -> Canvas:
    return _mandala(202, MANDALA_PALETTES[1])


def mandala_3() -> Canvas:
    return _mandala(303, MANDALA_PALETTES[2])


def mandala_4() -> Canvas:
    return _mandala(404, MANDALA_PALETTES[3])


STAR_PALETTE = [
    "#FFFFFF", "#F1F5F9", "#CBD5E1", "#1E3A8A", "#3B82F6", "#93C5FD", "#FDE047",
    "#FACC15", "#F97316", "#EC4899", "#A855F7", "#14B8A6",
]


def _nested_stars(seed: int, palette: list[str], stars: list[tuple[float, float, float, float]] | None = None) -> Canvas:
    cv = Canvas(1000, 1000, palette, seed=seed)
    rng = cv.rng
    if stars is None:
        stars = []
        for _ in range(60):
            if len(stars) >= 7:
                break
            r = float(rng.uniform(70, 210))
            x, y = float(rng.uniform(r * 0.7, 1000 - r * 0.7)), float(rng.uniform(r * 0.7, 1000 - r * 0.7))
            if all(math.hypot(x - sx, y - sy) > (r + sr) * 0.95 for sx, sy, sr, _ in stars):
                stars.append((x, y, r, float(rng.uniform(-30, 30))))
    mask = cv.empty()
    for x, y, r, rot in stars:
        mask |= cv.star(x, y, r, r * 0.45, 5, rot)
    background = [1, 2, 0, 5] if palette is STAR_PALETTE else [0, 1]
    cv.fill(~mask, cross(around(mask, 22), rays(500, 500, 14)), background)
    accents = list(range(3, len(palette)))
    for x, y, r, rot in stars:
        scheme = [int(v) for v in rng.choice(accents, size=3, replace=False)]
        cv.fill(cv.star(x, y, r, r * 0.45, 5, rot), cross(echo(max(14, r / 8)), rays(x, y, 10, rot=rot + 18)), scheme)
    return cv


def nested_stars() -> Canvas:
    stars = [(300, 320, 200, 0), (720, 260, 140, 15), (650, 700, 220, -10), (220, 760, 120, 20), (880, 520, 80, 5), (480, 520, 70, -20)]
    return _nested_stars(60, STAR_PALETTE, stars)


TILE_PALETTE = [
    "#FAF9F6", "#EDEDE9", "#D6CCC2", "#F5EBE0", "#E3D5CA", "#D5BDAF", "#264653",
    "#2A9D8F", "#E9C46A", "#F4A261", "#E76F51", "#8AB17D", "#6D597A", "#B56576",
]


def _tangle_tiles(seed: int, palette: list[str], n: int = 5) -> Canvas:
    cv = Canvas(1000, 1000, palette, seed=seed)
    rng = cv.rng
    margin = 40
    size = (1000 - 2 * margin) / n
    cv.fill(cv.full(), cross(stripes(20, 45), stripes(200, -45)), [0, 1])
    makers: list = [
        lambda cx, cy, s: scales(s / 7),
        lambda cx, cy, s: cross(rings(cx, cy, s / 9), rays(cx, cy, 8)),
        lambda cx, cy, s: hexes(s / 7),
        lambda cx, cy, s: cross(stripes(s / 8, 45), stripes(s / 3, -45)),
        lambda cx, cy, s: dots(s / 4, s / 10),
        lambda cx, cy, s: swirl(cx, cy, s / 8, 2),
        lambda cx, cy, s: bricks(s / 3.5, s / 7),
        lambda cx, cy, s: voronoi(s / 5, seed=int(cx + cy)),
        lambda cx, cy, s: waves(s / 8, s / 25, s / 2),
        lambda cx, cy, s: diamonds(s / 5),
        lambda cx, cy, s: echo(s / 9),
        lambda cx, cy, s: web(cx, cy, s / 7, 6, double_every=2),
        lambda cx, cy, s: curls(s / 3.2, s / 14),
    ]
    accents = list(range(len(palette) - 8, len(palette))) if len(palette) >= 12 else list(range(2, len(palette)))
    lights = [0, 1, 2] if len(palette) < 12 else [0, 3, 4]
    order = rng.permutation(n * n) % len(makers)
    for i in range(n):
        for j in range(n):
            x0, y0 = margin + j * size, margin + i * size
            tile = cv.rect(x0 + 6, y0 + 6, x0 + size - 6, y0 + size - 6)
            cx, cy = x0 + size / 2, y0 + size / 2
            scheme = [int(v) for v in rng.choice(accents, size=2, replace=False)] + [int(rng.choice(lights))]
            cv.fill(tile, makers[int(order[i * n + j])](cx, cy, size), scheme, "random")
    return cv


def tangle_tiles() -> Canvas:
    return _tangle_tiles(64, TILE_PALETTE)


FLOW_PALETTE = [
    "#F8F9FA", "#DEE2E6", "#03071E", "#370617", "#9D0208", "#DC2F02", "#F48C06",
    "#FFBA08", "#023E8A", "#0096C7", "#48CAE4", "#ADE8F4", "#2D6A4F", "#95D5B2",
]


def _flowing(seed: int, palette: list[str], groups: list[list[int]] | None = None) -> Canvas:
    cv = Canvas(1100, 850, palette, seed=seed)
    rng = cv.rng
    region_key = voronoi(260, jitter=0.45, seed=seed % 97)(cv.xx.ravel(), cv.yy.ravel(), cv.full()).reshape(cv.xx.shape)
    if groups is None:
        accents = list(range(2, len(palette)))
        groups = [[int(v) for v in rng.choice(accents, size=3, replace=False)] for _ in range(7)]
    for i, key in enumerate(np.unique(region_key)):
        mask = region_key == key
        cx, cy = float(cv.xx[mask].mean()), float(cv.yy[mask].mean())
        kind = i % 4
        if kind == 0:
            pattern: Pattern = cross(waves(24, 14, 160, angle=float(rng.uniform(0, 180))), stripes(140, float(rng.uniform(0, 180))))
        elif kind == 1:
            pattern = cross(rings(cx + rng.uniform(-60, 60), cy + rng.uniform(-60, 60), 24), rays(cx, cy, 8))
        elif kind == 2:
            pattern = cross(swirl(cx, cy, 30, 1), rays(cx, cy, 6))
        else:
            pattern = curls(90, 14, seed=i)
        cv.fill(mask, pattern, groups[i % len(groups)], "random" if kind == 3 else "seq")
    return cv


def flowing_waves() -> Canvas:
    groups = [[3, 4, 5], [5, 6, 7], [8, 9, 10], [9, 10, 11], [12, 13, 1], [4, 6, 7], [8, 10, 0]]
    return _flowing(70, FLOW_PALETTE, groups)


def generate_mandala(seed: int) -> Canvas:
    """A brand-new mandala for the "new picture" button."""
    rng = np.random.default_rng(seed)
    return _mandala(seed, random_palette(rng, 9))


def generate_pattern(seed: int) -> Canvas:
    """A brand-new abstract pattern: tiles, stars or flowing shapes."""
    rng = np.random.default_rng(seed)
    kind = seed % 3
    if kind == 0:
        return _tangle_tiles(seed, random_palette(rng, 9), n=int(rng.choice([4, 5, 6])))
    if kind == 1:
        return _nested_stars(seed, random_palette(rng, 9))
    return _flowing(seed, random_palette(rng, 10))
