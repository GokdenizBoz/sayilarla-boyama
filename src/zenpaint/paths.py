"""Where the game reads and writes files, both from source and as a packaged app."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))

if FROZEN:
    # PyInstaller: read-only files live next to the exe (or in _MEIPASS),
    # anything we write goes to the user's local app data.
    BUNDLE = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    DATA = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "SayilarlaBoyama"
    USER_PICTURES = Path.home() / "Documents" / "Sayılarla Boyama" / "Resimlerim"
else:
    BUNDLE = Path(__file__).resolve().parents[2]
    DATA = BUNDLE
    USER_PICTURES = BUNDLE / "pictures"

SAVES = DATA / "saves"
CACHE = DATA / "cache"
BUNDLED_CACHE = BUNDLE / "cache"
ASSETS = BUNDLE / "assets"


def seed_cache() -> int:
    """Copy pictures that ship with the app into the writable cache (first start)."""
    if not FROZEN or not BUNDLED_CACHE.is_dir() or BUNDLED_CACHE.resolve() == CACHE.resolve():
        return 0
    CACHE.mkdir(parents=True, exist_ok=True)
    copied = 0
    for src in BUNDLED_CACHE.iterdir():
        dst = CACHE / src.name
        if src.is_file() and not dst.exists():
            shutil.copy2(src, dst)
            copied += 1
    return copied


def export_folder() -> Path:
    pictures = Path.home() / "Pictures"
    return (pictures if pictures.is_dir() else DATA / "exports") / "Sayılarla Boyama"
