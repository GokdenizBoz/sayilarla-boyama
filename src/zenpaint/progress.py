"""Saving and loading which regions the player has painted."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np


def load_progress(path: Path) -> dict[str, list[int]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): [int(i) for i in v] for k, v in data.items() if isinstance(v, list)}


def save_progress(path: Path, data: dict[str, list[int]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(path)


def painted_to_ids(painted: np.ndarray) -> list[int]:
    return [int(i) for i in np.nonzero(painted)[0]]


def ids_to_painted(ids: list[int], region_count: int) -> np.ndarray:
    painted = np.zeros(region_count + 1, dtype=bool)
    for i in ids:
        if 1 <= i <= region_count:
            painted[i] = True
    return painted
