"""Core paint-by-number logic: split an image into numbered regions."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy import ndimage

RGB = tuple[int, int, int]

BLANK: RGB = (255, 255, 255)
HIGHLIGHT: RGB = (196, 196, 196)
OUTLINE: RGB = (110, 110, 110)


@dataclass(frozen=True)
class Region:
    """A connected area that must be painted with a single palette color."""

    id: int  # 1-based label in Puzzle.labels
    color_index: int  # 0-based palette index
    area: int
    label_pos: tuple[int, int]  # (x, y) where the number is drawn
    label_radius: float  # free space around label_pos, in pixels

    @property
    def number(self) -> int:
        return self.color_index + 1


@dataclass
class Puzzle:
    palette: list[RGB]
    labels: np.ndarray  # (H, W) int32, values 1..N
    region_colors: np.ndarray  # (N + 1,) color index per label, [0] = -1
    regions: list[Region]  # regions[i].id == i + 1
    outline: np.ndarray  # (H, W) bool
    bboxes: np.ndarray  # (N, 4) int32 rows of y0, y1, x0, x1 per region (index = id - 1)
    edge_dist: np.ndarray  # (H, W) uint8: distance to the nearest region border, in 1/16 pixel
    line_width: int = 2

    def region_slice(self, region_id: int) -> tuple[slice, slice]:
        y0, y1, x0, x1 = (int(v) for v in self.bboxes[region_id - 1])
        return slice(y0, y1), slice(x0, x1)

    def pixel_color(
        self, region_id: int, painted: bool, selected: int | None, highlight: RGB = HIGHLIGHT
    ) -> tuple[RGB, RGB]:
        """Fill and outline color of a region in the current (unfinished) state."""
        color = self.palette[int(self.region_colors[region_id])]
        if painted:
            return color, tuple(c * 3 // 4 for c in color)  # type: ignore[return-value]
        if selected is not None and self.region_colors[region_id] == selected:
            return highlight, OUTLINE
        return BLANK, OUTLINE

    def state_luts(
        self, shown: np.ndarray, selected: int | None, finished: bool, highlight: RGB = HIGHLIGHT
    ) -> tuple[np.ndarray, np.ndarray]:
        """Per-region fill and line colors, (N + 1, 3) uint8 each."""
        pal = np.array(self.palette, dtype=np.uint8).reshape(-1, 3)
        colors = self.region_colors
        fill = np.empty((colors.size, 3), dtype=np.uint8)
        line = np.empty((colors.size, 3), dtype=np.uint8)
        fill[:] = BLANK
        line[:] = OUTLINE
        if finished:
            fill[1:] = pal[colors[1:]]
            line[1:] = (fill[1:].astype(np.uint16) * 7 // 8).astype(np.uint8)
            return fill, line
        fill[shown] = pal[colors[shown]]
        line[shown] = (fill[shown].astype(np.uint16) * 3 // 4).astype(np.uint8)
        if selected is not None:
            fill[(~shown) & (colors == selected)] = highlight
        fill[0] = BLANK
        line[0] = OUTLINE
        return fill, line

    @property
    def width(self) -> int:
        return int(self.labels.shape[1])

    @property
    def height(self) -> int:
        return int(self.labels.shape[0])

    @property
    def region_count(self) -> int:
        return len(self.regions)

    def region_at(self, x: int, y: int) -> Region | None:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.regions[int(self.labels[y, x]) - 1]
        return None

    def new_painted(self) -> np.ndarray:
        """Return an empty painted-state array indexed by region id."""
        return np.zeros(self.region_count + 1, dtype=bool)

    def remaining(self, painted: np.ndarray, color_index: int) -> int:
        return int(np.count_nonzero((self.region_colors == color_index) & ~painted))

    def total(self, color_index: int) -> int:
        return int(np.count_nonzero(self.region_colors == color_index))

    def is_complete(self, painted: np.ndarray) -> bool:
        return bool(painted[1:].all())

    def progress(self, painted: np.ndarray) -> float:
        if self.region_count == 0:
            return 1.0
        return float(np.count_nonzero(painted[1:])) / self.region_count


def _split_components(cells: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Split every cell id into 4-connected components.

    Returns (labels 1..N, source cell id per label with [0] = -1).
    """
    shifted = cells.astype(np.int64) - int(cells.min()) + 1
    labels = np.zeros(cells.shape, dtype=np.int32)
    sources: list[int] = [-1]
    next_id = 0
    for idx, sl in enumerate(ndimage.find_objects(shifted)):
        if sl is None:
            continue
        inside = shifted[sl] == idx + 1
        lab, count = ndimage.label(inside)
        labels[sl][inside] = lab[inside] + next_id
        sources.extend([int(cells[sl][inside][0])] * count)
        next_id += count
    return labels, np.array(sources, dtype=np.int64)


