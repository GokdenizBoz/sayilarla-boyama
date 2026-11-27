"""Flowers and plants."""

from __future__ import annotations

import math

import numpy as np

from ..tangle import (
    Canvas,
    bricks,
    chevron_axis,
    cross,
    curls,
    diamonds,
    dots,
    echo,
    follow,
    grid,
    hexes,
    rays,
    ridge,
    rings,
    scales,
    stripes,
    swirl,
    voronoi,
    waves,
    web,
)
from .animals import echo_background


def lotus() -> Canvas:
    cv = Canvas(1000, 1000, [
        "#FFF1E6", "#FDE2E4", "#FAD2E1", "#F5A3C7", "#E56B9F", "#B5179E", "#FFD166",
        "#06D6A0", "#118AB2", "#073B4C", "#8ECAE6", "#2A9D8F", "#264653", "#CDB4DB",
    ], seed=40)
    bx, by = 500, 700
    cv.fill(cv.full(), cross(rays(bx, by, 28), rings(bx, by, 70, 40)), [0, 1, 13, 0, 10], "gradient", shade=rings(bx, by, 70, 40))
    water = cv.rect(0, 720, 1000, 1000)
    cv.fill(water, cross(waves(24, 8, 120), stripes(130, 0)), [10, 8, 9])
    for lx, ly, rx, ry in [(200, 800, 210, 60), (800, 820, 200, 55), (500, 930, 260, 55)]:
        leaf = cv.ellipse(lx, ly, rx, ry) & ~cv.poly([(lx, ly), (lx + rx * 1.1, ly - 12), (lx + rx * 1.1, ly + 25)])
        cv.fill(leaf, cross(rays(lx, ly, 14), rings(lx, ly, rx * 0.35)), [7, 11, 12])
    layers = [
        (range(-175, 0, 22), 340, 115, [2, 3, 13]),
        (range(-155, -20, 27), 300, 135, [3, 4, 2]),
        (range(-125, -50, 32), 250, 145, [4, 5, 3]),
    ]
    for angles, length, width, scheme in layers:
        for ang in angles:
            cv.fill(cv.petal(bx, by, length, width, ang), chevron_axis(20, bx, by, ang, 0.55), scheme)
    cv.fill(cv.ellipse(bx, by - 15, 60, 34), dots(18, 6), [6, 3])
    for k in range(9):
        x, y = cv.rng.uniform(60, 940), cv.rng.uniform(60, 300)
        if abs(x - 500) < 330 and y > 150:
            continue
        cv.fill(cv.circle(x, y, 16), rings(x, y, 7), [6, 0])
    return cv


def sunflower() -> Canvas:
    cv = Canvas(900, 1100, [
        "#FFFDF5", "#FFF3C4", "#A0C4FF", "#BDE0FE", "#FFD60A", "#FFC300", "#F48C06",
        "#6A040F", "#9D4E15", "#3A0CA3", "#55A630", "#2B9348", "#80B918", "#5E3023",
    ], seed=44)
    cx, cy = 450, 400
    stem = cv.line([(450, 520), (465, 800), (450, 1100)], 42)
    leaves = [(458, 760, 230, 100, -25), (458, 900, 230, 100, 205)]
    leaf_mask = np.zeros((cv.h, cv.w), dtype=bool)
    for lx, ly, length, width, ang in leaves:
        leaf_mask |= cv.petal(lx, ly, length, width, ang)
    head = cv.circle(cx, cy, 330)
    echo_background(cv, head | stem | leaf_mask, 32, 18, cx, cy, [0, 1, 3])
    cv.fill(stem, stripes(30, 100), [11, 10])
    for lx, ly, length, width, ang in leaves:
        cv.fill(cv.petal(lx, ly, length, width, ang), chevron_axis(18, lx, ly, ang, 0.6), [10, 11, 12])
    for k in range(18):
        ang = k * 20 + 10
        cv.fill(cv.petal(cx, cy, 320, 95, ang), chevron_axis(24, cx, cy, ang, 0.4), [5, 6])
    for k in range(18):
        ang = k * 20
        cv.fill(cv.petal(cx, cy, 270, 90, ang), chevron_axis(24, cx, cy, ang, 0.4), [4, 5])
    disk = cv.circle(cx, cy, 135)
    cv.fill(disk, cross(swirl(cx, cy, 70, 8), swirl(cx, cy, 70, -13)), [8, 13, 7, 6], "random")
    cv.fill(cv.circle(cx, cy, 30), rings(cx, cy, 12), [6, 8])
    return cv


