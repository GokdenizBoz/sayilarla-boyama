"""Landscape pictures."""

from __future__ import annotations

import math

import numpy as np

from ..tangle import (
    Canvas,
    chevron,
    cross,
    diamonds,
    dots,
    echo,
    follow,
    rays,
    ridge,
    rings,
    scales,
    stripes,
    voronoi,
    waves,
    web,
)


def radial_sky(cv: Canvas, mask: np.ndarray, cx: float, cy: float, ring_w: float, n_rays: int, scheme: list[int], offset: float = 0.0) -> None:
    """Concentric sky bands around a sun/moon, cut by soft rays."""
    cv.fill(mask, cross(rings(cx, cy, ring_w, offset), rays(cx, cy, n_rays, rot=3)), scheme, "gradient", shade=rings(cx, cy, ring_w, offset))


def pine(cv: Canvas, tx: float, base: float, h: float, scheme: list[int], trunk: int) -> None:
    cv.solid(cv.rect(tx - h * 0.045, base - h * 0.15, tx + h * 0.045, base + h * 0.08), trunk)
    tree = np.zeros((cv.h, cv.w), dtype=bool)
    for k in range(3):
        top = base - h + k * h * 0.24
        wid = h * (0.2 + 0.08 * k)
        tree |= cv.poly([(tx, top), (tx - wid, top + h * 0.42), (tx + wid, top + h * 0.42)])
    cv.fill(tree, chevron(max(18, h * 0.085), tx, 0.9), scheme)


def lake_sunset() -> Canvas:
    cv = Canvas(1200, 850, [
        "#2E1A47", "#5B2A86", "#A23B72", "#F18F01", "#FFC857", "#FFE8A3", "#3D5A80",
        "#98C1D9", "#293241", "#E07A5F", "#81B29A", "#3A5A40", "#F4F1DE",
    ], seed=11)
    sx, sy = 600, 420
    radial_sky(cv, cv.full(), sx, sy, 44, 12, [5, 4, 3, 9, 2, 1, 0], offset=120)
    for cx, cy, s in [(230, 150, 80), (950, 110, 65), (1080, 300, 45)]:
        cv.fill(cv.cloud(cx, cy, s), echo(16), [12, 7])
    cv.fill(cv.circle(sx, sy, 120), web(sx, sy, 30, 12, double_every=2), [4, 5, 3])
    far_curve = ridge(cv.rng, 520, 170, 150, sharp=True)
    cv.fill(cv.below(far_curve), cross(follow(far_curve, 26), stripes(130, 0)), [2, 1, 0])
    mid_curve = ridge(cv.rng, 580, 110, 110, sharp=True)
    cv.fill(cv.below(mid_curve), diamonds(46), [6, 8, 1], "random")
    near_curve = ridge(cv.rng, 620, 40, 90)
    cv.fill(cv.below(near_curve), voronoi(50, seed=3), [11, 10, 8], "random")
    lake = cv.rect(0, 640, 1200, 850)
    cv.fill(lake, cross(waves(24, 7, 140), stripes(150, 0, 40)), [6, 7, 8])
    glow = lake & (np.abs(cv.xx - sx) < 40 + (cv.yy - 640) * 0.55)
    cv.fill(glow, cross(waves(20, 6, 90), stripes(48, 0, 13)), [4, 3, 5])
    for i, (bx, lean, h) in enumerate([(40, 30, 260), (90, -20, 200), (140, 40, 230), (1090, -40, 250), (1145, 25, 210), (1040, -10, 170)]):
        pts = [(bx + lean * t * t, 850 - h * t) for t in np.linspace(0, 1, 12)]
        cv.solid(cv.line(pts, 12), 11 if i % 2 else 10)
        tx, ty = pts[-2]
        cv.fill(cv.ellipse(tx, ty, 14, 40), stripes(22), [9, 0])
    for bx, by in [(420, 170), (470, 140), (760, 210)]:
        cv.solid(cv.line([(bx - 26, by - 10), (bx, by + 4), (bx + 26, by - 10)], 8), 8)
    return cv