def _absorb(labels: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """Give each target label to the neighbor it shares the longest border with."""
    labels = labels.copy()
    h, w = labels.shape
    objects = ndimage.find_objects(labels)
    source = labels.copy()
    target_set = np.asarray(targets)
    for lab in targets:
        sl0 = objects[int(lab) - 1]
        if sl0 is None:
            continue
        ys, xs = sl0
        sl = (
            slice(max(ys.start - 1, 0), min(ys.stop + 1, h)),
            slice(max(xs.start - 1, 0), min(xs.stop + 1, w)),
        )
        inside = source[sl] == lab
        ring = ndimage.binary_dilation(inside) & ~inside
        neighbors = source[sl][ring]
        # prefer neighbors that stay, so two slivers never just swap into each other
        stable = neighbors[~np.isin(neighbors, target_set)]
        if stable.size:
            neighbors = stable
        if neighbors.size:
            labels[sl][inside] = np.bincount(neighbors).argmax()
    return labels


def _merge_small(labels: np.ndarray, min_area: int, passes: int = 4) -> np.ndarray:
    """Absorb components smaller than min_area into their neighbors."""
    for _ in range(passes):
        areas = np.bincount(labels.ravel())
        small = np.nonzero((areas > 0) & (areas < min_area))[0]
        small = small[small > 0]
        if small.size == 0 or small.size >= np.count_nonzero(areas[1:]):
            break
        labels = _absorb(labels, small)
    return labels


def _compact(labels: np.ndarray, label_colors: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Renumber labels 1..N after merges; label_colors is indexed by old label - 1."""
    keep = np.unique(labels)
    remap = np.zeros(int(labels.max()) + 1, dtype=np.int32)
    remap[keep] = np.arange(1, keep.size + 1, dtype=np.int32)
    return remap[labels], label_colors[keep - 1]


def _outline(labels: np.ndarray, line_width: int) -> np.ndarray:
    outline = np.zeros(labels.shape, dtype=bool)
    dx = labels[:, 1:] != labels[:, :-1]
    dy = labels[1:, :] != labels[:-1, :]
    outline[:, 1:] |= dx
    outline[1:, :] |= dy
    if line_width >= 2:
        outline[:, :-1] |= dx
        outline[:-1, :] |= dy
    if line_width > 2:
        outline = ndimage.binary_dilation(outline, iterations=(line_width - 1) // 2)
    return outline


def build_puzzle_from_cells(
    cells: np.ndarray,
    cell_colors: np.ndarray | list[int],
    palette: list[RGB],
    min_area: int = 0,
    line_width: int = 1,
    min_radius: float = 0.0,
) -> Puzzle:
    """Build a puzzle from a cell-id map; cell_colors[cell_id] is a palette index.

    Neighboring cells keep their border even when they share a color. Regions
    smaller than min_area pixels, or thinner than min_radius pixels between
    their outlines (slivers nobody can click), are merged into a neighbor.
    """
    cells = np.asarray(cells)
    cell_colors = np.asarray(cell_colors, dtype=np.int64)
    if cells.ndim != 2 or cells.size == 0:
        raise ValueError("cells must be a non-empty 2D array")
    if cells.min() < 0 or cells.max() >= cell_colors.size:
        raise ValueError("cells contain ids without a color")
    used_colors = np.unique(cell_colors[np.unique(cells)])
    if used_colors.min() < 0 or used_colors.max() >= len(palette):
        raise ValueError("cell colors outside the palette")

    labels, sources = _split_components(cells)
    label_colors = cell_colors[sources[1:]]
    if min_area > 1:
        labels, label_colors = _compact(_merge_small(labels, min_area), label_colors)

    for attempt in range(3):
        count = int(label_colors.size)
        outline = _outline(labels, line_width)
        free = ~outline
        free[0, :] = free[-1, :] = free[:, 0] = free[:, -1] = False
        dist = ndimage.distance_transform_edt(free)
        ids = np.arange(1, count + 1)
        radii = np.atleast_1d(ndimage.maximum(dist, labels, ids))
        thin = ids[radii < min_radius]
        if attempt == 2 or thin.size == 0 or thin.size >= count:
            break
        labels, label_colors = _compact(_absorb(labels, thin), label_colors)

    # Drop unused palette colors so every swatch on the palette bar is needed.
    used = np.unique(label_colors)
    color_remap = np.full(len(palette), -1, dtype=np.int32)
    color_remap[used] = np.arange(used.size, dtype=np.int32)
    colors = np.concatenate([[-1], color_remap[label_colors]]).astype(np.int32)
    palette = [tuple(int(v) for v in palette[u]) for u in used]  # type: ignore[misc]

    positions = ndimage.maximum_position(dist, labels, ids)
    areas = np.bincount(labels.ravel(), minlength=count + 1)[1:]
    bboxes = np.array(
        [(s[0].start, s[0].stop, s[1].start, s[1].stop) for s in ndimage.find_objects(labels)],
        dtype=np.int32,
    ).reshape(-1, 4)

    regions = [
        Region(
            id=int(rid),
            color_index=int(colors[rid]),
            area=int(areas[rid - 1]),
            label_pos=(int(positions[rid - 1][1]), int(positions[rid - 1][0])),
            label_radius=float(radii[rid - 1]),
        )
        for rid in ids
    ]
    return Puzzle(
        palette=palette, labels=labels, region_colors=colors, regions=regions, outline=outline,
        bboxes=bboxes, edge_dist=edge_distance(labels), line_width=line_width,
    )


def edge_distance(labels: np.ndarray) -> np.ndarray:
    """Distance of every pixel to the nearest border between regions, as uint8 in 1/16 px.

    Interpolating this field gives smooth, resolution-independent outlines.
    """
    return np.clip(_smooth_edge_field(labels) * 16, 0, 255).astype(np.uint8)


def _smooth_edge_field(labels: np.ndarray) -> np.ndarray:
    band = _outline(labels, 2)
    d = ndimage.distance_transform_edt(~band).astype(np.float32)
    # A light blur removes the pixel staircase so contours of the field run smoothly;
    # the offset re-calibrates it so a pixel next to a border reads 0.5 again.
    d = ndimage.gaussian_filter(d, EDGE_BLUR) - _edge_offset() + 0.5
    return np.maximum(d, 0.0)


EDGE_BLUR = 1.0


@lru_cache(maxsize=1)
def _edge_offset() -> float:
    """Blurred field value right next to a straight border."""
    probe = np.zeros((16, 16), dtype=np.int32)
    probe[:, 8:] = 1
    band = _outline(probe, 2)
    d = ndimage.gaussian_filter(ndimage.distance_transform_edt(~band).astype(np.float32), EDGE_BLUR)
    return float(d[8, 7])


def save_puzzle(path, puzzle: Puzzle) -> None:  # noqa: ANN001 - str or Path
    """Store a puzzle compactly (outline is rebuilt on load)."""
    n = puzzle.region_count
    np.savez_compressed(
        path,
        labels=puzzle.labels.astype(np.int16 if n < 32767 else np.int32),
        region_colors=puzzle.region_colors,
        palette=np.array(puzzle.palette, dtype=np.uint8).reshape(-1, 3),
        bboxes=puzzle.bboxes,
        label_pos=np.array([r.label_pos for r in puzzle.regions], dtype=np.int32).reshape(-1, 2),
        label_radius=np.array([r.label_radius for r in puzzle.regions], dtype=np.float32),
        area=np.array([r.area for r in puzzle.regions], dtype=np.int64),
        edge_dist=puzzle.edge_dist,
        line_width=np.array([puzzle.line_width]),
    )


def load_puzzle_file(path) -> Puzzle:  # noqa: ANN001 - str or Path
    with np.load(path) as data:
        labels = data["labels"].astype(np.int32)
        colors = data["region_colors"].astype(np.int32)
        pos, rad, area = data["label_pos"], data["label_radius"], data["area"]
        line_width = int(data["line_width"][0])
        regions = [
            Region(
                id=i + 1, color_index=int(colors[i + 1]), area=int(area[i]),
                label_pos=(int(pos[i][0]), int(pos[i][1])), label_radius=float(rad[i]),
            )
            for i in range(colors.size - 1)
        ]
        return Puzzle(
            palette=[tuple(int(v) for v in row) for row in data["palette"]],  # type: ignore[misc]
            labels=labels, region_colors=colors, regions=regions,
            outline=_outline(labels, line_width), bboxes=data["bboxes"].astype(np.int32),
            edge_dist=data["edge_dist"], line_width=line_width,
        )


def build_puzzle(index_map: np.ndarray, palette: list[RGB], min_area: int = 0, line_width: int = 1) -> Puzzle:
    """Build a puzzle from a 2D array of palette indices (same-color areas merge)."""
    index_map = np.asarray(index_map, dtype=np.int32)
    if index_map.ndim != 2 or index_map.size == 0:
        raise ValueError("index_map must be a non-empty 2D array")
    if index_map.min() < 0 or index_map.max() >= len(palette):
        raise ValueError("index_map contains indices outside the palette")
    return build_puzzle_from_cells(index_map, np.arange(len(palette)), palette, min_area, line_width)


@lru_cache(maxsize=2)
def paper_texture(shape: tuple[int, int], seed: int = 7) -> np.ndarray:
    """Multiplicative paper grain around 1.0: fine speckle plus soft blotches."""
    rng = np.random.default_rng(seed)
    h, w = shape
    fine = ndimage.gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), 0.8)
    soft = ndimage.gaussian_filter(rng.standard_normal((h // 8 + 1, w // 8 + 1)).astype(np.float32), 2.0)
    soft = np.kron(soft, np.ones((8, 8), dtype=np.float32))[:h, :w]
    grain = 0.975 + 0.022 * fine / (fine.std() + 1e-6) + 0.015 * soft / (soft.std() + 1e-6)
    grain.setflags(write=False)
    return grain


def render(
    puzzle: Puzzle,
    painted: np.ndarray,
    selected: int | None = None,
    finished: bool = False,
    texture: bool = False,
    highlight: RGB = HIGHLIGHT,
) -> np.ndarray:
    """Render the puzzle state to an (H, W, 3) uint8 image at its own resolution.

    texture adds a subtle paper grain to a finished picture.
    """
    fill, line = puzzle.state_luts(painted, selected, finished, highlight)
    image = fill[puzzle.labels]
    image[puzzle.outline] = line[puzzle.labels[puzzle.outline]]
    if finished and texture:
        image = (image.astype(np.float32) * paper_texture(image.shape[:2])[..., None]).clip(0, 255).astype(np.uint8)
    return image
