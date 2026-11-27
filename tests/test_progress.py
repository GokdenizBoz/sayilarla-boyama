from pathlib import Path

import numpy as np

from zenpaint.progress import ids_to_painted, load_progress, painted_to_ids, save_progress


def test_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "progress.json"
    save_progress(path, {"house": [1, 3]})
    assert load_progress(path) == {"house": [1, 3]}


def test_missing_or_corrupt_file(tmp_path: Path) -> None:
    assert load_progress(tmp_path / "none.json") == {}
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert load_progress(bad) == {}


def test_painted_conversion_ignores_bad_ids() -> None:
    painted = ids_to_painted([1, 3, 99, 0], region_count=4)
    assert painted.tolist() == [False, True, False, True, False]
    assert painted_to_ids(painted) == [1, 3]
    assert painted_to_ids(np.zeros(3, dtype=bool)) == []