def mountain_valley() -> Canvas:
    cv = Canvas(1200, 850, [
        "#CAE9FF", "#62B6CB", "#1B4965", "#FFFFFF", "#5FA8D3", "#8D99AE", "#4A5759",
        "#B5E48C", "#52B69A", "#1E6091", "#F4A261", "#2A9D8F", "#E9C46A", "#34623F",
    ], seed=5)
    cv.fill(cv.full(), cross(waves(46, 14, 360), stripes(220, 0)), [0, 1])
    cv.fill(cv.circle(980, 140, 75), web(980, 140, 25, 10), [10, 12])
    for cx, cy, s in [(220, 130, 80), (560, 90, 60), (760, 200, 48)]:
        cv.fill(cv.cloud(cx, cy, s), echo(14), [3, 0])
    peaks = ridge(cv.rng, 470, 290, 140, octaves=2, sharp=True)
    far = cv.below(peaks)
    cv.fill(far, cross(stripes(34, 60), stripes(120, -30)), [5, 6, 4])
    snow = far & ~cv.below(lambda x: peaks(x) + 70)
    cv.fill(snow, cross(stripes(24, 120), stripes(70, 0)), [3, 0])
    mid = cv.below(ridge(cv.rng, 560, 130, 100, sharp=True))
    cv.fill(mid, diamonds(44), [2, 9, 4], "random")
    hills_curve = ridge(cv.rng, 630, 60, 120)
    cv.fill(cv.below(hills_curve), cross(follow(hills_curve, 34), stripes(90, 0)), [8, 7, 11])
    floor = cv.below(ridge(cv.rng, 720, 35, 150))
    cv.fill(floor, voronoi(46, seed=8), [7, 12, 8], "random")
    river = (cv.yy > 640) & (np.abs(cv.xx - (600 + 70 * np.sin(cv.yy / 55))) < (cv.yy - 630) * 0.34)
    cv.fill(river, cross(waves(18, 5, 70), stripes(60, 0)), [1, 4, 0])
    for tx, base, h in [(90, 830, 330), (210, 845, 250), (1070, 835, 340), (950, 850, 230)]:
        pine(cv, tx, base, h, [13, 11, 8], 6)
    return cv


def ocean_waves() -> Canvas:
    cv = Canvas(1200, 850, [
        "#FDF0D5", "#F7C59F", "#EF8354", "#003049", "#0077B6", "#00B4D8", "#90E0EF",
        "#CAF0F8", "#FFFFFF", "#C1121F", "#2B2D42", "#FFD6A5",
    ], seed=21)
    sx, sy = 820, 330
    radial_sky(cv, cv.full(), sx, sy, 48, 14, [11, 1, 2, 1, 0], offset=110)
    cv.fill(cv.circle(sx, sy, 110), web(sx, sy, 28, 8, double_every=2), [2, 9, 11])
    for bx, by in [(260, 150), (320, 120), (380, 170), (520, 90)]:
        cv.solid(cv.line([(bx - 24, by - 9), (bx, by + 4), (bx + 24, by - 9)], 7), 10)
    layers = [
        (400, 22, 90, 0.0, waves(24, 8, 110), [6, 7, 5]),
        (490, 34, 140, 1.2, cross(waves(26, 12, 160), stripes(120, 0)), [5, 4, 6]),
        (590, 40, 170, 2.4, cross(waves(30, 14, 200), stripes(140, 0, 30)), [4, 3, 5]),
        (700, 36, 120, 3.1, scales(34), [3, 4, 5]),
    ]
    for base, amp, period, phase, pattern, scheme in layers:
        curve = (lambda b, a, p, ph: (lambda x: b + a * np.sin(x / p + ph)))(base, amp, period, phase)
        body = cv.below(curve)
        cv.fill(body, pattern, scheme)
        crest = body & ~cv.below(lambda x, c=curve: c(x) + 24)
        cv.fill(crest, stripes(44, 20), [7, 8, 6])
    return cv


