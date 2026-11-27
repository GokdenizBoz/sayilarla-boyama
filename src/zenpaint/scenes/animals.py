"""Animal pictures: a silhouette split into tangle-filled parts on an echo background."""

from __future__ import annotations

import math

import numpy as np

from ..tangle import (
    Canvas,
    around,
    chevron,
    chevron_axis,
    cross,
    diamonds,
    dots,
    echo,
    follow,
    hexes,
    rays,
    ridge,
    rings,
    scales,
    stripes,
    voronoi,
    waves,
    web,
)


def echo_background(cv: Canvas, subject: np.ndarray, width: float, n_rays: int, cx: float, cy: float, scheme: list[int]) -> None:
    cv.fill(~subject, cross(around(subject, width), rays(cx, cy, n_rays)), scheme)


def owl() -> Canvas:
    cv = Canvas(900, 1100, [
        "#F6F1E9", "#E9D8A6", "#94D2BD", "#0A9396", "#005F73", "#EE9B00", "#CA6702",
        "#BB3E03", "#AE2012", "#9B2226", "#FFFFFF", "#3D2C2E", "#E9C46A", "#6B4226",
    ], seed=1)
    body = cv.ellipse(450, 660, 245, 300)
    head = cv.ellipse(450, 370, 235, 190)
    ears = cv.poly([(240, 300), (270, 130), (360, 220)]) | cv.poly([(660, 300), (630, 130), (540, 220)])
    owl_mask = body | head | ears
    branch = cv.line([(0, 975), (300, 955), (600, 965), (900, 940)], 64)
    echo_background(cv, owl_mask | branch, 34, 18, 450, 560, [0, 1, 2])
    cv.fill(body, chevron(28, 450, -0.55), [7, 6, 9])
    cv.fill(head | ears, echo(24), [6, 7, 5])
    cv.fill(ears, stripes(22, 60), [9, 8])
    for side in (-1, 1):
        wing = cv.ellipse(450 + side * 185, 690, 95, 235, angle=side * -12)
        cv.fill(wing & body, scales(26), [4, 3, 2], "random")
    cv.fill(cv.ellipse(450, 740, 150, 190), scales(28), [5, 12, 1], "random")
    for ex in (355, 545):
        cv.fill(cv.circle(ex, 365, 100), web(ex, 365, 22, 12), [10, 2, 12])
        cv.fill(cv.circle(ex, 365, 48), rings(ex, 365, 16), [3, 4])
        cv.solid(cv.circle(ex, 365, 22), 11)
        cv.solid(cv.circle(ex + 9, 356, 8), 10)
    cv.fill(cv.poly([(450, 405), (418, 455), (450, 520), (482, 455)]), stripes(30), [5, 12])
    cv.fill(branch, cross(stripes(28, 100), stripes(140, 0)), [13, 6])
    for lx, ly, ang in [(150, 940, -120), (90, 950, -60), (760, 920, -70), (820, 915, -120), (700, 990, 60)]:
        cv.fill(cv.petal(lx, ly, 110, 48, ang), chevron_axis(16, lx, ly, ang, 0.7), [3, 4, 2])
    for fx in (380, 520):
        for dx in (-26, 0, 26):
            cv.solid(cv.ellipse(fx + dx, 935, 13, 28), 5)
    return cv


