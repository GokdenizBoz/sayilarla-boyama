"""Synthesized sound effects and a calm ambient music loop (no audio files needed)."""

from __future__ import annotations

import threading
import wave
from pathlib import Path

import numpy as np

from .settings import Settings

SR = 44100
MUSIC_VERSION = 1

# C major pentatonic, MIDI note numbers
PENTA = [60, 62, 64, 67, 69]


def midi_hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def _t(seconds: float) -> np.ndarray:
    return np.arange(int(SR * seconds), dtype=np.float32) / SR


def bell(freq: float, seconds: float, decay: float, bright: float = 0.25) -> np.ndarray:
    """Soft mallet/bell tone: sine with a few inharmonic partials and smooth attack."""
    t = _t(seconds)
    env = np.exp(-t / decay) * np.minimum(1.0, t / 0.006)
    tone = np.sin(2 * np.pi * freq * t)
    tone += bright * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / (decay * 0.4))
    tone += bright * 0.4 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-t / (decay * 0.25))
    return (tone * env).astype(np.float32)


def pad(freq: float, seconds: float, attack: float, release: float) -> np.ndarray:
    """Warm slow pad: detuned sines with gentle tremolo."""
    t = _t(seconds)
    tone = np.zeros_like(t)
    for detune, amp in ((1.0, 1.0), (1.004, 0.6), (0.996, 0.6), (2.0, 0.18), (0.5, 0.25)):
        tone += amp * np.sin(2 * np.pi * freq * detune * t + detune * 3.1)
    tone *= 1 + 0.08 * np.sin(2 * np.pi * 0.21 * t)
    env = np.minimum(1.0, t / attack) * np.minimum(1.0, np.maximum(0.0, (seconds - t) / release))
    env = env * env * (3 - 2 * env)  # smoothstep
    return (tone * env / 3.0).astype(np.float32)


def echo_reverb(x: np.ndarray, delay: float, feedback: float, taps: int = 6) -> np.ndarray:
    out = x.copy()
    d = int(SR * delay)
    for k in range(1, taps + 1):
        if k * d >= x.size:
            break
        out[k * d:] += x[: x.size - k * d] * feedback**k
    return out


def to_int16_stereo(left: np.ndarray, right: np.ndarray, peak: float = 0.6) -> np.ndarray:
    stereo = np.stack([left, right], axis=1)
    m = float(np.abs(stereo).max()) or 1.0
    return (stereo / m * peak * 32767).astype(np.int16)


def make_effects() -> dict[str, np.ndarray]:
    """Short effects as int16 stereo arrays."""
    fx: dict[str, np.ndarray] = {}
    for i, note in enumerate(PENTA + [72, 74]):
        tone = bell(midi_hz(note + 12), 0.6, 0.16)
        fx[f"paint{i}"] = to_int16_stereo(tone, tone, 0.35)
    arp = np.zeros(int(SR * 1.4), dtype=np.float32)
    for k, note in enumerate((72, 76, 79, 84)):
        start = int(SR * 0.09 * k)
        tone = bell(midi_hz(note), 1.4 - 0.09 * k, 0.35)
        arp[start:start + tone.size] += tone[: arp.size - start]
    arp = echo_reverb(arp, 0.11, 0.3)
    fx["color_done"] = to_int16_stereo(arp, np.roll(arp, 600), 0.45)
    chord = np.zeros(int(SR * 3.5), dtype=np.float32)
    for k, note in enumerate((60, 64, 67, 71, 74, 79)):
        start = int(SR * 0.07 * k)
        tone = bell(midi_hz(note), 3.5 - 0.07 * k, 1.1, bright=0.15)
        chord[start:start + tone.size] += tone[: chord.size - start]
    chord = echo_reverb(chord, 0.19, 0.35)
    fx["picture_done"] = to_int16_stereo(chord, np.roll(chord, 900), 0.5)
    t = _t(0.18)
    thud = np.sin(2 * np.pi * 180 * t * (1 - t)) * np.exp(-t / 0.04)
    fx["wrong"] = to_int16_stereo(thud, thud, 0.25)
    t = _t(0.25)
    sweep = np.sin(2 * np.pi * (700 - 900 * t) * t) * np.exp(-t / 0.07)
    fx["undo"] = to_int16_stereo(sweep, sweep, 0.2)
    return fx