def desert_night() -> Canvas:
    cv = Canvas(1200, 850, [
        "#0B132B", "#1C2541", "#3A506B", "#5BC0BE", "#FFF3B0", "#E09F3E", "#9E2A2B",
        "#F4D58D", "#C97C5D", "#2D6A4F", "#52B788", "#FFFFFF",
    ], seed=7)
    mx, my = 900, 190
    radial_sky(cv, cv.full(), mx, my, 55, 14, [2, 1, 0], offset=100)
    for i in range(16):
        x, y = cv.rng.uniform(40, 1160), cv.rng.uniform(30, 420)
        if math.hypot(x - mx, y - my) < 170:
            continue
        r = cv.rng.uniform(14, 24)
        cv.solid(cv.star(x, y, r, r * 0.45, 5, cv.rng.uniform(0, 70)), 11 if i % 2 else 4)
    crescent = cv.circle(mx, my, 95) & ~cv.circle(mx + 45, my - 25, 80)
    cv.fill(crescent, echo(15), [4, 7, 11])
    for k, (base, amp, scale, scheme) in enumerate([(470, 60, 160, [8, 6]), (560, 70, 190, [5, 8]), (680, 60, 150, [7, 5])]):
        curve = ridge(cv.rng, base, amp, scale, octaves=2)
        cv.fill(cv.below(curve), cross(follow(curve, 24 - k * 2), stripes(110 + 30 * k, 0, 15 * k)), scheme)
        if k == 0:
            cv.fill(cv.poly([(560, 560), (700, 400), (840, 560)]), cross(stripes(26, 90), stripes(52, 0)), [5, 8, 7], "random")
    for cx, base, h in [(240, 640, 220), (1000, 760, 160)]:
        trunk = cv.line([(cx, base), (cx, base - h)], 46)
        arm1 = cv.line([(cx - 23, base - h * 0.45), (cx - 70, base - h * 0.45), (cx - 70, base - h * 0.8)], 30)
        arm2 = cv.line([(cx + 23, base - h * 0.6), (cx + 62, base - h * 0.6), (cx + 62, base - h * 0.9)], 28)
        cv.fill(trunk | arm1 | arm2, stripes(14, 0), [9, 10])
    return cv


def pine_forest() -> Canvas:
    cv = Canvas(1200, 850, [
        "#F1FAEE", "#A8DADC", "#457B9D", "#1D3557", "#2D6A4F", "#40916C", "#74C69D",
        "#B7E4C7", "#6F4518", "#E9C46A", "#F4A261", "#D8F3DC", "#95D5B2", "#E76F51",
    ], seed=3)
    radial_sky(cv, cv.full(), 850, 230, 50, 12, [10, 9, 0, 0, 11, 1, 1, 2], offset=85)
    cv.fill(cv.circle(850, 230, 85), web(850, 230, 28, 8, double_every=2), [9, 10])
    hill = ridge(cv.rng, 480, 90, 180)
    cv.fill(cv.below(hill), cross(follow(hill, 30), stripes(140, 0)), [7, 11, 12])
    for base, h, step, scheme in [(560, 170, 150, [6, 12]), (700, 230, 210, [5, 4]), (860, 300, 300, [4, 3])]:
        start = cv.rng.uniform(-step / 2, 0)
        for tx in np.arange(start, 1250, step):
            pine(cv, tx + cv.rng.uniform(-15, 15), base, h * cv.rng.uniform(0.9, 1.1), scheme, 8)
        if base == 700:
            ground_curve = ridge(cv.rng, 760, 20, 120)
            cv.fill(cv.below(ground_curve), cross(follow(ground_curve, 26), voronoi(80, seed=2)), [6, 12, 7], "random")
    for mx in (380, 700):
        cv.fill(cv.ellipse(mx, 800, 40, 26) & (cv.yy < 800), dots(22, 7), [13, 0], "seq")
        cv.solid(cv.rect(mx - 9, 800, mx + 9, 845), 0)
    return cv