def cat() -> Canvas:
    cv = Canvas(900, 1100, [
        "#FFF8F0", "#FFE0B5", "#F4A261", "#E76F51", "#2A9D8F", "#264653", "#E9C46A",
        "#FFFFFF", "#F28482", "#84A59D", "#F5CAC3", "#3D405B", "#81B29A", "#B5838D",
    ], seed=4)
    body = cv.ellipse(450, 770, 225, 255)
    head = cv.circle(450, 410, 175)
    ears = cv.poly([(300, 330), (300, 160), (420, 250)]) | cv.poly([(600, 330), (600, 160), (480, 250)])
    tail = cv.line([(620, 960), (760, 930), (820, 820), (780, 700), (820, 600)], 54)
    cushion = cv.ellipse(450, 1030, 380, 80)
    cat_mask = body | head | ears | tail
    echo_background(cv, cat_mask | cushion, 32, 20, 450, 600, [0, 1, 10])
    cv.fill(cushion, diamonds(56), [9, 12, 4], "random")
    cv.fill(tail, stripes(30, 20), [2, 3])
    cv.fill(body, cross(echo(30), rays(450, 770, 16)), [2, 6, 3])
    cv.fill(cv.ellipse(450, 640, 105, 150), scales(26), [7, 1], "random")
    cv.fill(head | ears, cross(echo(24), rays(450, 410, 12, rot=15)), [2, 6, 3])
    for side in (-1, 1):
        cv.fill(cv.poly([(450 + side * 140, 300), (450 + side * 145, 200), (450 + side * 60, 262)]), stripes(18), [8, 10])
    cv.fill(cv.ellipse(450, 485, 95, 60), echo(16), [7, 1])
    for ex in (380, 520):
        cv.fill(cv.ellipse(ex, 405, 46, 32), rings(ex, 405, 12), [4, 12])
        cv.solid(cv.ellipse(ex, 405, 10, 28), 11)
        cv.solid(cv.circle(ex + 10, 395, 6), 7)
    cv.solid(cv.poly([(425, 455), (475, 455), (450, 482)]), 8)
    for side in (-1, 1):
        for k, dy in enumerate((-12, 8, 28)):
            cv.solid(cv.line([(450 + side * 70, 480 + dy * 0.4), (450 + side * 190, 470 + dy * 1.6)], 6), 11)
    for px in (360, 540):
        paw = cv.ellipse(px, 990, 70, 42)
        cv.fill(paw, stripes(35, 0, 15), [1, 7])
    for k in range(12):
        x, y = cv.rng.uniform(60, 840), cv.rng.uniform(40, 260)
        if abs(x - 450) < 200:
            continue
        cv.solid(cv.star(x, y, 22, 10, 5, cv.rng.uniform(0, 60)), 6)
    return cv


def butterfly() -> Canvas:
    cv = Canvas(1100, 900, [
        "#F8F9FA", "#E9ECEF", "#D8E2DC", "#6A4C93", "#1982C4", "#8AC926", "#FFCA3A",
        "#FF595E", "#FF924C", "#212529", "#C77DFF", "#4CC9F0", "#FFE5EC",
    ], seed=8)
    cx, cy = 550, 450
    wings = []
    for side in (-1, 1):
        upper = cv.ellipse(cx + side * 215, 300, 250, 165, angle=side * 25)
        lower = cv.ellipse(cx + side * 165, 600, 165, 135, angle=side * -35)
        wings.append((side, upper, lower))
    all_wings = np.zeros((cv.h, cv.w), dtype=bool)
    for _, up, lo in wings:
        all_wings |= up | lo
    body = cv.ellipse(cx, 470, 28, 190)
    head = cv.circle(cx, 260, 36)
    antennae = cv.line([(cx - 10, 235), (cx - 60, 140), (cx - 120, 95)], 8) | cv.line([(cx + 10, 235), (cx + 60, 140), (cx + 120, 95)], 8)
    subject = all_wings | body | head | antennae
    echo_background(cv, subject, 32, 24, cx, cy, [0, 1, 12])
    for fx, fy, r in [(110, 120, 70), (990, 790, 80), (980, 110, 55), (120, 800, 60)]:
        cv.fill(cv.circle(fx, fy, r), cross(rays(fx, fy, 8, rot=10), rings(fx, fy, r * 0.4)), [7, 8, 6])
    for side, upper, lower in wings:
        inner = cv.border(upper, 26, [9, 3], rays(cx, cy, 40))
        cv.fill(inner, web(cx, cy - 40, 52, 9, double_every=3), [4, 11, 10, 3])
        inner = cv.border(lower, 24, [9, 3], rays(cx, cy, 40))
        cv.fill(inner, web(cx, cy + 40, 44, 10), [7, 8, 6])
        ex, ey = cx + side * 300, 270
        cv.fill(cv.circle(ex, ey, 52), rings(ex, ey, 14), [6, 7, 9])
        lx, ly = cx + side * 200, 650
        cv.fill(cv.circle(lx, ly, 34), rings(lx, ly, 12), [5, 6])
    cv.fill(body, stripes(24), [9, 3])
    cv.fill(head, rings(cx, 260, 14), [9, 3])
    cv.solid(antennae, 9)
    for ax in (cx - 120, cx + 120):
        cv.solid(cv.circle(ax, 95, 16), 7)
    return cv


