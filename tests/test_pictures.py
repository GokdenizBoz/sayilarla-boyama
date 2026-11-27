import datetime as dt
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from zenpaint.pictures import (
    BUILTIN_PICTURES,
    CATEGORIES,
    THUMB_SIZE,
    add_generated,
    cache_path,
    cached_preview,
    daily_spec,
    image_to_index_map,
    load_generated,
    load_image_puzzle,
    load_puzzle,
    prepare,
    resolve_spec,
    user_pictures,
)


def test_catalog_is_categorized() -> None:
    ids = [s.id for s in BUILTIN_PICTURES]
    assert len(ids) == len(set(ids)) >= 25
    for spec in BUILTIN_PICTURES:
        assert spec.category in CATEGORIES
    for category in CATEGORIES[:-1]:
        assert sum(s.category == category for s in BUILTIN_PICTURES) >= 3


@pytest.mark.parametrize("spec", BUILTIN_PICTURES, ids=lambda s: s.id)
def test_builtin_pictures_are_detailed(spec) -> None:
    p = spec.build()
    assert p.region_count >= 250, "pictures should take a while to color"
    assert 8 <= len(p.palette) <= 16
    assert all(p.total(ci) > 0 for ci in range(len(p.palette)))
    assert min(r.label_radius for r in p.regions) >= 3, "no unclickable slivers"


def test_generated_pictures_persist_and_resolve(tmp_path: Path) -> None:
    store = tmp_path / "generated.json"
    first = add_generated(store, "mandala", 12345)
    second = add_generated(store, "pattern", 777)
    third = add_generated(store, "mandala", 99)
    assert [s.title for s in load_generated(store)] == [first.title, second.title, third.title]
    assert first.title == "Mandala #1" and third.title == "Mandala #2"
    assert first.category == "Mandalalar" and second.category == "Desenler"
    assert resolve_spec(first.id).id == first.id
    assert resolve_spec("owl").title == "Baykuş"
    with pytest.raises(KeyError):
        resolve_spec("nope")


def test_generated_picture_builds() -> None:
    p = resolve_spec("gen:pattern:9").build()
    assert p.region_count >= 250


def test_daily_spec_is_stable_and_builtin() -> None:
    day = dt.date(2026, 11, 27)
    a = daily_spec(BUILTIN_PICTURES, day)
    assert a == daily_spec(BUILTIN_PICTURES, day)
    picks = {daily_spec(BUILTIN_PICTURES, day + dt.timedelta(days=k)).id for k in range(10)}
    assert len(picks) > 5


def test_image_to_index_map_limits_colors() -> None:
    rng = np.random.default_rng(0)
    arr = rng.integers(0, 255, (100, 120, 3), dtype=np.uint8)
    index_map, palette = image_to_index_map(Image.fromarray(arr), colors=6, max_side=60)
    assert max(index_map.shape) == 60
    assert len(palette) <= 6
    assert index_map.max() < len(palette)


def test_photo_becomes_zentangle(tmp_path: Path) -> None:
    img = np.zeros((300, 400, 3), dtype=np.uint8)
    img[:, :] = (70, 130, 220)
    img[150:] = (60, 160, 70)
    Image.fromarray(img).save(tmp_path / "field.png")
    (tmp_path / "notes.txt").write_text("x")
    specs = user_pictures(tmp_path)
    assert [s.title for s in specs] == ["field"]
    assert specs[0].category == CATEGORIES[-1]
    p = load_image_puzzle(tmp_path / "field.png")
    assert p.region_count > 30, "big color areas are filled with tangle patterns"
    assert 2 < len(p.palette) <= 6, "light/dark variants of the photo colors"
    assert user_pictures(tmp_path / "missing") == []


def test_prepare_caches_preview(tmp_path: Path) -> None:
    img = np.zeros((300, 200, 3), dtype=np.uint8)
    img[150:] = (0, 200, 0)
    Image.fromarray(img).save(tmp_path / "tall.png")
    spec = user_pictures(tmp_path)[0]
    cache = tmp_path / "cache"
    assert cached_preview(spec, cache) is None
    preview = prepare(spec, cache)
    assert max(preview.thumb.shape[:2]) <= THUMB_SIZE and preview.thumb.shape[2] == 3
    again = cached_preview(spec, cache)
    assert again is not None and again.region_count == preview.region_count


def test_load_puzzle_uses_compact_cache(tmp_path: Path) -> None:
    img = np.zeros((120, 120, 3), dtype=np.uint8)
    img[60:] = (0, 0, 255)
    Image.fromarray(img).save(tmp_path / "two.png")
    spec = user_pictures(tmp_path)[0]
    first = load_puzzle(spec, tmp_path / "cache")
    path = cache_path(spec, tmp_path / "cache")
    assert path.suffix == ".npz" and path.is_file()
    second = load_puzzle(spec, tmp_path / "cache")
    assert np.array_equal(first.labels, second.labels)
    assert np.array_equal(first.outline, second.outline)
    assert np.array_equal(first.edge_dist, second.edge_dist)
    assert [r.label_pos for r in first.regions] == [r.label_pos for r in second.regions]
    path.write_bytes(b"garbage")
    assert load_puzzle(spec, tmp_path / "cache").region_count == first.region_count
