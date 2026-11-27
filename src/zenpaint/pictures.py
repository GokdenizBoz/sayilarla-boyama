"""Picture catalog: built-in zentangle scenes, generated ones, user photos and an on-disk cache."""

from __future__ import annotations

import datetime as dt
import json
import pickle
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

from .puzzle import RGB, Puzzle, load_puzzle_file, render, save_puzzle
from .scenes import animals, landscapes, patterns, places, plants
from .tangle import (
    Canvas,
    bricks,
    cross,
    curls,
    diamonds,
    dots,
    hexes,
    rays,
    rings,
    scales,
    solid,
    stripes,
    voronoi,
    waves,
)

GEN_VERSION = 6 # bump when built-in pictures change so old caches/progress are ignored
THUMB_SIZE = 220
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
USER_CATEGORY = "Resimlerim"
CATEGORIES = ["Manzaralar", "Sakin Mekanlar", "Hayvanlar", "Çiçekler & Bitkiler", "Mandalalar", "Desenler", USER_CATEGORY]
GENERATED = {"Mandalalar": ("mandala", "Mandala"), "Desenler": ("pattern", "Desen")}


@dataclass(frozen=True)
class PictureSpec:
    id: str
    title: str
    category: str
    build: Callable[[], Puzzle]
    version: str = str(GEN_VERSION)

    @property
    def save_key(self) -> str:
        return f"{self.id}@{self.version}"


@dataclass(frozen=True)
class Preview:
    """What the gallery needs without loading the full picture."""

    region_count: int
    thumb: np.ndarray  # (h, w, 3) uint8 line art, fits THUMB_SIZE


def _scene(fn: Callable[[], Canvas]) -> Callable[[], Puzzle]:
    return lambda: fn().build(min_area=200)


_BUILTIN: list[tuple[str, str, str, Callable[[], Canvas]]] = [
    ("lake_sunset", "Gölde Gün Batımı", "Manzaralar", landscapes.lake_sunset),
    ("mountain_valley", "Dağ Vadisi", "Manzaralar", landscapes.mountain_valley),
    ("ocean_waves", "Okyanus", "Manzaralar", landscapes.ocean_waves),
    ("desert_night", "Çölde Gece", "Manzaralar", landscapes.desert_night),
    ("pine_forest", "Çam Ormanı", "Manzaralar", landscapes.pine_forest),
    ("lighthouse", "Deniz Feneri", "Sakin Mekanlar", places.lighthouse),
    ("zen_garden", "Zen Bahçesi", "Sakin Mekanlar", places.zen_garden),
    ("lake_cabin", "Göl Evi", "Sakin Mekanlar", places.lake_cabin),
    ("window_sill", "Pencere Önü", "Sakin Mekanlar", places.window_sill),
    ("hot_air_balloons", "Balonlar", "Sakin Mekanlar", places.hot_air_balloons),
    ("owl", "Baykuş", "Hayvanlar", animals.owl),
    ("cat", "Kedi", "Hayvanlar", animals.cat),
    ("butterfly", "Kelebek", "Hayvanlar", animals.butterfly),
    ("koi_pond", "Koi Havuzu", "Hayvanlar", animals.koi_pond),
    ("sea_turtle", "Deniz Kaplumbağası", "Hayvanlar", animals.sea_turtle),
    ("peacock", "Tavus Kuşu", "Hayvanlar", animals.peacock),
    ("lotus", "Nilüfer", "Çiçekler & Bitkiler", plants.lotus),
    ("sunflower", "Ayçiçeği", "Çiçekler & Bitkiler", plants.sunflower),
    ("zen_leaf", "Desenli Yaprak", "Çiçekler & Bitkiler", plants.zen_leaf),
    ("tree_of_life", "Hayat Ağacı", "Çiçekler & Bitkiler", plants.tree_of_life),
    ("mandala_1", "Toprak Mandala", "Mandalalar", patterns.mandala_1),
    ("mandala_2", "Gece Mandala", "Mandalalar", patterns.mandala_2),
    ("mandala_3", "Gün Mandala", "Mandalalar", patterns.mandala_3),
    ("mandala_4", "Deniz Mandala", "Mandalalar", patterns.mandala_4),
    ("nested_stars", "İç İçe Yıldızlar", "Desenler", patterns.nested_stars),
    ("tangle_tiles", "Desen Karoları", "Desenler", patterns.tangle_tiles),
    ("flowing_waves", "Akış", "Desenler", patterns.flowing_waves),
]