def zen_leaf() -> Canvas:
    cv = Canvas(900, 1100, [
        "#F7F7F2", "#E4E6C3", "#88B04B", "#4F772D", "#31572C", "#ECF39E", "#90A955",
        "#D4A373", "#BC6C25", "#FAEDCD", "#E9C46A", "#264653", "#2A9D8F", "#E76F51",
    ], seed=48)
    bx, by = 450, 1020
    leaf = cv.petal(bx, by - 40, 900, 600, -90)
    stalk = cv.line([(bx, by - 60), (bx, 1100)], 26)
    echo_background(cv, leaf | stalk, 30, 20, 450, 560, [0, 1, 9])
    cv.solid(stalk, 4)
    section_key = chevron_axis(130, bx, by - 40, -90, 0.6)(cv.xx[leaf], cv.yy[leaf], leaf)
    full_key = np.full((cv.h, cv.w), np.iinfo(np.int64).min, dtype=np.int64)
    full_key[leaf] = section_key
    patterns = [
        (lambda c: scales(22), [2, 6, 5]),
        (lambda c: stripes(18, 45), [3, 6]),
        (lambda c: dots(36, 12), [5, 2, 10]),
        (lambda c: grid(30, 20), [6, 5, 4]),
        (lambda c: rings(c[0], c[1], 18), [2, 10, 5]),
        (lambda c: hexes(22), [3, 6, 12]),
        (lambda c: waves(18, 6, 70, 30), [4, 6]),
        (lambda c: voronoi(34, seed=3), [2, 5, 6], ),
        (lambda c: diamonds(32), [12, 5, 2]),
        (lambda c: cross(rays(c[0], c[1], 10), rings(c[0], c[1], 26)), [10, 13, 7]),
        (lambda c: curls(64, 11), [2, 6, 10]),
    ]
    for i, key in enumerate(np.unique(section_key)):
        mask = full_key == key
        center = (float(cv.xx[mask].mean()), float(cv.yy[mask].mean()))
        make, scheme = patterns[i % len(patterns)]
        cv.fill(mask, make(center), scheme, "random")
    vein = cv.line([(bx, by - 40), (bx, 140)], 14)
    cv.solid(vein, 8)
    return cv


def tree_of_life() -> Canvas:
    cv = Canvas(1000, 1100, [
        "#FDFCDC", "#FED9B7", "#F07167", "#00AFB9", "#0081A7", "#2D6A4F", "#40916C",
        "#95D5B2", "#D8F3DC", "#7F5539", "#B08968", "#E6CCB2", "#FFB703", "#FB8500",
    ], seed=52)
    cx, cy, cr = 500, 430, 360
    canopy = cv.circle(cx, cy, cr)
    trunk = cv.poly([(430, 1000), (570, 1000), (535, 640), (465, 640)])
    roots = cv.line([(450, 990), (330, 1050), (220, 1060)], 26) | cv.line([(550, 990), (670, 1050), (780, 1060)], 26)
    ground_curve = ridge(cv.rng, 1000, 25, 140)
    ground = cv.below(ground_curve)
    echo_background(cv, canopy | trunk | ground, 30, 24, cx, cy, [0, 1, 11])
    cv.fill(ground, cross(follow(ground_curve, 24), voronoi(70, seed=2)), [7, 6, 8], "random")
    cv.fill(canopy, cross(rings(cx, cy, 60), rays(cx, cy, 20)), [8, 7], "seq")
    branches = [
        [(500, 650), (500, 420), (500, 120)],
        [(500, 600), (380, 480), (230, 380)],
        [(500, 600), (620, 480), (770, 380)],
        [(500, 520), (360, 330), (300, 190)],
        [(500, 520), (640, 330), (700, 190)],
        [(500, 700), (330, 630), (190, 560)],
        [(500, 700), (670, 630), (810, 560)],
    ]
    branch_mask = np.zeros((cv.h, cv.w), dtype=bool)
    for pts in branches:
        branch_mask |= cv.line(pts, 26)
    cv.fill(trunk | branch_mask | roots, cross(waves(22, 6, 120, angle=0), stripes(90)), [9, 10])
    for ring_r, count, size in [(330, 22, 70), (240, 16, 64), (150, 10, 58)]:
        for k in range(count):
            a = 2 * math.pi * (k + 0.5 * (ring_r % 2)) / count
            lx, ly = cx + (ring_r - size * 0.4) * math.cos(a), cy + (ring_r - size * 0.4) * math.sin(a)
            ang = math.degrees(a)
            if ly > 700:
                continue
            cv.fill(cv.petal(lx, ly, size, size * 0.55, ang), chevron_axis(12, lx, ly, ang, 0.6), [5, 6])
    for k in range(14):
        a = 2 * math.pi * k / 14 + 0.2
        fx, fy = cx + 200 * math.cos(a), cy + 200 * math.sin(a)
        if fy > 650:
            continue
        cv.fill(cv.circle(fx, fy, 22), rings(fx, fy, 8), [2, 12, 13])
    for bx, by in [(140, 140), (860, 160)]:
        bird = cv.ellipse(bx, by, 55, 32) | cv.circle(bx + 45, by - 25, 22)
        cv.fill(bird, scales(12), [3, 4], "random")
        cv.solid(cv.poly([(bx + 64, by - 28), (bx + 86, by - 20), (bx + 64, by - 14)]), 13)
    return cv
