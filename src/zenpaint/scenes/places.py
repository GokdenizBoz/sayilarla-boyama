"""Calm places."""

from __future__ import annotations

import math

import numpy as np

from ..tangle import (
    Canvas,
    around,
    bricks,
    chevron_axis,
    cross,
    diamonds,
    dots,
    echo,
    follow,
    grid,
    rays,
    ridge,
    rings,
    scales,
    stripes,
    voronoi,
    waves,
    web,
)
from .landscapes import radial_sky


def lighthouse() -> Canvas:
    cv = Canvas(900, 1150, [
        "#EDF6F9", "#83C5BE", "#006D77", "#FFDDD2", "#E29578", "#FFFFFF", "#D62828",
        "#F77F00", "#FCBF49", "#8D99AE", "#4A4E69", "#264653", "#FFF3B0",
    ], seed=2)
    lx, ly = 450, 250
    cv.fill(cv.full(), cross(rays(lx, ly, 26), rings(lx, ly, 70, 60)), [0, 3, 12], "seq")
    for cx, cy, s in [(150, 420, 70), (760, 520, 60)]:
        cv.fill(cv.cloud(cx, cy, s), echo(15), [5, 1])
    for bx, by in [(180, 200), (240, 170), (690, 330)]:
        cv.solid(cv.line([(bx - 24, by - 9), (bx, by + 4), (bx + 24, by - 9)], 8), 10)
    sea_curve = lambda x: 830 + 14 * np.sin(x / 50)  # noqa: E731
    cv.fill(cv.below(sea_curve), cross(waves(26, 9, 120), stripes(110, 0)), [1, 2, 11])
    rock = cv.poly([(150, 1150), (230, 900), (330, 840), (450, 820), (590, 850), (680, 920), (760, 1150)])
    cv.fill(rock, voronoi(58, seed=4), [9, 10, 4], "random")
    top_w, bot_w, top_y, bot_y = 70, 120, 360, 860
    band_h = (bot_y - top_y) / 6
    for i in range(6):
        y0 = top_y + i * band_h
        y1 = y0 + band_h
        w0 = top_w + (bot_w - top_w) * (y0 - top_y) / (bot_y - top_y)
        w1 = top_w + (bot_w - top_w) * (y1 - top_y) / (bot_y - top_y)
        band = cv.poly([(lx - w0, y0), (lx + w0, y0), (lx + w1, y1), (lx - w1, y1)])
        cv.fill(band, bricks(46, 28), [6, 4] if i % 2 == 0 else [5, 3], "random")
    cv.fill(cv.rect(lx - 26, 780, lx + 26, 860) & cv.ellipse(lx, 800, 26, 60), stripes(16, 0), [10, 9])
    for wy in (480, 640):
        cv.fill(cv.ellipse(lx, wy, 18, 28), grid(18), [8, 12])
    cv.fill(cv.rect(lx - 105, 335, lx + 105, 365), grid(26), [10, 9])
    cv.fill(cv.rect(lx - 90, 290, lx + 90, 335), stripes(22, 0), [10, 5])
    cv.fill(cv.rect(lx - 60, 205, lx + 60, 290), grid(30, 0, 42), [8, 12, 7])
    cv.fill(cv.poly([(lx - 80, 205), (lx + 80, 205), (lx, 130)]), stripes(26, 0), [6, 4])
    cv.solid(cv.circle(lx, 128, 14), 10)
    return cv


