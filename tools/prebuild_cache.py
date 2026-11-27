"""Build every built-in picture into a fresh cache folder that ships with the app."""

from __future__ import annotations

import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from zenpaint.pictures import BUILTIN_PICTURES, prepare_by_id  # noqa: E402


def main(target: Path) -> None:
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    start = time.time()
    with ProcessPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(prepare_by_id, spec.id, str(target)) for spec in BUILTIN_PICTURES]
        for spec, fut in zip(BUILTIN_PICTURES, futures):
            print(f"  {spec.id}: {fut.result().region_count} regions")
    files = list(target.iterdir())
    size = sum(f.stat().st_size for f in files) / 1e6
    print(f"{len(files)} cache files, {size:.1f} MB in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "cache")