def koi_pond() -> Canvas:
    cv = Canvas(1000, 1000, [
        "#CAF0F8", "#ADE8F4", "#90E0EF", "#48CAE4", "#FF7B00", "#FFFFFF", "#D00000",
        "#FFBA08", "#2D6A4F", "#52B788", "#95D5B2", "#FFAFCC", "#212529", "#0096C7",
    ], seed=12)

    def fish_mask(spine: list[tuple[float, float]], width: float) -> tuple[np.ndarray, list]:
        mask = np.zeros((cv.h, cv.w), dtype=bool)
        n = len(spine)
        for i, (x, y) in enumerate(spine):
            t = i / (n - 1)
            r = width * (0.55 + 0.45 * math.sin(math.pi * min(1.0, t * 1.15 + 0.12))) * (1 - 0.65 * t)
            mask |= cv.circle(x, y, max(r, 8))
        return mask, spine

    fishes = []
    for spine_fn, w, scheme in [
        (lambda t: (250 + 420 * t, 300 + 120 * math.sin(t * 3.0)), 70, [4, 5, 6]),
        (lambda t: (780 - 380 * t, 700 - 150 * math.sin(t * 2.6 + 0.4)), 62, [5, 6, 7]),
    ]:
        spine = [spine_fn(t) for t in np.linspace(0, 1, 30)]
        body, sp = fish_mask(spine, w)
        fishes.append((body, sp, w, scheme))
    pads = [(170, 760, 110), (820, 210, 95), (560, 880, 70), (900, 520, 60)]
    pad_mask = np.zeros((cv.h, cv.w), dtype=bool)
    for px, py, r in pads:
        pad_mask |= cv.circle(px, py, r)
    subject = pad_mask.copy()
    for body, sp, w, _ in fishes:
        subject |= body
    echo_background(cv, subject, 28, 16, 500, 500, [0, 1, 2])
    for k, (px, py, r) in enumerate(pads):
        pad = cv.circle(px, py, r) & ~cv.poly([(px, py), (px + r * 1.2, py - r * 0.5), (px + r * 1.2, py + r * 0.1)])
        cv.fill(pad, cross(rays(px, py, 9), rings(px, py, r * 0.38)), [9, 8, 10])
    lx, ly = 170, 740
    for ang in range(-170, 10, 30):
        cv.fill(cv.petal(lx, ly, 85, 40, ang), chevron_axis(14, lx, ly, ang, 0.6), [11, 5])
    cv.fill(cv.circle(lx, ly, 22), dots(14, 4), [7, 4])
    for body, sp, w, scheme in fishes:
        (hx, hy), (nx, ny) = sp[0], sp[1]
        (tx, ty), (px, py) = sp[-1], sp[-3]
        heading = math.degrees(math.atan2(hy - ny, hx - nx))
        back = math.degrees(math.atan2(ty - py, tx - px))
        for da in (-28, 28):
            cv.fill(cv.petal(tx, ty, w * 1.6, w * 0.9, back + da), rays(tx, ty, 14), [scheme[0], 7])
        ix, iy = sp[6]
        for da in (-100, 100):
            cv.fill(cv.petal(ix, iy, w * 1.3, w * 0.6, heading + 180 + da * 0.75), chevron_axis(12, ix, iy, heading + 180 + da * 0.75, 0.5), [scheme[0], 5])
        cv.fill(body, scales(20, angle=heading), scheme, "random")
        head = body & cv.circle(hx, hy, w * 0.9)
        cv.fill(head, echo(14), [scheme[1], scheme[0]])
        for da in (-35, 35):
            ex = hx - math.cos(math.radians(heading + da)) * w * 0.35
            ey = hy - math.sin(math.radians(heading + da)) * w * 0.35
            cv.solid(cv.circle(ex, ey, 9), 12)
    for bx, by, r in [(420, 520, 14), (450, 480, 10), (640, 120, 16), (300, 900, 12)]:
        cv.fill(cv.circle(bx, by, r), rings(bx, by, 6), [5, 2])
    return cv