def make_ambient(seconds: float = 96.0, seed: int = 3) -> np.ndarray:
    """Seamless calm loop: slow pad chords plus sparse bell notes, int16 stereo."""
    rng = np.random.default_rng(seed)
    tail = 10.0
    n = int(SR * (seconds + tail))
    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)
    chords = [[48, 55, 64, 71], [45, 52, 60, 67], [41, 48, 57, 64], [43, 50, 59, 62]]
    chord_len = seconds / 8
    for i in range(8):
        start = int(SR * i * chord_len)
        for k, note in enumerate(chords[i % 4]):
            tone = pad(midi_hz(note), chord_len + 5.0, 3.5, 5.0) * (0.9 if k else 1.1)
            pan = 0.35 + 0.3 * (k % 2)
            left[start:start + tone.size] += tone * (1 - pan)
            right[start:start + tone.size] += tone * pan
    t = 1.0
    while t < seconds:
        note = int(rng.choice(PENTA)) + int(rng.choice([12, 12, 24]))
        tone = bell(midi_hz(note), 4.0, 1.2, bright=0.12) * float(rng.uniform(0.18, 0.32))
        start = int(SR * t)
        pan = float(rng.uniform(0.2, 0.8))
        end = min(n, start + tone.size)
        left[start:end] += tone[: end - start] * (1 - pan)
        right[start:end] += tone[: end - start] * pan
        t += float(rng.choice([1.5, 2.25, 3.0, 4.5]))
    left = echo_reverb(left, 0.43, 0.35)
    right = echo_reverb(right, 0.37, 0.35)
    loop = int(SR * seconds)
    left[: n - loop] += left[loop:]
    right[: n - loop] += right[loop:]
    return to_int16_stereo(left[:loop], right[:loop], 0.55)


def write_wav(path: Path, data: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with wave.open(str(tmp), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(np.ascontiguousarray(data).tobytes())
    tmp.replace(path)


class Audio:
    """Plays effects and music through pygame.mixer; silently disabled if unavailable."""

    def __init__(self, cache_dir: Path, settings: Settings, settings_file: Path) -> None:
        self.settings = settings
        self.settings_file = settings_file
        self.enabled = False
        self.sounds: dict = {}
        self._paint_step = 0
        self._music_path = cache_dir / f"ambient-v{MUSIC_VERSION}.wav"
        self._music_started = False
        try:
            import pygame

            self._pg = pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(SR, -16, 2, 512)
            self.sounds = {name: pygame.sndarray.make_sound(arr) for name, arr in make_effects().items()}
            self.enabled = True
            self.apply_volumes()
        except Exception:  # no audio device: play silently
            return
        threading.Thread(target=self._prepare_music, daemon=True).start()

    @property
    def music_on(self) -> bool:
        return self.settings.music

    @property
    def sfx_on(self) -> bool:
        return self.settings.sfx

    def _save_settings(self) -> None:
        self.settings.save(self.settings_file)

    def _prepare_music(self) -> None:
        try:
            if not self._music_path.is_file():
                write_wav(self._music_path, make_ambient())
            self._pg.mixer.music.load(str(self._music_path))
            self._pg.mixer.music.set_volume(self.settings.music_volume)
            self._music_started = True
            if self.music_on:
                self._pg.mixer.music.play(-1, fade_ms=3000)
        except Exception:
            self._music_started = False

    def toggle_music(self) -> None:
        self.settings.music = not self.settings.music
        self._save_settings()
        if not (self.enabled and self._music_started):
            return
        if self.music_on:
            self._pg.mixer.music.play(-1, fade_ms=1500)
        else:
            self._pg.mixer.music.fadeout(600)

    def toggle_sfx(self) -> None:
        self.settings.sfx = not self.settings.sfx
        self._save_settings()

    def apply_volumes(self) -> None:
        if not self.enabled:
            return
        if self._music_started:
            self._pg.mixer.music.set_volume(self.settings.music_volume)
        for sound in self.sounds.values():
            sound.set_volume(self.settings.sfx_volume)

    def play(self, name: str) -> None:
        if not (self.enabled and self.sfx_on):
            return
        if name == "paint":
            name = f"paint{self._paint_step % 7}"
            self._paint_step += 1
        sound = self.sounds.get(name)
        if sound is not None:
            sound.play()

    def reset_melody(self) -> None:
        self._paint_step = 0
