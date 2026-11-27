from pathlib import Path
import wave

import numpy as np

from zenpaint import audio
from zenpaint.settings import Settings


def test_effects_are_short_stereo_int16() -> None:
    fx = audio.make_effects()
    assert {"paint0", "paint6", "color_done", "picture_done", "wrong", "undo"} <= set(fx)
    for name, data in fx.items():
        assert data.dtype == np.int16 and data.ndim == 2 and data.shape[1] == 2, name
        assert 0 < data.shape[0] <= audio.SR * 4, name
        assert np.abs(data).max() > 1000, name


def test_ambient_loops_without_a_click() -> None:
    data = audio.make_ambient(seconds=24.0)
    assert data.shape == (audio.SR * 24, 2)
    jump = np.abs(data[-1].astype(int) - data[0].astype(int)).max()
    typical = np.abs(np.diff(data.astype(int), axis=0)).max()
    assert jump <= typical


def test_write_wav(tmp_path: Path) -> None:
    data = audio.make_effects()["paint0"]
    path = tmp_path / "x.wav"
    audio.write_wav(path, data)
    with wave.open(str(path)) as wav:
        assert wav.getnchannels() == 2
        assert wav.getframerate() == audio.SR
        assert wav.getnframes() == data.shape[0]


def test_audio_toggles_are_saved(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    a = audio.Audio(tmp_path, Settings(), path)
    a.toggle_music()
    a.toggle_sfx()
    a.apply_volumes()
    loaded = Settings.load(path)
    assert loaded.music is False and loaded.sfx is False
