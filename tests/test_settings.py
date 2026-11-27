import json
from pathlib import Path

from zenpaint.settings import HIGHLIGHTS, Settings


def test_defaults_when_missing(tmp_path: Path) -> None:
    s = Settings.load(tmp_path / "none.json")
    assert s.music and s.sfx and s.highlight == "Gri" and s.number_scale == 1.0


def test_roundtrip_and_validation(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    s = Settings(music=False, music_volume=0.2, highlight="Mavi", number_size="Büyük", symbols=True)
    s.save(path)
    loaded = Settings.load(path)
    assert loaded == s
    assert loaded.highlight_rgb == HIGHLIGHTS["Mavi"]
    assert loaded.number_scale > 1
    path.write_text(json.dumps({"music_volume": 7, "highlight": "Mor", "sfx": "yes", "fullscreen": True}))
    bad = Settings.load(path)
    assert bad.music_volume == 1.0 and bad.highlight == "Gri" and bad.sfx is True and bad.fullscreen is True
