"""Shared UI pieces: colors, fonts, buttons, color-blind symbols and the settings panel."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Callable

import numpy as np
import pygame

from .settings import HIGHLIGHTS, NUMBER_SIZES

if TYPE_CHECKING:
    from .game import Game

BG = (244, 241, 236)
PANEL = (255, 255, 255)
TEXT = (50, 50, 50)
MUTED = (140, 140, 140)
ACCENT = (92, 107, 192)
SOFT = (242, 242, 246)
HOVER = (232, 232, 240)


class Fonts:
    def __init__(self) -> None:
        self._cache: dict[tuple[int, bool], pygame.font.Font] = {}

    def get(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (size, bold)
        if key not in self._cache:
            self._cache[key] = pygame.font.SysFont("segoeui,arial", size, bold=bold)
        return self._cache[key]


def text_color_for(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    return (30, 30, 30) if lum > 150 else (255, 255, 255)


def to_surface(image: np.ndarray) -> pygame.Surface:
    return pygame.surfarray.make_surface(np.ascontiguousarray(image.swapaxes(0, 1)))


class Button:
    def __init__(self, label: str, width: int, height: int = 36) -> None:
        self.label = label
        self.rect = pygame.Rect(0, 0, width, height)

    def draw(self, screen: pygame.Surface, fonts: Fonts, primary: bool = False, off: bool = False, active: bool = False) -> None:
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        if primary or active:
            color = ACCENT
        else:
            color = HOVER if hover else SOFT
        pygame.draw.rect(screen, color, self.rect, border_radius=10)
        fg = (255, 255, 255) if (primary or active) else (MUTED if off else TEXT)
        surf = fonts.get(17, True).render(self.label, True, fg)
        r = surf.get_rect(center=self.rect.center)
        screen.blit(surf, r)
        if off:
            pygame.draw.line(screen, MUTED, (r.left - 2, r.centery + 1), (r.right + 2, r.centery + 1), 2)

    def hit(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)


def draw_symbol(screen: pygame.Surface, index: int, center: tuple[int, int], size: int, color: tuple[int, int, int]) -> None:
    """A distinct little shape per color number, for players who confuse colors."""
    x, y = center
    s = size
    kind = index % 12
    w = max(2, s // 4)
    if kind == 0:
        pygame.draw.circle(screen, color, center, s // 2)
    elif kind == 1:
        pygame.draw.rect(screen, color, (x - s // 2, y - s // 2, s, s))
    elif kind == 2:
        pygame.draw.polygon(screen, color, [(x, y - s // 2), (x + s // 2, y + s // 2), (x - s // 2, y + s // 2)])
    elif kind == 3:
        pygame.draw.polygon(screen, color, [(x, y - s // 2), (x + s // 2, y), (x, y + s // 2), (x - s // 2, y)])
    elif kind == 4:
        pygame.draw.circle(screen, color, center, s // 2, w)
    elif kind == 5:
        pygame.draw.polygon(screen, color, [(x, y + s // 2), (x + s // 2, y - s // 2), (x - s // 2, y - s // 2)])
    elif kind == 6:
        pygame.draw.line(screen, color, (x - s // 2, y), (x + s // 2, y), w)
        pygame.draw.line(screen, color, (x, y - s // 2), (x, y + s // 2), w)
    elif kind == 7:
        pygame.draw.line(screen, color, (x - s // 2, y - s // 2), (x + s // 2, y + s // 2), w)
        pygame.draw.line(screen, color, (x - s // 2, y + s // 2), (x + s // 2, y - s // 2), w)
    elif kind == 8:
        pygame.draw.rect(screen, color, (x - s // 2, y - s // 2, s, s), w)
    elif kind == 9:
        pts = []
        for i in range(10):
            r = s / 2 if i % 2 == 0 else s / 4.5
            a = math.pi * i / 5 - math.pi / 2
            pts.append((x + r * math.cos(a), y + r * math.sin(a)))
        pygame.draw.polygon(screen, color, pts)
    elif kind == 10:
        pygame.draw.circle(screen, color, (x - s // 4, y), s // 5)
        pygame.draw.circle(screen, color, (x + s // 4, y), s // 5)
    else:
        pygame.draw.polygon(screen, color, [(x, y - s // 2), (x + s // 2, y), (x, y + s // 2), (x - s // 2, y)], w)
    if index >= 12:  # second round of shapes gets a dot in the middle
        pygame.draw.circle(screen, (255, 255, 255), center, max(2, s // 8))


class Slider:
    def __init__(self, width: int) -> None:
        self.rect = pygame.Rect(0, 0, width, 24)
        self.dragging = False

    def value_at(self, x: int) -> float:
        return min(1.0, max(0.0, (x - self.rect.left) / self.rect.width))

    def draw(self, screen: pygame.Surface, value: float, enabled: bool) -> None:
        track = pygame.Rect(self.rect.left, self.rect.centery - 3, self.rect.width, 6)
        pygame.draw.rect(screen, (225, 225, 232), track, border_radius=3)
        fill = track.copy()
        fill.width = int(track.width * value)
        pygame.draw.rect(screen, ACCENT if enabled else MUTED, fill, border_radius=3)
        pygame.draw.circle(screen, PANEL, (track.left + fill.width, track.centery), 10)
        pygame.draw.circle(screen, ACCENT if enabled else MUTED, (track.left + fill.width, track.centery), 10, 3)


class SettingsPanel:
    """Modal settings window; changes apply and save immediately."""

    def __init__(self, game: "Game", on_change: Callable[[], None]) -> None:
        self.game = game
        self.on_change = on_change
        self.rect = pygame.Rect(0, 0, 580, 500)
        self.music_slider = Slider(240)
        self.sfx_slider = Slider(240)
        self.btn_music = Button("Açık", 80, 32)
        self.btn_sfx = Button("Açık", 80, 32)
        self.highlight_btns = {name: Button(name, 90, 32) for name in HIGHLIGHTS}
        self.size_btns = {name: Button(name, 90, 32) for name in NUMBER_SIZES}
        self.btn_symbols = Button("Açık", 80, 32)
        self.btn_full = Button("Açık", 80, 32)
        self.btn_close = Button("Kapat", 140, 42)

    def layout(self, screen: pygame.Surface) -> list[tuple[str, int]]:
        self.rect.center = screen.get_rect().center
        ctrl = self.rect.left + 210
        rows = [("Müzik", 80), ("Efekt sesleri", 140), ("Vurgu rengi", 200), ("Numara boyutu", 260), ("Renk simgeleri", 320), ("Tam ekran (F11)", 380)]
        y = {name: self.rect.top + dy for name, dy in rows}
        self.btn_music.rect.midleft = (ctrl, y["Müzik"])
        self.music_slider.rect.midleft = (ctrl + 100, y["Müzik"])
        self.btn_sfx.rect.midleft = (ctrl, y["Efekt sesleri"])
        self.sfx_slider.rect.midleft = (ctrl + 100, y["Efekt sesleri"])
        for i, btn in enumerate(self.highlight_btns.values()):
            btn.rect.midleft = (ctrl + i * 100, y["Vurgu rengi"])
        for i, btn in enumerate(self.size_btns.values()):
            btn.rect.midleft = (ctrl + i * 100, y["Numara boyutu"])
        self.btn_symbols.rect.midleft = (ctrl, y["Renk simgeleri"])
        self.btn_full.rect.midleft = (ctrl, y["Tam ekran (F11)"])
        self.btn_close.rect.midbottom = (self.rect.centerx, self.rect.bottom - 18)
        return [(name, y[name]) for name, _ in rows]

    def handle(self, event: pygame.event.Event) -> bool:
        """Returns False when the panel should close."""
        s = self.game.settings
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for slider in (self.music_slider, self.sfx_slider):
                if slider.rect.inflate(16, 16).collidepoint(event.pos):
                    slider.dragging = True
                    self._slide(slider, event.pos[0])
        elif event.type == pygame.MOUSEMOTION:
            for slider in (self.music_slider, self.sfx_slider):
                if slider.dragging:
                    self._slide(slider, event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_dragging = self.music_slider.dragging or self.sfx_slider.dragging
            self.music_slider.dragging = self.sfx_slider.dragging = False
            if was_dragging:
                self._save()
                return True
            pos = event.pos
            if self.btn_close.hit(pos) or not self.rect.collidepoint(pos):
                return False
            if self.btn_music.hit(pos):
                self.game.audio.toggle_music()
            elif self.btn_sfx.hit(pos):
                self.game.audio.toggle_sfx()
            elif self.btn_symbols.hit(pos):
                s.symbols = not s.symbols
            elif self.btn_full.hit(pos):
                self.game.toggle_fullscreen()
            for name, btn in self.highlight_btns.items():
                if btn.hit(pos):
                    s.highlight = name
            for name, btn in self.size_btns.items():
                if btn.hit(pos):
                    s.number_size = name
            self._save()
        return True

    def _slide(self, slider: Slider, x: int) -> None:
        s = self.game.settings
        if slider is self.music_slider:
            s.music_volume = slider.value_at(x)
        else:
            s.sfx_volume = slider.value_at(x)
        self.game.audio.apply_volumes()

    def _save(self) -> None:
        self.game.settings.save(self.game.settings_file)
        self.on_change()

    def draw(self, screen: pygame.Surface) -> None:
        fonts = self.game.fonts
        s = self.game.settings
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((30, 30, 40, 110))
        screen.blit(veil, (0, 0))
        rows = self.layout(screen)
        pygame.draw.rect(screen, PANEL, self.rect, border_radius=20)
        title = fonts.get(26, True).render("Ayarlar", True, TEXT)
        screen.blit(title, (self.rect.left + 30, self.rect.top + 20))
        for name, y in rows:
            label = fonts.get(18).render(name, True, TEXT)
            screen.blit(label, label.get_rect(midleft=(self.rect.left + 30, y)))
        for btn, on in ((self.btn_music, s.music), (self.btn_sfx, s.sfx), (self.btn_symbols, s.symbols), (self.btn_full, s.fullscreen)):
            btn.label = "Açık" if on else "Kapalı"
            btn.draw(screen, fonts, active=on)
        self.music_slider.draw(screen, s.music_volume, s.music)
        self.sfx_slider.draw(screen, s.sfx_volume, s.sfx)
        for name, btn in self.highlight_btns.items():
            btn.draw(screen, fonts, active=name == s.highlight)
            pygame.draw.rect(screen, HIGHLIGHTS[name], (btn.rect.right - 16, btn.rect.top + 6, 10, btn.rect.height - 12), border_radius=3)
        for name, btn in self.size_btns.items():
            btn.draw(screen, fonts, active=name == s.number_size)
        self.btn_close.draw(screen, fonts, primary=True)
