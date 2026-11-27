"""The coloring screen."""

from __future__ import annotations

import math
import threading
import time
from typing import TYPE_CHECKING

import numpy as np
import pygame

from .pictures import PictureSpec, safe_name, shrink
from .puzzle import render
from .raster import export_png, render_view
from .session import PaintSession
from .ui import ACCENT, BG, MUTED, PANEL, TEXT, Button, draw_symbol, text_color_for, to_surface

if TYPE_CHECKING:
    from .game import Game

TOP_H = 56
PALETTE_H = 110
SWATCH_R = 28
SWATCH_GAP = 18
FILL_TIME = 0.45
MIN_LABEL_PX = 10
TILE = 256
TILE_MIN_ZOOM = 0.7  # from here on the view is drawn crisply at screen resolution
MAX_ZOOM = 4.0  # screen pixels per picture pixel
TILE_BUDGET = 0.014  # seconds per frame spent on sharp tiles


class FillAnim:
    """Paint spreading out from the click point across one region."""

    def __init__(self, region_id: int, origin: tuple[float, float], color: tuple[int, int, int], reach: float) -> None:
        self.rid = region_id
        self.origin = origin
        self.color = color
        self.reach = reach
        self.t = 0.0
        self.key: tuple | None = None
        self.surf: pygame.Surface | None = None
        self.base_alpha: np.ndarray | None = None
        self.dist: np.ndarray | None = None
        self.dest = (0, 0)


