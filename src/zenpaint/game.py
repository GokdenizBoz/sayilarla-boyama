"""Application shell: window, background picture preparation, progress and scenes."""

from __future__ import annotations

import os
import random
import threading
import time
from concurrent.futures import Future, ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Protocol

import numpy as np
import pygame

from . import __version__, paths
from .audio import SR, Audio
from .pictures import (
    BUILTIN_PICTURES,
    CATEGORIES,
    GENERATED,
    PictureSpec,
    Preview,
    add_generated,
    cached_preview,
    load_generated,
    load_puzzle,
    make_preview,
    prepare,
    prepare_by_id,
    safe_name,
    user_pictures,
)
from .progress import load_progress, save_progress
from .puzzle import Puzzle
from .settings import Settings
from .ui import BG, MUTED, Fonts, SettingsPanel, to_surface

SAVE_FILE = paths.SAVES / "progress.json"
SETTINGS_FILE = paths.SAVES / "settings.json"
GENERATED_FILE = paths.SAVES / "generated.json"
THUMB_DIR = paths.SAVES / "thumbs"
CACHE_DIR = paths.CACHE
USER_PICTURES = paths.USER_PICTURES
WINDOW_SIZE = (1280, 820)


class Scene(Protocol):
    def handle(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, screen: pygame.Surface) -> None: ...
    def on_display_change(self) -> None: ...
    def on_settings_change(self) -> None: ...


def export_folder() -> Path:
    return paths.export_folder()


def open_folder(folder: Path) -> None:
    """Show a folder in the file explorer (creating it if needed)."""
    folder.mkdir(parents=True, exist_ok=True)
    if hasattr(os, "startfile"):
        os.startfile(folder)  # noqa: S606 - local folder chosen by the game itself