BUILTIN_PICTURES: list[PictureSpec] = [PictureSpec(i, t, c, _scene(fn)) for i, t, c, fn in _BUILTIN]
BUILTIN_BY_ID = {s.id: s for s in BUILTIN_PICTURES}


# ---------------------------------------------------------------- generated pictures

_GENERATORS: dict[str, Callable[[int], Canvas]] = {
    "mandala": patterns.generate_mandala,
    "pattern": patterns.generate_pattern,
}


def generated_spec(kind: str, seed: int, number: int) -> PictureSpec:
    category = next(c for c, (k, _) in GENERATED.items() if k == kind)
    title = f"{GENERATED[category][1]} #{number}"
    gen = _GENERATORS[kind]
    return PictureSpec(f"gen:{kind}:{seed}", title, category, lambda: gen(seed).build(min_area=200))


def load_generated(path: Path) -> list[PictureSpec]:
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    specs = []
    for item in items if isinstance(items, list) else []:
        try:
            specs.append(generated_spec(str(item["kind"]), int(item["seed"]), int(item["number"])))
        except (KeyError, TypeError, ValueError, StopIteration):
            continue
    return specs


def add_generated(path: Path, kind: str, seed: int) -> PictureSpec:
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            items = []
    except (OSError, ValueError):
        items = []
    number = 1 + sum(1 for it in items if isinstance(it, dict) and it.get("kind") == kind)
    items.append({"kind": kind, "seed": seed, "number": number})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items), encoding="utf-8")
    return generated_spec(kind, seed, number)


def resolve_spec(spec_id: str) -> PictureSpec:
    """Rebuild a spec from its id (built-in or generated); used by worker processes."""
    if spec_id in BUILTIN_BY_ID:
        return BUILTIN_BY_ID[spec_id]
    if spec_id.startswith("gen:"):
        _, kind, seed = spec_id.split(":")
        return generated_spec(kind, int(seed), 0)
    raise KeyError(spec_id)


def daily_spec(specs: list[PictureSpec], day: dt.date | None = None) -> PictureSpec:
    """The same built-in picture for everyone on a given day."""
    pool = [s for s in specs if s.id in BUILTIN_BY_ID] or specs
    day = day or dt.date.today()
    return pool[(day.toordinal() * 7919) % len(pool)]


# ---------------------------------------------------------------- user photos


def image_to_index_map(img: Image.Image, colors: int = 12, max_side: int = 800, smooth: int = 5) -> tuple[np.ndarray, list[RGB]]:
    """Reduce an arbitrary image to a small palette and smooth out noise."""
    img = img.convert("RGB")
    scale = max_side / max(img.size)
    if scale < 1:
        img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)
    img = img.filter(ImageFilter.MedianFilter(smooth))
    quant = img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    quant = quant.filter(ImageFilter.ModeFilter(smooth))
    index_map = np.array(quant, dtype=np.int32)
    raw = quant.getpalette() or []
    count = int(index_map.max()) + 1
    palette: list[RGB] = [(raw[3 * i], raw[3 * i + 1], raw[3 * i + 2]) for i in range(count)]
    return index_map, palette