def sea_turtle() -> Canvas:
    cv = Canvas(1100, 850, [
        "#023E8A", "#0077B6", "#0096C7", "#48CAE4", "#ADE8F4", "#606C38", "#283618",
        "#DDA15E", "#BC6C25", "#FEFAE0", "#8AB17D", "#F4D58D", "#212529", "#2A9D8F",
    ], seed=23)
    cv.fill(cv.full(), cross(rays(550, -400, 36), waves(60, 12, 200)), [3, 2, 1, 0], "gradient", shade=stripes(150))
    sand_curve = ridge(cv.rng, 760, 30, 120)
    cv.fill(cv.below(sand_curve), cross(follow(sand_curve, 22), voronoi(60, seed=5)), [11, 7, 9], "random")
    for sx, h in [(80, 300), (150, 220), (980, 330), (1040, 240), (900, 180)]:
        pts = [(sx + 30 * math.sin(k / 1.4), 850 - h * k / 9) for k in range(10)]
        cv.fill(cv.line(pts, 34), stripes(26), [13, 10])
    tx, ty = 540, 410
    shell = cv.ellipse(tx, ty, 255, 185)
    flippers = [
        (tx + 170, ty + 110, 220, 90, 55), (tx + 170, ty - 110, 220, 90, -55),
        (tx - 190, ty + 120, 140, 70, 140), (tx - 190, ty - 120, 140, 70, -140),
    ]
    for fx, fy, length, width, ang in flippers:
        cv.fill(cv.petal(fx, fy, length, width, ang), chevron_axis(18, fx, fy, ang, 0.5), [10, 5])
    cv.fill(cv.petal(tx - 245, ty, 70, 40, 180), stripes(18, 0), [10, 5])
    neck = cv.ellipse(tx + 270, ty, 90, 48)
    head = cv.ellipse(tx + 350, ty, 82, 62)
    cv.fill(neck | head, scales(16, angle=0), [10, 5, 13], "random")
    cv.solid(cv.circle(tx + 380, ty - 20, 11), 12)
    inner = cv.border(shell, 30, [8, 7, 11], rays(tx, ty, 28))
    cv.fill(inner, hexes(44), [5, 10, 13, 6], "random")
    for bx, by, r in [(200, 160, 18), (240, 110, 12), (230, 60, 9), (880, 200, 16), (910, 150, 10)]:
        cv.fill(cv.circle(bx, by, r), rings(bx, by, 7), [4, 3])
    return cv


def peacock() -> Canvas:
    cv = Canvas(1000, 1100, [
        "#FFFCF2", "#EDE6D6", "#0B6E4F", "#08A045", "#6BBF59", "#1D4E89", "#00B2CA",
        "#7DCFB6", "#FBD1A2", "#F79256", "#F4D35E", "#3D348B", "#212529", "#8D6346",
    ], seed=27)
    bx, by = 500, 820
    fan = cv.circle(bx, by, 470) & (cv.yy < by + 40)
    body = cv.ellipse(bx, 800, 95, 150)
    neck = cv.line([(bx, 700), (bx + 10, 560), (bx + 20, 450)], 64)
    head = cv.circle(bx + 22, 420, 44)
    perch = cv.line([(0, 960), (500, 945), (1000, 970)], 50)
    subject = fan | body | neck | head | perch
    echo_background(cv, subject, 34, 22, bx, by, [0, 1, 8])
    cv.fill(fan, cross(rays(bx, by, 30, rot=0), rings(bx, by, 62)), [2, 3, 4, 7])
    for radius, count, size in [(420, 11, 44), (300, 8, 40), (180, 5, 34)]:
        for k in range(count):
            a = math.radians(-180 + (k + 0.5) * 180 / count)
            ex, ey = bx + radius * math.cos(a), by + radius * math.sin(a)
            eye = cv.ellipse(ex, ey, size * 0.8, size, angle=math.degrees(a) + 90)
            cv.fill(eye, echo(size * 0.22), [10, 6, 5, 11])
    cv.fill(body | neck, scales(16), [5, 6, 11], "random")
    cv.fill(head, echo(14), [5, 6])
    cv.solid(cv.circle(bx + 34, 410, 9), 12)
    cv.solid(cv.poly([(bx + 60, 412), (bx + 92, 425), (bx + 60, 436)]), 9)
    for k, dx in enumerate((-22, 0, 22)):
        cv.solid(cv.line([(bx + 22, 380), (bx + 22 + dx * 1.8, 320)], 6), 5)
        cv.fill(cv.circle(bx + 22 + dx * 1.8, 314, 13), rings(bx + 22 + dx * 1.8, 314, 6), [10, 6])
    cv.fill(perch, cross(stripes(26, 95), stripes(150, 0)), [13, 9])
    for lx in (470, 530):
        cv.solid(cv.line([(lx, 930), (lx, 960)], 14), 9)
    return cv