class Game:
    def __init__(self) -> None:
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        pygame.mixer.pre_init(SR, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption(f"Sayılarla Boyama {__version__}")
        icon = paths.ASSETS / "icon.png"
        if icon.is_file():
            pygame.display.set_icon(pygame.image.load(str(icon)))
        self.settings_file = SETTINGS_FILE
        self.settings = Settings.load(SETTINGS_FILE)
        self.screen = self._open_window()
        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.audio = Audio(CACHE_DIR, self.settings, SETTINGS_FILE)
        self.progress = load_progress(SAVE_FILE)
        self.progress_dirty = False
        self.last_save = 0.0
        self.specs: list[PictureSpec] = BUILTIN_PICTURES + load_generated(GENERATED_FILE) + user_pictures(USER_PICTURES)
        self.previews: dict[str, Preview] = {}
        self.pending: set[str] = set()
        self.failed: set[str] = set()
        self.thumbs: dict[str, pygame.Surface] = {}
        self.category = "Bugün"
        self.build_lock = threading.Lock()
        self._loaded: tuple[str, Puzzle] | None = None
        self.pool: ProcessPoolExecutor | None = None
        self.threads = ThreadPoolExecutor(max_workers=1)
        self.settings_panel: SettingsPanel | None = None
        self.running = True
        from .menu import MenuScene

        self.scene: Scene = MenuScene(self)
        threading.Thread(target=self._prepare_all, daemon=True).start()

    # ----- window
    def _open_window(self) -> pygame.Surface:
        if self.settings.fullscreen:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        return pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)

    def toggle_fullscreen(self) -> None:
        self.settings.fullscreen = not self.settings.fullscreen
        self.settings.save(SETTINGS_FILE)
        self.screen = self._open_window()
        self.thumbs.clear()  # converted surfaces belong to the old display
        self.scene.on_display_change()

    def open_settings(self) -> None:
        self.settings_panel = SettingsPanel(self, lambda: self.scene.on_settings_change())

    # ----- pictures
    def specs_in(self, category: str) -> list[PictureSpec]:
        return [s for s in self.specs if s.category == category]

    def _prepare_all(self) -> None:
        """Load cached previews, then queue the missing pictures (visible tab first)."""
        try:
            paths.seed_cache()
        except OSError:
            pass
        for spec in self.specs:
            preview = cached_preview(spec, CACHE_DIR)
            if preview is not None:
                self.previews[spec.id] = preview
        for spec in self.specs_in(self.category) + self.specs:
            self.request(spec)

    def _process_pool(self) -> ProcessPoolExecutor | None:
        if self.pool is None:
            try:
                self.pool = ProcessPoolExecutor(max_workers=max(1, min(4, (os.cpu_count() or 2) - 1)))
            except Exception:
                return None
        return self.pool

    def request(self, spec: PictureSpec) -> None:
        """Build a picture and its preview in the background if not done yet."""
        if not self.running or spec.id in self.previews or spec.id in self.pending or spec.id in self.failed:
            return
        self.pending.add(spec.id)
        future: Future | None = None
        if not spec.id.startswith("user:"):
            pool = self._process_pool()
            if pool is not None:
                try:
                    future = pool.submit(prepare_by_id, spec.id, str(CACHE_DIR))
                except Exception:
                    future = None
        if future is None:
            future = self.threads.submit(prepare, spec, CACHE_DIR)
        future.add_done_callback(lambda f, s=spec: self._prepared(s, f))

    def _prepared(self, spec: PictureSpec, future: Future) -> None:
        self.pending.discard(spec.id)
        try:
            self.previews[spec.id] = future.result()
        except Exception:
            self.failed.add(spec.id)

    def rescan_user_pictures(self) -> None:
        """Pick up photos added to the pictures folder while the game is running."""
        known = {s.save_key for s in self.specs}
        for spec in user_pictures(USER_PICTURES):
            if spec.save_key not in known:
                self.specs.append(spec)
                self.request(spec)

    def generate_new(self, category: str) -> PictureSpec:
        kind = GENERATED[category][0]
        spec = add_generated(GENERATED_FILE, kind, random.randrange(1, 2**31))
        self.specs.append(spec)
        self.request(spec)
        return spec

    def is_ready(self, spec: PictureSpec) -> bool:
        return spec.id in self.previews

    def puzzle_for(self, spec: PictureSpec) -> Puzzle:
        with self.build_lock:
            if self._loaded is None or self._loaded[0] != spec.id:
                self._loaded = None  # free the previous picture first
                puzzle = load_puzzle(spec, CACHE_DIR)
                self.previews.setdefault(spec.id, make_preview(puzzle))
                self._loaded = (spec.id, puzzle)
            return self._loaded[1]

    # ----- progress
    def order_for(self, spec: PictureSpec) -> list[int]:
        return list(self.progress.get(spec.save_key, []))

    def progress_ratio(self, spec: PictureSpec) -> float:
        preview = self.previews.get(spec.id)
        if preview is None or preview.region_count == 0:
            return 0.0
        return min(1.0, len(self.progress.get(spec.save_key, [])) / preview.region_count)

    def store(self, spec: PictureSpec, order: list[int]) -> None:
        self.progress[spec.save_key] = list(order)
        self.progress_dirty = True

    def flush(self, force: bool = False) -> None:
        if self.progress_dirty and (force or time.time() - self.last_save > 1.0):
            save_progress(SAVE_FILE, self.progress)
            self.progress_dirty = False
            self.last_save = time.time()

    # ----- thumbnails
    def _thumb_file(self, spec: PictureSpec) -> Path:
        return THUMB_DIR / f"{safe_name(spec.save_key)}.png"

    def thumb_for(self, spec: PictureSpec) -> pygame.Surface | None:
        key = spec.save_key
        if key in self.thumbs:
            return self.thumbs[key]
        path = self._thumb_file(spec)
        if self.progress.get(key) and path.is_file():
            try:
                self.thumbs[key] = pygame.image.load(str(path)).convert()
                return self.thumbs[key]
            except pygame.error:
                pass
        preview = self.previews.get(spec.id)
        if preview is None:
            return None
        self.thumbs[key] = to_surface(preview.thumb)
        return self.thumbs[key]

    def set_thumb(self, spec: PictureSpec, image: np.ndarray | None) -> None:
        key = spec.save_key
        self.thumbs.pop(key, None)
        path = self._thumb_file(spec)
        if image is None:
            path.unlink(missing_ok=True)
            return
        surf = to_surface(image)
        self.thumbs[key] = surf
        try:
            THUMB_DIR.mkdir(parents=True, exist_ok=True)
            pygame.image.save(surf, str(path))
        except (pygame.error, OSError):
            pass

    # ----- loop
    def draw_loading(self, text: str) -> None:
        self.screen.fill(BG)
        surf = self.fonts.get(26).render(text, True, MUTED)
        self.screen.blit(surf, surf.get_rect(center=self.screen.get_rect().center))
        pygame.display.flip()

    def quit(self) -> None:
        save = getattr(self.scene, "save_state", None)
        if save is not None:
            save()
        self.running = False

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(60) / 1000.0, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif self.settings_panel is not None:
                    if not self.settings_panel.handle(event):
                        self.settings_panel = None
                else:
                    self.scene.handle(event)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            if self.settings_panel is not None:
                self.settings_panel.draw(self.screen)
            pygame.display.flip()
            self.flush()
        self.flush(force=True)
        if self.pool is not None:
            self.pool.shutdown(wait=False, cancel_futures=True)
        self.threads.shutdown(wait=False, cancel_futures=True)
        pygame.quit()


def main() -> None:
    Game().run()