class PlayScene:
    def __init__(self, game: "Game", spec: PictureSpec) -> None:
        self.game = game
        self.spec = spec
        game.draw_loading(f"Yükleniyor: {spec.title}…")
        self.puzzle = p = game.puzzle_for(spec)
        self.session = PaintSession(p, game.order_for(spec))
        self.pos_x = np.array([r.label_pos[0] for r in p.regions], dtype=np.float32)
        self.pos_y = np.array([r.label_pos[1] for r in p.regions], dtype=np.float32)
        self.radius = np.array([r.label_radius for r in p.regions], dtype=np.float32)
        self.colors = p.region_colors[1:]
        self.shown = self.session.painted.copy()  # regions whose paint is on the base image
        self.done = self.session.complete
        self.selected: int | None = None if self.done else self.session.next_color(0)
        self.replay: dict | None = None
        self.rgb = np.zeros((p.height, p.width, 3), dtype=np.uint8)
        self.fill_lut = np.zeros((p.region_count + 1, 3), dtype=np.uint8)
        self.line_lut = np.zeros_like(self.fill_lut)
        self.surface: pygame.Surface | None = None
        self.tiles: dict[tuple[int, int], pygame.Surface] = {}
        self.tile_scale = -1.0
        self.scaled: pygame.Surface | None = None
        self.scaled_key: tuple | None = None
        self.dirty: list[tuple[int, int, int, int]] = []
        self.refresh_all()
        self.scale = 1.0
        self.ox = 0.0
        self.oy = 0.0
        self.fitted = False
        self.mode: str | None = None
        self.press: tuple[int, int] | None = None
        self.last_paint: tuple[int, int] | None = None
        self.color_finished = False
        self.anims: list[FillAnim] = []
        self.pulses: list[list] = []
        self.toast = ""
        self.toast_t = 0.0
        self.palette_scroll = 0
        self.exporting = False
        self.export_msg: str | None = None
        self.text_cache: dict[tuple[int, int, bool], pygame.Surface] = {}
        self.btn_back = Button("← Menü", 110)
        self.btn_music = Button("Müzik", 86)
        self.btn_sfx = Button("Ses", 66)
        self.btn_settings = Button("Ayarlar", 96)
        self.btn_undo = Button("Geri al", 96)
        self.btn_hint = Button("Bul", 70)
        self.btn_fit = Button("Sığdır", 86)
        self.btn_replay = Button("Tekrar izle", 160, 46)
        self.btn_restart = Button("Yeniden boya", 160, 46)
        self.btn_export = Button("4K PNG kaydet", 170, 46)
        self.btn_menu2 = Button("Menüye dön", 160, 46)
        game.audio.reset_melody()
        if not self.done and not self.session.order:
            self.show_toast("İpucu: basılı tutup sürükleyerek birden çok bölge boyayabilirsin")

    # ---------- state -> pixels (incremental, so big pictures stay smooth)
    @property
    def finished_look(self) -> bool:
        return self.done and self.replay is None

    def refresh_all(self) -> None:
        hl = self.game.settings.highlight_rgb
        self.fill_lut, self.line_lut = self.puzzle.state_luts(self.shown, self.selected, self.finished_look, hl)
        self.rgb = render(self.puzzle, self.shown, self.selected, finished=self.finished_look, texture=self.finished_look, highlight=hl)
        self.surface = to_surface(self.rgb)
        self.scaled_key = None
        self.tiles.clear()

    def refresh_regions(self, ids: list[int] | np.ndarray) -> None:
        p = self.puzzle
        if len(ids) > 300:
            self.refresh_all()
            return
        assert self.surface is not None
        hl = self.game.settings.highlight_rgb
        pixels = pygame.surfarray.pixels3d(self.surface)
        boxes = []
        for rid in ids:
            rid = int(rid)
            sl = p.region_slice(rid)
            inside = p.labels[sl] == rid
            line = p.outline[sl] & inside
            fill_c, line_c = p.pixel_color(rid, bool(self.shown[rid]), self.selected, hl)
            self.fill_lut[rid] = fill_c
            self.line_lut[rid] = line_c
            sub = self.rgb[sl]
            sub[inside & ~line] = fill_c
            sub[line] = line_c
            pixels[sl[1], sl[0]] = sub.swapaxes(0, 1)
            box = (sl[0].start, sl[0].stop, sl[1].start, sl[1].stop)
            self.dirty.append(box)
            boxes.append(box)
        del pixels
        self.invalidate_tiles(boxes)

    def invalidate_tiles(self, boxes: list[tuple[int, int, int, int]]) -> None:
        if not self.tiles:
            return
        s = self.tile_scale
        for y0, y1, x0, x1 in boxes:
            for ty in range(int(y0 * s // TILE) - 1, int(y1 * s // TILE) + 2):
                for tx in range(int(x0 * s // TILE) - 1, int(x1 * s // TILE) + 2):
                    self.tiles.pop((tx, ty), None)

    def set_selected(self, ci: int) -> None:
        if ci == self.selected or self.done:
            return
        old = self.selected
        self.selected = ci
        mask = ~self.shown[1:] & ((self.colors == ci) | (self.colors == (old if old is not None else -2)))
        self.refresh_regions(np.nonzero(mask)[0] + 1)

    # ---------- layout & view
    def canvas_rect(self) -> pygame.Rect:
        w, h = self.game.screen.get_size()
        bottom = 165 if self.finished_look else PALETTE_H
        return pygame.Rect(0, TOP_H, w, max(50, h - TOP_H - bottom))

    def fit_scale(self) -> float:
        c = self.canvas_rect()
        return min((c.width - 40) / self.puzzle.width, (c.height - 30) / self.puzzle.height)

    def fit(self) -> None:
        self.scale = self.fit_scale()
        self.ox = self.oy = -1e9
        self.clamp()

    def clamp(self) -> None:
        c = self.canvas_rect()
        lo = self.fit_scale()
        self.scale = min(max(self.scale, lo), max(lo, MAX_ZOOM))
        for axis in (0, 1):
            size = (self.puzzle.width if axis == 0 else self.puzzle.height) * self.scale
            start, length = (c.left, c.width) if axis == 0 else (c.top, c.height)
            if size <= length:
                value = start + (length - size) / 2
            else:
                current = self.ox if axis == 0 else self.oy
                value = min(max(current, start + length - size - 20), start + 20)
            if axis == 0:
                self.ox = value
            else:
                self.oy = value

    def zoom_at(self, factor: float, pos: tuple[int, int]) -> None:
        ix, iy = self.to_image(pos)
        self.scale *= factor
        self.clamp()
        self.ox = pos[0] - ix * self.scale
        self.oy = pos[1] - iy * self.scale
        self.clamp()

    def to_image(self, pos: tuple[float, float]) -> tuple[float, float]:
        return (pos[0] - self.ox) / self.scale, (pos[1] - self.oy) / self.scale

    def to_screen(self, x: float, y: float) -> tuple[int, int]:
        return int(self.ox + x * self.scale), int(self.oy + y * self.scale)

    def view_key(self) -> tuple:
        return (round(self.scale, 5), round(self.ox, 1), round(self.oy, 1), self.canvas_rect().size)

    def on_display_change(self) -> None:
        self.scaled_key = None
        self.tiles.clear()
        self.fit()

    def on_settings_change(self) -> None:
        self.text_cache.clear()
        self.refresh_all()

    # ---------- palette
    def swatch_centers(self) -> list[tuple[int, int]]:
        w, h = self.game.screen.get_size()
        n = len(self.puzzle.palette)
        step = SWATCH_R * 2 + SWATCH_GAP
        total = n * step - SWATCH_GAP
        x0 = (w - total) // 2 if total < w - 40 else 20 - self.palette_scroll
        cy = h - PALETTE_H // 2
        return [(x0 + SWATCH_R + i * step, cy) for i in range(n)]

    # ---------- painting
    def region_under(self, pos: tuple[int, int]) -> int | None:
        if not self.canvas_rect().collidepoint(pos):
            return None
        ix, iy = self.to_image(pos)
        region = self.puzzle.region_at(int(ix), int(iy))
        return region.id if region else None

    def paint_at(self, pos: tuple[int, int]) -> None:
        rid = self.region_under(pos)
        if rid is None or self.selected is None or not self.session.paint(rid, self.selected):
            return
        ix, iy = self.to_image(pos)
        y0, y1, x0, x1 = (float(v) for v in self.puzzle.bboxes[rid - 1])
        reach = max(math.hypot(cx - ix, cy - iy) for cx in (x0, x1) for cy in (y0, y1))
        self.anims.append(FillAnim(rid, (ix, iy), self.puzzle.palette[self.selected], reach))
        self.game.audio.play("paint")
        self.game.store(self.spec, self.session.order)
        if self.session.remaining(self.selected) == 0:
            self.color_finished = True

    def paint_line(self, a: tuple[int, int], b: tuple[int, int]) -> None:
        steps = max(1, int(math.dist(a, b) / 4))
        for k in range(1, steps + 1):
            t = k / steps
            self.paint_at((round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t)))

    def after_stroke(self) -> None:
        self.session.end_stroke()
        if self.session.complete:
            self.finish_picture()
        elif self.color_finished and self.selected is not None:
            self.game.audio.play("color_done")
            self.show_toast(f"{self.selected + 1} numara tamamlandı!")
            self.set_selected(self.session.next_color(self.selected))
        self.color_finished = False

    def finish_anims(self) -> None:
        ids = [a.rid for a in self.anims]
        for rid in ids:
            self.shown[rid] = True
        self.anims.clear()
        if ids:
            self.refresh_regions(ids)

    def finish_picture(self) -> None:
        self.anims.clear()
        self.pulses.clear()
        self.toast_t = 0.0
        self.shown[:] = self.session.painted
        self.done = True
        self.selected = None
        self.refresh_all()
        self.fit()
        self.game.audio.play("picture_done")
        self.game.store(self.spec, self.session.order)

    def undo(self) -> None:
        ids = self.session.undo()
        if not ids:
            return
        removed = set(ids)
        self.anims = [a for a in self.anims if a.rid not in removed]
        self.shown[ids] = False
        self.refresh_regions(ids)
        self.game.audio.play("undo")
        self.game.store(self.spec, self.session.order)
        if self.selected is not None and self.session.remaining(self.selected) == 0:
            self.set_selected(int(self.puzzle.region_colors[ids[0]]))

    def hint(self) -> None:
        if self.selected is None:
            return
        rid = self.session.hint(self.selected)
        if rid is None:
            return
        region = self.puzzle.regions[rid - 1]
        self.scale = max(self.scale, min(24 / max(region.label_radius, 1.0), MAX_ZOOM))
        c = self.canvas_rect()
        x, y = region.label_pos
        self.ox = c.centerx - x * self.scale
        self.oy = c.centery - y * self.scale
        self.clamp()
        self.pulses.append([(x, y), 0.0])

    def restart(self) -> None:
        self.session.reset()
        self.shown[:] = False
        self.done = False
        self.replay = None
        self.selected = self.session.next_color(0)
        self.refresh_all()
        self.fit()
        self.game.store(self.spec, self.session.order)
        self.game.set_thumb(self.spec, None)

    def start_replay(self) -> None:
        order = list(self.session.order)
        self.replay = {"order": order, "index": 0, "t": 0.0, "total": min(12.0, max(4.0, len(order) * 0.012))}
        self.shown[:] = False
        self.refresh_all()
        self.fit()

    def end_replay(self) -> None:
        self.replay = None
        self.shown[:] = self.session.painted
        self.refresh_all()
        self.fit()
        self.game.audio.play("picture_done")

    def export(self) -> None:
        if self.exporting:
            return
        from .game import export_folder

        folder = export_folder()
        name = safe_name(self.spec.title.replace(" ", "_")) or "resim"
        path = folder / f"{name}.png"
        k = 2
        while path.exists():
            path = folder / f"{name}_{k}.png"
            k += 1
        self.exporting = True
        self.show_toast("4K resim hazırlanıyor…", 30)
        puzzle = self.puzzle

        def work() -> None:
            try:
                export_png(puzzle, path)
                self.export_msg = f"Kaydedildi: {path.parent.parent.name} › {path.parent.name} › {path.name}"
            except Exception as exc:  # disk full, no permission...
                self.export_msg = f"Kaydedilemedi: {exc}"
            self.exporting = False

        threading.Thread(target=work, daemon=True).start()

    def show_toast(self, text: str, seconds: float = 2.2) -> None:
        self.toast = text
        self.toast_t = seconds

    def save_state(self) -> None:
        if self.replay is not None:
            self.replay = None
            self.shown[:] = self.session.painted
            self.refresh_all()
        self.finish_anims()
        self.session.end_stroke()
        self.game.store(self.spec, self.session.order)
        self.game.set_thumb(self.spec, shrink(self.rgb) if self.session.order else None)
        self.game.flush(force=True)

    def leave(self) -> None:
        self.save_state()
        from .menu import MenuScene

        self.game.scene = MenuScene(self.game)

    # ---------- events
    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.game.audio.toggle_music()
            return
        if self.replay is not None:
            if event.type in (pygame.MOUSEBUTTONUP, pygame.KEYDOWN):
                self.end_replay()
            return
        c = self.canvas_rect()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 2, 3):
            if not c.collidepoint(event.pos):
                return
            rid = self.region_under(event.pos)
            if (
                event.button == 1 and not self.done and rid is not None
                and self.selected is not None and self.session.can_paint(rid, self.selected)
            ):
                self.mode = "paint"
                self.session.begin_stroke()
                self.paint_at(event.pos)
                self.last_paint = event.pos
            else:
                self.mode = "press" if event.button == 1 else "pan"
                self.press = event.pos
        elif event.type == pygame.MOUSEMOTION:
            if self.mode == "paint" and self.last_paint is not None:
                self.paint_line(self.last_paint, event.pos)
                self.last_paint = event.pos
            elif self.mode in ("press", "pan"):
                if self.mode == "press" and self.press and math.dist(event.pos, self.press) > 6:
                    self.mode = "pan"
                if self.mode == "pan":
                    self.ox += event.rel[0]
                    self.oy += event.rel[1]
                    self.clamp()
        elif event.type == pygame.MOUSEBUTTONUP:
            if self.mode == "paint":
                self.after_stroke()
            elif self.mode == "press" and event.button == 1 and not self.done:
                self.wrong_click(event.pos)
            elif self.mode is None and event.button == 1:
                self.click_ui(event.pos)
            self.mode = None
            self.press = None
            self.last_paint = None
        elif event.type == pygame.MOUSEWHEEL:
            mouse = pygame.mouse.get_pos()
            if mouse[1] > c.bottom and not self.done:
                self.palette_scroll = max(0, self.palette_scroll - event.y * 40)
            elif self.mode != "paint" and c.collidepoint(mouse):
                self.zoom_at(1.15 ** event.y, mouse)
        elif event.type == pygame.KEYDOWN:
            self.handle_key(event)
        elif event.type in (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED):
            self.clamp()

    def wrong_click(self, pos: tuple[int, int]) -> None:
        rid = self.region_under(pos)
        if rid is None or self.session.painted[rid]:
            return
        self.game.audio.play("wrong")
        self.show_toast(f"Bu bölge {int(self.puzzle.region_colors[rid]) + 1} numara", 1.4)

    def handle_key(self, event: pygame.event.Event) -> None:
        center = self.canvas_rect().center
        n = len(self.puzzle.palette)
        if event.key == pygame.K_ESCAPE:
            self.leave()
        elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self.zoom_at(1.25, center)
        elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.zoom_at(0.8, center)
        elif event.key == pygame.K_0:
            self.fit()
        elif self.done:
            return
        elif event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL:
            self.undo()
        elif event.key == pygame.K_h:
            self.hint()
        elif event.key in (pygame.K_RIGHT, pygame.K_TAB) and self.selected is not None:
            self.set_selected((self.selected + 1) % n)
        elif event.key == pygame.K_LEFT and self.selected is not None:
            self.set_selected((self.selected - 1) % n)
        elif pygame.K_1 <= event.key <= pygame.K_9 and event.key - pygame.K_1 < n:
            self.set_selected(event.key - pygame.K_1)

    def click_ui(self, pos: tuple[int, int]) -> None:
        if self.btn_back.hit(pos) or (self.done and self.btn_menu2.hit(pos)):
            self.leave()
        elif self.btn_music.hit(pos):
            self.game.audio.toggle_music()
        elif self.btn_sfx.hit(pos):
            self.game.audio.toggle_sfx()
        elif self.btn_settings.hit(pos):
            self.game.open_settings()
        elif self.done:
            if self.btn_restart.hit(pos):
                self.restart()
            elif self.btn_replay.hit(pos):
                self.start_replay()
            elif self.btn_export.hit(pos):
                self.export()
        elif self.btn_undo.hit(pos):
            self.undo()
        elif self.btn_hint.hit(pos):
            self.hint()
        elif self.btn_fit.hit(pos):
            self.fit()
        else:
            for ci, center in enumerate(self.swatch_centers()):
                if math.dist(pos, center) <= SWATCH_R + 6:
                    self.set_selected(ci)
                    return

    # ---------- frame
    def update(self, dt: float) -> None:
        finished = [a for a in self.anims if a.t + dt >= FILL_TIME]
        for anim in self.anims:
            anim.t += dt
        if finished:
            self.anims = [a for a in self.anims if a not in finished]
            for anim in finished:
                self.shown[anim.rid] = True
            self.refresh_regions([a.rid for a in finished])
        for pulse in self.pulses:
            pulse[1] += dt
        self.pulses = [p for p in self.pulses if p[1] < 1.6]
        self.toast_t = max(0.0, self.toast_t - dt)
        if self.export_msg:
            self.show_toast(self.export_msg, 5.0)
            self.export_msg = None
        if self.replay is not None:
            r = self.replay
            r["t"] += dt
            target = min(len(r["order"]), int(len(r["order"]) * r["t"] / r["total"]) + 1)
            batch = r["order"][r["index"]:target]
            if batch:
                self.shown[batch] = True
                self.refresh_regions(batch)
                r["index"] = target
            if r["index"] >= len(r["order"]) and r["t"] > r["total"] + 0.4:
                self.end_replay()

    def draw_base(self, screen: pygame.Surface, c: pygame.Rect) -> None:
        """The whole picture scaled from its own resolution (sharp when zoomed out)."""
        x0 = max(0.0, (c.left - self.ox) / self.scale)
        y0 = max(0.0, (c.top - self.oy) / self.scale)
        x1 = min(float(self.puzzle.width), (c.right - self.ox) / self.scale)
        y1 = min(float(self.puzzle.height), (c.bottom - self.oy) / self.scale)
        if x1 <= x0 or y1 <= y0 or self.surface is None:
            return
        sx0, sy0 = int(x0), int(y0)
        sx1, sy1 = min(self.puzzle.width, math.ceil(x1)), min(self.puzzle.height, math.ceil(y1))
        dest_x = round(self.ox + sx0 * self.scale)
        dest_y = round(self.oy + sy0 * self.scale)
        dw = max(1, round((sx1 - sx0) * self.scale))
        dh = max(1, round((sy1 - sy0) * self.scale))
        key = (sx0, sy0, sx1, sy1, dw, dh)
        if key != self.scaled_key or self.scaled is None:
            sub = self.surface.subsurface(pygame.Rect(sx0, sy0, sx1 - sx0, sy1 - sy0))
            self.scaled = pygame.transform.smoothscale(sub, (dw, dh))
            self.scaled_key = key
            self.dirty.clear()
        elif self.dirty:
            fx, fy = dw / (sx1 - sx0), dh / (sy1 - sy0)
            for ry0, ry1, rx0, rx1 in self.dirty:
                ax0, ay0 = max(sx0, rx0 - 2), max(sy0, ry0 - 2)
                ax1, ay1 = min(sx1, rx1 + 2), min(sy1, ry1 + 2)
                if ax1 <= ax0 or ay1 <= ay0:
                    continue
                px0, py0 = math.floor((ax0 - sx0) * fx), math.floor((ay0 - sy0) * fy)
                px1, py1 = min(dw, math.ceil((ax1 - sx0) * fx)), min(dh, math.ceil((ay1 - sy0) * fy))
                if px1 <= px0 or py1 <= py0:
                    continue
                patch = self.surface.subsurface(pygame.Rect(ax0, ay0, ax1 - ax0, ay1 - ay0))
                self.scaled.blit(pygame.transform.smoothscale(patch, (px1 - px0, py1 - py0)), (px0, py0))
            self.dirty.clear()
        screen.blit(self.scaled, (dest_x, dest_y))

    def prepare_tiles(self, c: pygame.Rect) -> tuple[bool, list[tuple[int, int]], tuple[int, int]]:
        """Render missing crisp tiles within the frame budget.

        Returns (all visible tiles ready, visible tile keys, picture origin on screen).
        """
        if self.tile_scale != self.scale:
            self.tiles.clear()
            self.tile_scale = self.scale
        cols = math.ceil(self.puzzle.width * self.scale / TILE)
        rows = math.ceil(self.puzzle.height * self.scale / TILE)
        ox, oy = round(self.ox), round(self.oy)
        tx0, tx1 = max(0, (c.left - ox) // TILE), min(cols - 1, (c.right - 1 - ox) // TILE)
        ty0, ty1 = max(0, (c.top - oy) // TILE), min(rows - 1, (c.bottom - 1 - oy) // TILE)
        visible = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
        start = time.perf_counter()
        for key in visible:
            if key in self.tiles:
                continue
            if time.perf_counter() - start > TILE_BUDGET:
                break
            tx, ty = key
            rgba = render_view(
                self.puzzle, self.fill_lut, self.line_lut, tx * TILE / self.scale, ty * TILE / self.scale,
                self.scale, TILE, TILE, texture=self.finished_look,
            )
            self.tiles[key] = pygame.image.frombuffer(rgba.tobytes(), (TILE, TILE), "RGBA").convert_alpha()
        if len(self.tiles) > 400:
            keep = set(visible)
            self.tiles = {k: v for k, v in self.tiles.items() if k in keep}
        complete = all(k in self.tiles for k in visible)
        return complete, visible, (ox, oy)

    def draw_canvas(self, screen: pygame.Surface) -> None:
        c = self.canvas_rect()
        frame = pygame.Rect(round(self.ox), round(self.oy), round(self.puzzle.width * self.scale), round(self.puzzle.height * self.scale))
        pygame.draw.rect(screen, (225, 220, 212), frame.inflate(10, 10).move(0, 4), border_radius=6)
        screen.set_clip(c)
        if self.scale >= TILE_MIN_ZOOM:
            complete, visible, (ox, oy) = self.prepare_tiles(c)
            if not complete:
                self.draw_base(screen, c)
            for tx, ty in visible:
                tile = self.tiles.get((tx, ty))
                if tile is not None:
                    screen.blit(tile, (ox + tx * TILE, oy + ty * TILE))
        else:
            self.draw_base(screen, c)
        self.draw_anims(screen, c)
        if not self.done:
            self.draw_numbers(screen, c)
        self.draw_pulses(screen)
        screen.set_clip(None)

    def _prepare_anim(self, anim: FillAnim, c: pygame.Rect) -> None:
        p = self.puzzle
        y0, y1, x0, x1 = (int(v) for v in p.bboxes[anim.rid - 1])
        vx0 = max(x0, int((c.left - self.ox) / self.scale))
        vy0 = max(y0, int((c.top - self.oy) / self.scale))
        vx1 = min(x1, math.ceil((c.right - self.ox) / self.scale))
        vy1 = min(y1, math.ceil((c.bottom - self.oy) / self.scale))
        anim.key = self.view_key()
        anim.surf = None
        if vx1 <= vx0 or vy1 <= vy0:
            return
        sl = (slice(vy0, vy1), slice(vx0, vx1))
        mask = (p.labels[sl] == anim.rid) & ~p.outline[sl]
        src = pygame.Surface((vx1 - vx0, vy1 - vy0), pygame.SRCALPHA)
        src.fill((*anim.color, 255))
        alpha = pygame.surfarray.pixels_alpha(src)
        alpha[:] = mask.T.astype(np.uint8) * 255
        del alpha
        dw = max(1, round((vx1 - vx0) * self.scale))
        dh = max(1, round((vy1 - vy0) * self.scale))
        anim.surf = pygame.transform.smoothscale(src, (dw, dh))
        anim.base_alpha = pygame.surfarray.pixels_alpha(anim.surf).astype(np.float32)
        gx = vx0 + (np.arange(dw, dtype=np.float32) + 0.5) / self.scale
        gy = vy0 + (np.arange(dh, dtype=np.float32) + 0.5) / self.scale
        anim.dist = np.hypot(gx[:, None] - anim.origin[0], gy[None, :] - anim.origin[1])
        anim.dest = (round(self.ox + vx0 * self.scale), round(self.oy + vy0 * self.scale))

    def draw_anims(self, screen: pygame.Surface, c: pygame.Rect) -> None:
        for anim in self.anims:
            if anim.key != self.view_key():
                self._prepare_anim(anim, c)
            if anim.surf is None or anim.base_alpha is None or anim.dist is None:
                continue
            k = min(1.0, anim.t / FILL_TIME)
            radius = anim.reach * (1 - (1 - k) ** 3) + 1
            feather = 8 / self.scale
            alpha = pygame.surfarray.pixels_alpha(anim.surf)
            alpha[:] = (anim.base_alpha * np.clip((radius - anim.dist) / feather, 0, 1)).astype(np.uint8)
            del alpha
            screen.blit(anim.surf, anim.dest)

    def number_surface(self, number: int, size: int, strong: bool) -> pygame.Surface:
        key = (number, size, strong)
        if key not in self.text_cache:
            color = (20, 20, 20) if strong else (120, 120, 120)
            self.text_cache[key] = self.game.fonts.get(size, strong).render(str(number), True, color)
        return self.text_cache[key]

    def draw_numbers(self, screen: pygame.Surface, c: pygame.Rect) -> None:
        k = self.game.settings.number_scale
        sizes = np.minimum(self.radius * self.scale * 1.25 * k, 44 * k)
        sx = self.ox + self.pos_x * self.scale
        sy = self.oy + self.pos_y * self.scale
        open_ = ~self.session.painted[1:]
        on_screen = (sx > c.left - 30) & (sx < c.right + 30) & (sy > c.top - 30) & (sy < c.bottom + 30)
        for i in np.nonzero(open_ & on_screen & (sizes >= MIN_LABEL_PX))[0]:
            surf = self.number_surface(int(self.colors[i]) + 1, int(sizes[i]), bool(self.colors[i] == self.selected))
            screen.blit(surf, surf.get_rect(center=(int(sx[i]), int(sy[i]))))
        # regions too small for a readable number get a dot when they need the selected color
        tiny = open_ & on_screen & (sizes < MIN_LABEL_PX) & (self.colors == (self.selected if self.selected is not None else -2))
        for i in np.nonzero(tiny)[0]:
            r = int(max(3, min(6, self.radius[i] * self.scale)))
            pygame.draw.circle(screen, (255, 255, 255), (int(sx[i]), int(sy[i])), r + 2)
            pygame.draw.circle(screen, ACCENT, (int(sx[i]), int(sy[i])), r)

    def draw_pulses(self, screen: pygame.Surface) -> None:
        for (x, y), t in self.pulses:
            cx, cy = self.to_screen(x, y)
            for k in range(3):
                local = t - k * 0.25
                if 0 <= local <= 1.0:
                    radius = int(12 + 60 * local)
                    ring = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
                    pygame.draw.circle(ring, (*ACCENT, int(230 * (1 - local))), (radius + 4, radius + 4), radius, 4)
                    screen.blit(ring, ring.get_rect(center=(cx, cy)))

    def draw_top(self, screen: pygame.Surface) -> None:
        w = screen.get_width()
        fonts = self.game.fonts
        pygame.draw.rect(screen, PANEL, (0, 0, w, TOP_H))
        pygame.draw.line(screen, (230, 226, 220), (0, TOP_H - 1), (w, TOP_H - 1))
        self.btn_back.rect.topleft = (12, 10)
        self.btn_back.draw(screen, fonts)
        right = w - 12
        if self.done:
            buttons = [self.btn_settings, self.btn_sfx, self.btn_music]
        else:
            buttons = [self.btn_fit, self.btn_hint, self.btn_undo, self.btn_settings, self.btn_sfx, self.btn_music]
        for btn in buttons:
            btn.rect.topright = (right, 10)
            right = btn.rect.left - 8
        s = self.game.settings
        for btn in buttons:
            off = (btn is self.btn_undo and not self.session.strokes) or (btn is self.btn_music and not s.music) or (btn is self.btn_sfx and not s.sfx)
            btn.draw(screen, fonts, off=off)
        title = fonts.get(22, True).render(self.spec.title, True, TEXT)
        screen.blit(title, title.get_rect(midleft=(140, TOP_H // 2)))
        pct = fonts.get(18).render(f"%{int(self.puzzle.progress(self.session.painted) * 100)}", True, MUTED)
        screen.blit(pct, pct.get_rect(midleft=(150 + title.get_width(), TOP_H // 2 + 1)))

    def draw_palette(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        fonts = self.game.fonts
        symbols = self.game.settings.symbols
        pygame.draw.rect(screen, PANEL, (0, h - PALETTE_H, w, PALETTE_H))
        pygame.draw.line(screen, (230, 226, 220), (0, h - PALETTE_H), (w, h - PALETTE_H))
        for ci, (cx, cy) in enumerate(self.swatch_centers()):
            color = self.puzzle.palette[ci]
            total = self.puzzle.total(ci)
            left = self.session.remaining(ci)
            selected = ci == self.selected
            r = SWATCH_R + (4 if selected else 0)
            cy_s = cy - (8 if selected else 0)
            if selected:
                pygame.draw.circle(screen, ACCENT, (cx, cy_s), r + 7, 3)
            pygame.draw.circle(screen, (210, 210, 210), (cx, cy_s), r + 1)
            pygame.draw.circle(screen, color, (cx, cy_s), r)
            if left == 0:
                pts = [(cx - 10, cy_s), (cx - 3, cy_s + 8), (cx + 11, cy_s - 8)]
                pygame.draw.lines(screen, text_color_for(color), False, pts, 4)
            else:
                surf = fonts.get(22 if selected else 20, True).render(str(ci + 1), True, text_color_for(color))
                screen.blit(surf, surf.get_rect(center=(cx, cy_s)))
            if total and 0 < left < total:
                done_ratio = 1 - left / total
                arc = pygame.Rect(0, 0, (r + 4) * 2, (r + 4) * 2)
                arc.center = (cx, cy_s)
                pygame.draw.arc(screen, ACCENT, arc, math.pi / 2 - done_ratio * 2 * math.pi, math.pi / 2, 3)
            if symbols:
                badge = (cx + r - 4, cy_s - r + 4)
                pygame.draw.circle(screen, (255, 255, 255), badge, 11)
                pygame.draw.circle(screen, (200, 200, 200), badge, 11, 1)
                draw_symbol(screen, ci, badge, 12, (40, 40, 40))
            if left == 0:
                veil = pygame.Surface(((r + 2) * 2, (r + 2) * 2), pygame.SRCALPHA)
                pygame.draw.circle(veil, (255, 255, 255, 110), (r + 2, r + 2), r + 2)
                screen.blit(veil, veil.get_rect(center=(cx, cy_s)))
            else:
                cnt = fonts.get(13).render(str(left), True, MUTED)
                screen.blit(cnt, cnt.get_rect(center=(cx, cy + SWATCH_R + 16)))

    def draw_toast(self, screen: pygame.Surface) -> None:
        if self.toast_t <= 0:
            return
        alpha = min(1.0, self.toast_t / 0.3)
        surf = self.game.fonts.get(18, True).render(self.toast, True, (255, 255, 255))
        box = surf.get_rect().inflate(32, 16)
        panel = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, (40, 40, 40, int(210 * alpha)), panel.get_rect(), border_radius=18)
        panel.blit(surf, surf.get_rect(center=panel.get_rect().center))
        c = self.canvas_rect()
        screen.blit(panel, panel.get_rect(midbottom=(c.centerx, c.bottom - 16)))

    def draw_done(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        fonts = self.game.fonts
        panel = pygame.Rect(0, 0, 760, 140)
        panel.midbottom = (w // 2, h - 16)
        shadow = pygame.Surface(panel.size, pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 40), shadow.get_rect(), border_radius=18)
        screen.blit(shadow, panel.move(0, 4))
        pygame.draw.rect(screen, PANEL, panel, border_radius=18)
        msg = fonts.get(28, True).render("Tebrikler! Resim tamamlandı", True, TEXT)
        screen.blit(msg, msg.get_rect(midtop=(panel.centerx, panel.top + 16)))
        buttons = [self.btn_replay, self.btn_restart, self.btn_export, self.btn_menu2]
        gap = 16
        total = sum(b.rect.width for b in buttons) + gap * (len(buttons) - 1)
        x = panel.centerx - total // 2
        for b in buttons:
            b.rect.topleft = (x, panel.bottom - 64)
            x += b.rect.width + gap
        self.btn_replay.draw(screen, fonts)
        self.btn_restart.draw(screen, fonts)
        self.btn_export.draw(screen, fonts, off=self.exporting)
        self.btn_menu2.draw(screen, fonts, primary=True)

    def draw(self, screen: pygame.Surface) -> None:
        if not self.fitted:
            self.fit()
            self.fitted = True
        screen.fill(BG)
        self.draw_canvas(screen)
        self.draw_top(screen)
        if self.replay is not None:
            msg = self.game.fonts.get(16).render("Tekrar izleniyor… (geçmek için tıkla)", True, MUTED)
            screen.blit(msg, msg.get_rect(midbottom=(screen.get_width() // 2, screen.get_height() - 40)))
        elif self.done:
            self.draw_done(screen)
        else:
            self.draw_palette(screen)
        self.draw_toast(screen)