def _mix(rgb: RGB, target: int, amount: float) -> str:
    r, g, b = (round(c + (target - c) * amount) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def photo_canvas(img: Image.Image, colors: int = 6, max_side: int = 1400, seed: int = 0) -> Canvas:
    """Turn a photo into zentangle line art: big color areas filled with tangle patterns.

    Every photo color gets a light and a dark variant so the patterns keep the photo's look.
    """
    index_map, base = image_to_index_map(img, colors, max_side, smooth=9)
    h, w = index_map.shape
    palette = []
    for rgb in base:
        palette += [_mix(rgb, 255, 0.0), _mix(rgb, 255, 0.45), _mix(rgb, 0, 0.3)]
    cv = Canvas(w, h, palette, seed=seed, scale=1)
    u = max(w, h) / 1000.0
    makers: list[Callable[[float, float], object]] = [
        lambda cx, cy: stripes(16 * u, 45),
        lambda cx, cy: scales(22 * u),
        lambda cx, cy: hexes(20 * u),
        lambda cx, cy: curls(60 * u, 10 * u),
        lambda cx, cy: waves(18 * u, 6 * u, 70 * u, 30),
        lambda cx, cy: dots(34 * u, 12 * u),
        lambda cx, cy: voronoi(36 * u, seed=seed),
        lambda cx, cy: cross(rings(cx, cy, 18 * u), rays(cx, cy, 10)),
        lambda cx, cy: diamonds(30 * u),
        lambda cx, cy: bricks(46 * u, 22 * u),
    ]
    for k in range(len(base)):
        cv.fill(index_map == k, solid(), [3 * k])
    big = 0.004 * w * h
    count = 0
    for k in range(len(base)):
        lab, n = ndimage.label(index_map == k)
        if n == 0:
            continue
        areas = np.bincount(lab.ravel())[1:]
        for comp in np.nonzero(areas >= big)[0] + 1:
            mask = lab == comp
            cx, cy = float(cv.xx[mask].mean()), float(cv.yy[mask].mean())
            pattern = makers[count % len(makers)](cx, cy)
            cv.fill(mask, pattern, [3 * k, 3 * k + 1, 3 * k + 2], "random")  # type: ignore[arg-type]
            count += 1
    return cv


def load_image_puzzle(path: Path, colors: int = 6) -> Puzzle:
    with Image.open(path) as img:
        cv = photo_canvas(img, colors)
    u = max(cv.w, cv.h) / 1000.0
    return cv.build(min_area=120 * u * u, line_width=3, organic=False)


def user_pictures(folder: Path) -> list[PictureSpec]:
    if not folder.is_dir():
        return []
    specs = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() in IMAGE_EXTENSIONS:
            version = f"z{int(path.stat().st_mtime)}"
            specs.append(PictureSpec(f"user:{path.name}", path.stem, USER_CATEGORY, lambda p=path: load_image_puzzle(p), version))
    return specs


# ---------------------------------------------------------------- cache


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.@-]", "_", text)


def cache_path(spec: PictureSpec, cache_dir: Path, kind: str = "npz") -> Path:
    return cache_dir / f"{safe_name(spec.id)}-{spec.version}.{kind}"


def shrink(image: np.ndarray, size: int = THUMB_SIZE) -> np.ndarray:
    img = Image.fromarray(image)
    img.thumbnail((size, size), Image.LANCZOS)
    return np.asarray(img).copy()


def make_preview(puzzle: Puzzle) -> Preview:
    return Preview(puzzle.region_count, shrink(render(puzzle, puzzle.new_painted())))


def _read_pickle(path: Path, kind: type) -> object | None:
    if not path.is_file():
        return None
    try:
        with path.open("rb") as fh:
            obj = pickle.load(fh)
        return obj if isinstance(obj, kind) else None
    except (OSError, pickle.UnpicklingError, EOFError, AttributeError, ValueError):
        return None


def _write_pickle(path: Path, obj: object) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("wb") as fh:
            pickle.dump(obj, fh, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(path)
    except OSError:
        pass


def cached_preview(spec: PictureSpec, cache_dir: Path) -> Preview | None:
    return _read_pickle(cache_path(spec, cache_dir, "preview"), Preview)  # type: ignore[return-value]


def prepare(spec: PictureSpec, cache_dir: Path) -> Preview:
    """Make sure the picture and its preview are cached; returns the preview."""
    preview = cached_preview(spec, cache_dir)
    if preview is None:
        preview = make_preview(load_puzzle(spec, cache_dir))
        _write_pickle(cache_path(spec, cache_dir, "preview"), preview)
    return preview


def prepare_by_id(spec_id: str, cache_dir: str) -> Preview:
    """Process-pool entry point (specs hold lambdas, so they travel by id)."""
    return prepare(resolve_spec(spec_id), Path(cache_dir))


def load_puzzle(spec: PictureSpec, cache_dir: Path | None) -> Puzzle:
    """Build a picture, reusing a cached copy from cache_dir when present."""
    path = cache_path(spec, cache_dir) if cache_dir else None
    if path and path.is_file():
        try:
            return load_puzzle_file(path)
        except (OSError, ValueError, KeyError, EOFError):
            pass
    puzzle = spec.build()
    if path:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.stem + ".tmp.npz")
            save_puzzle(tmp, puzzle)
            tmp.replace(path)
        except OSError:
            pass
    return puzzle
