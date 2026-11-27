"""User settings stored in saves/settings.json."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

HIGHLIGHTS = {
    "Gri": (196, 196, 196),
    "Mavi": (190, 205, 240),
    "Sarı": (250, 232, 160),
}
NUMBER_SIZES = {"Küçük": 0.85, "Normal": 1.0, "Büyük": 1.25}


@dataclass
class Settings:
    music: bool = True
    sfx: bool = True
    music_volume: float = 0.45
    sfx_volume: float = 0.8
    highlight: str = "Gri"
    number_size: str = "Normal"
    symbols: bool = False  # color-blind helper shapes on the palette
    fullscreen: bool = False

    @property
    def highlight_rgb(self) -> tuple[int, int, int]:
        return HIGHLIGHTS.get(self.highlight, HIGHLIGHTS["Gri"])

    @property
    def number_scale(self) -> float:
        return NUMBER_SIZES.get(self.number_size, 1.0)

    @classmethod
    def load(cls, path: Path) -> "Settings":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        s = cls()
        if isinstance(data, dict):
            for f in fields(cls):
                if f.name in data and isinstance(data[f.name], type(getattr(s, f.name))):
                    setattr(s, f.name, data[f.name])
                elif f.name in data and isinstance(getattr(s, f.name), float) and isinstance(data[f.name], int):
                    setattr(s, f.name, float(data[f.name]))
        s.music_volume = min(1.0, max(0.0, s.music_volume))
        s.sfx_volume = min(1.0, max(0.0, s.sfx_volume))
        if s.highlight not in HIGHLIGHTS:
            s.highlight = "Gri"
        if s.number_size not in NUMBER_SIZES:
            s.number_size = "Normal"
        return s

    def save(self, path: Path) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(asdict(self)), encoding="utf-8")
        except OSError:
            pass