def zen_garden() -> Canvas:
    cv = Canvas(1200, 900, [
        "#F8F3E6", "#E6D5B8", "#C9B79C", "#7D8F69", "#4E6C50", "#5E6472", "#9A8C98",
        "#C9ADA7", "#E5989B", "#FFB4A2", "#6D4C41", "#B5838D", "#F2E9E4", "#A3C4BC",
    ], seed=9)
    radial_sky(cv, cv.rect(0, 0, 1200, 300), 950, 120, 40, 10, [12, 9, 13], offset=70)
    cv.fill(cv.circle(950, 120, 70), echo(16), [12, 0, 9])
    wall = cv.rect(0, 250, 1200, 330)
    cv.fill(wall, bricks(70, 26), [2, 1, 7], "random")
    cv.fill(cv.rect(0, 232, 1200, 252), stripes(60, 0), [10, 11])
    stones = [(330, 560, 110, 70), (760, 500, 80, 55), (900, 740, 120, 70), (520, 790, 60, 40)]
    stone_mask = np.zeros((cv.h, cv.w), dtype=bool)
    for cx, cy, rx, ry in stones:
        stone_mask |= cv.ellipse(cx, cy, rx, ry)
    sand = cv.rect(0, 330, 1200, 900) & ~stone_mask
    dist_pattern = around(stone_mask, 22)

    def rake(x: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
        near = dist_pattern(x, y, m)
        lines = np.floor((y - 330) / 22).astype(np.int64)
        seg = np.floor(x / 200).astype(np.int64)
        return np.where(near < 5, near, 1000 + lines * 100 + seg)

    cv.fill(sand, rake, [0, 1])
    for cx, cy, rx, ry in stones:
        inner = cv.border(cv.ellipse(cx, cy, rx, ry), 14, [3, 4], rays(cx, cy, 10))
        cv.fill(inner, voronoi(34, seed=int(cx)), [5, 6, 7], "random")
    trunk = cv.line([(140, 900), (150, 720), (120, 560), (170, 430), (150, 330)], 46)
    branch1 = cv.line([(140, 600), (260, 520), (380, 470)], 22)
    branch2 = cv.line([(160, 450), (60, 380), (20, 300)], 20)
    branch3 = cv.line([(150, 350), (260, 260), (330, 180)], 18)
    cv.fill(trunk | branch1 | branch2 | branch3, stripes(26, 30), [10, 11])
    for k, (bx, by) in enumerate([(380, 460), (300, 500), (40, 300), (100, 360), (330, 170), (250, 240), (210, 190), (430, 410), (60, 230)]):
        r = 34 + (k % 3) * 8
        petals = cv.circle(bx, by, r)
        cv.fill(petals, cross(rays(bx, by, 5, rot=k * 13), rings(bx, by, r * 0.45)), [8, 9, 11])
    lx = 1080
    lantern = (
        cv.rect(lx - 22, 520, lx + 22, 640) | cv.rect(lx - 60, 640, lx + 60, 665)
        | cv.rect(lx - 48, 455, lx + 48, 520) | cv.poly([(lx - 80, 455), (lx + 80, 455), (lx, 395)])
        | cv.rect(lx - 50, 665, lx + 50, 690)
    )
    cv.fill(lantern, grid(26, 0, 30), [5, 6])
    cv.fill(cv.rect(lx - 26, 470, lx + 26, 508), grid(26), [8, 9])
    return cv


def lake_cabin() -> Canvas:
    cv = Canvas(1200, 850, [
        "#FEFAE0", "#E9EDC9", "#CCD5AE", "#A3B18A", "#588157", "#3A5A40", "#BC6C25",
        "#DDA15E", "#8C2F39", "#B23A48", "#FFE5A0", "#6D9DC5", "#A9D6E5", "#FFFFFF",
    ], seed=14)
    radial_sky(cv, cv.full(), 250, 170, 50, 12, [10, 0, 1, 12, 12], offset=70)
    cv.fill(cv.circle(250, 170, 70), web(250, 170, 24, 8, double_every=2), [10, 7])
    for cx, cy, s in [(620, 120, 60), (980, 170, 75)]:
        cv.fill(cv.cloud(cx, cy, s), echo(15), [13, 12])
    hill = ridge(cv.rng, 420, 80, 160)
    cv.fill(cv.below(hill), cross(follow(hill, 30), stripes(120, 0)), [2, 3, 1])
    for tx, ty, r in [(130, 420, 85), (240, 450, 70), (1000, 410, 90), (1110, 450, 75)]:
        cv.fill(cv.rect(tx - 10, ty + r * 0.6, tx + 10, ty + r * 1.6), stripes(10, 0), [6, 7])
        cv.fill(cv.circle(tx, ty, r), scales(24), [3, 4, 5], "random")
    lawn_curve = lambda x: 560 + 20 * np.sin(x / 140)  # noqa: E731
    cv.fill(cv.below(lawn_curve), cross(follow(lawn_curve, 28), voronoi(70, seed=6)), [3, 2, 4], "random")
    hx, hy, hw, hh = 600, 560, 190, 170
    cv.fill(cv.rect(hx + 70, hy - hh - 120, hx + 110, hy - hh), bricks(20, 14), [8, 9])
    cv.fill(cv.rect(hx - hw, hy - hh, hx + hw, hy), stripes(22), [6, 7])
    roof = cv.poly([(hx - hw - 40, hy - hh + 8), (hx, hy - hh - 150), (hx + hw + 40, hy - hh + 8)])
    cv.fill(roof, scales(22), [8, 9], "random")
    cv.fill(cv.poly([(hx - 50, hy - hh - 20), (hx, hy - hh - 100), (hx + 50, hy - hh - 20)]), rings(hx, hy - hh - 40, 14), [10, 7])
    for wx in (hx - 120, hx + 120):
        cv.fill(cv.rect(wx - 45, hy - 135, wx + 45, hy - 55), grid(45, 0, 40), [10, 12])
        cv.fill(cv.rect(wx - 55, hy - 55, wx + 55, hy - 40), stripes(30, 0), [6, 9])
    cv.fill(cv.rect(hx - 35, hy - 120, hx + 35, hy), stripes(17, 0), [5, 6])
    for k, (sx, sy, r) in enumerate([(hx + 95, hy - hh - 150, 22), (hx + 120, hy - hh - 195, 28), (hx + 160, hy - hh - 245, 34)]):
        cv.fill(cv.circle(sx, sy, r), echo(10), [13, 1])
    lake_curve = lambda x: 690 + 12 * np.sin(x / 90)  # noqa: E731
    cv.fill(cv.below(lake_curve), cross(waves(22, 6, 100), stripes(130, 0)), [11, 12, 13])
    dock = cv.poly([(560, 600), (640, 600), (700, 850), (520, 850)]) & cv.below(lambda x: 640 + 0 * x)
    cv.fill(dock, stripes(26), [7, 6])
    path = (cv.yy > hy) & (cv.yy < 650) & (np.abs(cv.xx - hx) < 35 + (cv.yy - hy) * 0.6)
    cv.fill(path & ~dock, voronoi(30, seed=1), [2, 1, 7], "random")
    for k in range(10):
        fx, fy = cv.rng.uniform(60, 1140), cv.rng.uniform(590, 660)
        if abs(fx - hx) < 150:
            continue
        cv.fill(cv.circle(fx, fy, 20), cross(rays(fx, fy, 6, rot=k * 17), rings(fx, fy, 9)), [9, 10, 13])
    return cv


def window_sill() -> Canvas:
    cv = Canvas(950, 1150, [
        "#F5EBE0", "#E3D5CA", "#D5BDAF", "#A3B18A", "#588157", "#344E41", "#BC6C25",
        "#DDA15E", "#9C6644", "#6D9DC5", "#BDE0FE", "#FFAFCC", "#CDB4DB", "#FFC8DD", "#FFE5A0",
    ], seed=31)
    cv.fill(cv.full(), cross(diamonds(70), dots(70, 16)), [0, 1, 2], "random")
    win = cv.rect(160, 120, 790, 760)
    radial_sky(cv, win, 640, 330, 40, 10, [14, 13, 10, 10], offset=45)
    cv.fill(cv.circle(640, 330, 45), echo(14), [14, 7])
    hill1 = ridge(cv.rng, 560, 70, 120)
    cv.fill(win & cv.below(hill1), cross(follow(hill1, 26), stripes(110, 0)), [3, 4])
    hill2 = ridge(cv.rng, 650, 50, 90)
    cv.fill(win & cv.below(hill2), cross(follow(hill2, 26), stripes(90, 0, 30)), [4, 5, 3])
    frame = cv.rect(140, 100, 810, 780) & ~win
    cv.fill(frame, stripes(60, 0), [8, 6])
    cv.fill(cv.rect(460, 120, 490, 760) | cv.rect(160, 430, 790, 455), stripes(50, 0), [8, 6])
    for side in (-1, 1):
        outer = 100 if side < 0 else 850
        inner_pts = []
        for t in np.linspace(0, 1, 24):
            reach = 190 - 120 * (t / 0.55) ** 0.8 if t < 0.55 else 70 + 110 * (t - 0.55) / 0.45
            inner_pts.append((outer - side * reach, 80 + 720 * t))
        cv.fill(cv.poly([(outer, 80)] + inner_pts + [(outer, 800)]), cross(waves(26, 8, 150, angle=0), stripes(120)), [11, 12, 13])
    cv.fill(cv.rect(60, 50, 890, 85), stripes(40, 0), [8, 7])
    sill = cv.rect(80, 780, 870, 840)
    cv.fill(sill, cross(waves(14, 3, 200), stripes(160, 0)), [7, 6])
    cv.fill(cv.rect(80, 840, 870, 1150), cross(diamonds(80), dots(80, 18)), [1, 2, 0], "random")
    pots = [(240, 690, 70, [6, 7]), (475, 700, 60, [9, 10]), (700, 690, 70, [11, 12])]
    for px, top, w, scheme in pots:
        pot = cv.poly([(px - w, top), (px + w, top), (px + w * 0.75, 780), (px - w * 0.75, 780)])
        cv.fill(pot, cross(stripes(26), stripes(40, 0)), scheme)
        cv.fill(cv.rect(px - w - 10, top - 18, px + w + 10, top + 4), stripes(30, 0), scheme[::-1])
    for k, ang in enumerate([-150, -120, -90, -60, -30]):
        length = 150 if ang == -90 else 120
        leaf = cv.petal(240, 672, length, 50, ang)
        cv.fill(leaf, chevron_axis(16, 240, 672, ang, 0.7), [3, 4, 5])
    cv.fill(cv.line([(475, 680), (475, 520)], 70), stripes(14, 0), [4, 3])
    for k in range(5):
        cv.solid(cv.circle(475 + (k % 2 * 2 - 1) * 35, 540 + k * 30, 7), 14)
    cv.solid(cv.line([(700, 672), (690, 560), (700, 470)], 12), 5)
    for lx, ly, ang in [(690, 600, 200), (700, 560, -20)]:
        cv.fill(cv.petal(lx, ly, 70, 32, ang), chevron_axis(14, lx, ly, ang, 0.7), [3, 4])
    cv.fill(cv.circle(700, 450, 62), cross(rays(700, 450, 10), rings(700, 450, 22)), [11, 13, 12])
    cv.fill(cv.circle(700, 450, 20), dots(14, 4), [14, 7])
    return cv


def hot_air_balloons() -> Canvas:
    cv = Canvas(1000, 1150, [
        "#E0F2F1", "#B2DFDB", "#80CBC4", "#FFF8E1", "#FFCC80", "#FF8A65", "#E57373",
        "#BA68C8", "#7986CB", "#4FC3F7", "#AED581", "#FFD54F", "#8D6E63", "#5D4037", "#43A047",
    ], seed=17)
    cv.fill(cv.full(), cross(waves(48, 14, 400), stripes(130, 0)), [0, 3, 1], "gradient", shade=waves(48, 14, 400))
    for cx, cy, s in [(160, 250, 70), (820, 120, 60), (700, 600, 55), (450, 80, 50), (900, 470, 45)]:
        cv.fill(cv.cloud(cx, cy, s), echo(14), [3, 0])
    for bx, by in [(520, 200), (570, 175), (300, 600)]:
        cv.solid(cv.line([(bx - 22, by - 8), (bx, by + 4), (bx + 22, by - 8)], 7), 13)
    hill1 = ridge(cv.rng, 930, 80, 150)
    cv.fill(cv.below(hill1), cross(follow(hill1, 30), stripes(120, 0)), [2, 10, 1])
    hill2 = ridge(cv.rng, 1030, 50, 110)
    cv.fill(cv.below(hill2), cross(follow(hill2, 28), voronoi(90, seed=3)), [10, 14, 2], "random")
    balloons = [(330, 360, 170, [5, 11, 6, 4]), (760, 300, 110, [8, 9, 7]), (620, 700, 90, [6, 11, 5]), (160, 780, 70, [9, 7, 8])]
    for bx, by, r, scheme in balloons:
        env = cv.circle(bx, by, r) | cv.poly([(bx - r * 0.97, by + r * 0.25), (bx + r * 0.97, by + r * 0.25), (bx + r * 0.25, by + r * 1.35), (bx - r * 0.25, by + r * 1.35)])
        gores = rays(bx, by + r * 3.2, 9, rot=-90 - 2.5)
        cv.fill(env, cross(lambda x, y, m, g=gores: g(x, y, m), stripes(r * 0.42)), scheme)
        by2 = by + r * 1.35
        for dx in (-0.25, 0.25):
            cv.solid(cv.line([(bx + dx * r, by2), (bx + dx * r * 0.6, by2 + r * 0.35)], max(4, r * 0.04)), 13)
        basket = cv.rect(bx - r * 0.22, by2 + r * 0.33, bx + r * 0.22, by2 + r * 0.6)
        cv.fill(basket, grid(max(12, r * 0.1)), [12, 4])
    return cv
