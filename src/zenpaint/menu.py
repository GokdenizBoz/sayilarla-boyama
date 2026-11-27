"""Picture gallery: today's picture, categories, completed gallery and new-picture cards."""

from __future__ import annotations

from typing import TYPE_CHECKING, Union

import pygame

from .pictures import CATEGORIES, GENERATED, USER_CATEGORY, PictureSpec, daily_spec
from .ui import ACCENT, BG, MUTED, PANEL, TEXT, Button

if TYPE_CHECKING:
    from .game import Game

TODAY = "Bugün"
GALLERY = "Galeri"
TABS = [TODAY] + CATEGORIES + [GALLERY]
Item = Union[PictureSpec, str]  # a picture or "new" (the generate card)


class MenuScene:
    CARD_W = 240
    CARD_H = 300
    THUMB = 220

    def __init__(self, game: "Game") -> None:
        self.game = game
        self.scroll = 0
        self.header_h = 150
        self.cards: list[tuple[pygame.Rect, Item]] = []
        self.headers: list[tuple[tuple[int, int], str]] = []
        self.tabs: list[tuple[pygame.Rect, str]] = []
        self.spin = 0.0
        self.btn_music = Button("Müzik", 86)
        self.btn_sfx = Button("Ses", 66)
        self.btn_settings = Button("Ayarlar", 100)
        self.btn_folder = Button("Klasörü aç", 140, 40)

    # ----- content
    def sections(self) -> list[tuple[str | None, list[Item]]]:
        game = self.game
        cat = game.category
        if cat == TODAY:
            daily = daily_spec(game.specs)
            ongoing = [s for s in game.specs if 0 < game.progress_ratio(s) < 1 and s.id != daily.id]
            result: list[tuple[str | None, list[Item]]] = [("Günün resmi", [daily])]
            if ongoing:
                result.append(("Devam et", list(ongoing)))
            return result
        if cat == GALLERY:
            return [(None, [s for s in game.specs if game.progress_ratio(s) >= 1])]
        items: list[Item] = list(game.specs_in(cat))
        if cat in GENERATED:
            items.append("new")
        return [(None, items)]

    def layout(self, screen: pygame.Surface) -> None:
        w = screen.get_width()
        fonts = self.game.fonts
        self.btn_settings.rect.topright = (w - 40, 22)
        self.btn_sfx.rect.topright = (self.btn_settings.rect.left - 10, 22)
        self.btn_music.rect.topright = (self.btn_sfx.rect.left - 10, 22)
        self.tabs = []
        x, y = 40, 86
        for cat in TABS:
            label = fonts.get(16, True).render(cat, True, TEXT)
            width = label.get_width() + 28
            if x + width > w - 30:
                x, y = 40, y + 46
            self.tabs.append((pygame.Rect(x, y, width, 38), cat))
            x += width + 8
        self.header_h = y + 58
        cols = max(1, (w - 40) // (self.CARD_W + 24))
        x0 = (w - cols * (self.CARD_W + 24) + 24) // 2
        self.cards, self.headers = [], []
        top = self.header_h + 14 - self.scroll
        for title, items in self.sections():
            if title:
                self.headers.append(((x0, top), title))
                top += 40
            for i, item in enumerate(items):
                r, c = divmod(i, cols)
                rect = pygame.Rect(x0 + c * (self.CARD_W + 24), top + r * (self.CARD_H + 24), self.CARD_W, self.CARD_H)
                self.cards.append((rect, item))
            rows = (len(items) + cols - 1) // cols
            top += rows * (self.CARD_H + 24) + 10

    # ----- events
    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEWHEEL:
            bottom = max((r.bottom for r, _ in self.cards), default=0) + self.scroll
            max_scroll = max(0, bottom - self.game.screen.get_height() + 40)
            self.scroll = int(min(max(self.scroll - event.y * 60, 0), max_scroll))
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.click(event.pos)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.quit()
            elif event.key == pygame.K_m:
                self.game.audio.toggle_music()

    def click(self, pos: tuple[int, int]) -> None:
        if self.btn_music.hit(pos):
            self.game.audio.toggle_music()
            return
        if self.btn_sfx.hit(pos):
            self.game.audio.toggle_sfx()
            return
        if self.btn_settings.hit(pos):
            self.game.open_settings()
            return
        if self.game.category == USER_CATEGORY and self.btn_folder.hit(pos):
            from .game import USER_PICTURES, open_folder

            open_folder(USER_PICTURES)
            return
        for rect, cat in self.tabs:
            if rect.collidepoint(pos):
                self.game.category = cat
                self.scroll = 0
                if cat == USER_CATEGORY:
                    self.game.rescan_user_pictures()
                for spec in self.game.specs_in(cat):
                    self.game.request(spec)
                return
        if pos[1] < self.header_h:
            return
        for rect, item in self.cards:
            if not rect.collidepoint(pos):
                continue
            if item == "new":
                self.game.generate_new(self.game.category)
            elif isinstance(item, PictureSpec) and item.id not in self.game.failed:
                from .play import PlayScene

                self.game.scene = PlayScene(self.game, item)
            return

    def update(self, dt: float) -> None:
        self.spin += dt

    def on_display_change(self) -> None:
        self.scroll = 0

    def on_settings_change(self) -> None:
        pass

    # ----- drawing
    def draw_card(self, screen: pygame.Surface, rect: pygame.Rect, spec: PictureSpec, mouse: tuple[int, int]) -> None:
        fonts = self.game.fonts
        lift = 4 if rect.collidepoint(mouse) and mouse[1] > self.header_h else 0
        card = rect.move(0, -lift)
        pygame.draw.rect(screen, (225, 220, 212), card.move(0, 4), border_radius=16)
        pygame.draw.rect(screen, PANEL, card, border_radius=16)
        box = pygame.Rect(card.left + 10, card.top + 10, self.THUMB, self.THUMB)
        thumb = self.game.thumb_for(spec)
        if thumb is not None:
            screen.blit(thumb, thumb.get_rect(center=box.center))
        else:
            pygame.draw.rect(screen, (246, 244, 240), box, border_radius=10)
            msg = "Açılamadı" if spec.id in self.game.failed else "Hazırlanıyor…"
            surf = fonts.get(16).render(msg, True, MUTED)
            screen.blit(surf, surf.get_rect(center=(box.centerx, box.centery + 30)))
            if spec.id not in self.game.failed:
                a = self.spin * 5
                pygame.draw.arc(screen, ACCENT, pygame.Rect(box.centerx - 18, box.centery - 30, 36, 36), a, a + 4.2, 4)
        title = fonts.get(20, True).render(spec.title, True, TEXT)
        screen.blit(title, (card.left + 14, card.bottom - 58))
        preview = self.game.previews.get(spec.id)
        if preview is not None:
            ratio = self.game.progress_ratio(spec)
            bar = pygame.Rect(card.left + 14, card.bottom - 22, card.width - 130, 8)
            pygame.draw.rect(screen, (235, 235, 235), bar, border_radius=4)
            if ratio > 0:
                pygame.draw.rect(screen, ACCENT, (bar.left, bar.top, max(8, int(bar.width * ratio)), bar.height), border_radius=4)
            status = "Bitti" if ratio >= 1 else f"%{int(ratio * 100)}"
            pct = fonts.get(14).render(f"{status} · {preview.region_count} bölge", True, MUTED)
            screen.blit(pct, pct.get_rect(midright=(card.right - 12, bar.centery)))

    def draw_new_card(self, screen: pygame.Surface, rect: pygame.Rect, mouse: tuple[int, int]) -> None:
        fonts = self.game.fonts
        hover = rect.collidepoint(mouse) and mouse[1] > self.header_h
        color = ACCENT if hover else (200, 196, 210)
        pygame.draw.rect(screen, (250, 249, 246), rect, border_radius=16)
        for i in range(0, rect.width, 18):  # dashed border
            pygame.draw.line(screen, color, (rect.left + i, rect.top), (rect.left + min(i + 9, rect.width), rect.top), 2)
            pygame.draw.line(screen, color, (rect.left + i, rect.bottom - 1), (rect.left + min(i + 9, rect.width), rect.bottom - 1), 2)
        for i in range(0, rect.height, 18):
            pygame.draw.line(screen, color, (rect.left, rect.top + i), (rect.left, rect.top + min(i + 9, rect.height)), 2)
            pygame.draw.line(screen, color, (rect.right - 1, rect.top + i), (rect.right - 1, rect.top + min(i + 9, rect.height)), 2)
        cx, cy = rect.centerx, rect.centery - 20
        pygame.draw.circle(screen, color, (cx, cy), 34, 3)
        pygame.draw.line(screen, color, (cx - 16, cy), (cx + 16, cy), 4)
        pygame.draw.line(screen, color, (cx, cy - 16), (cx, cy + 16), 4)
        label = fonts.get(19, True).render("Yeni üret", True, TEXT)
        screen.blit(label, label.get_rect(center=(cx, cy + 62)))
        sub = fonts.get(14).render("Her seferinde farklı bir resim", True, MUTED)
        screen.blit(sub, sub.get_rect(center=(cx, cy + 88)))

    def draw(self, screen: pygame.Surface) -> None:
        self.layout(screen)
        screen.fill(BG)
        fonts = self.game.fonts
        mouse = pygame.mouse.get_pos()
        for (x, y), title in self.headers:
            if y > self.header_h - 30:
                screen.blit(fonts.get(22, True).render(title, True, TEXT), (x + 4, y))
        for rect, item in self.cards:
            if rect.bottom < self.header_h or rect.top > screen.get_height():
                continue
            if item == "new":
                self.draw_new_card(screen, rect, mouse)
            elif isinstance(item, PictureSpec):
                self.draw_card(screen, rect, item, mouse)
        if self.game.category == USER_CATEGORY:
            text = "Fotoğraflarını bu klasöre koy, sonra bu sekmeye yeniden tıkla: desenli bir boyamaya dönüşürler."
            msg = fonts.get(16).render(text, True, MUTED)
            bottom = max((r.bottom for r, _ in self.cards), default=self.header_h + 20)
            y = bottom + 40
            screen.blit(msg, msg.get_rect(midtop=(screen.get_width() // 2, y)))
            self.btn_folder.rect.midtop = (screen.get_width() // 2, y + 34)
            self.btn_folder.draw(screen, fonts, primary=True)
        elif not self.cards:
            msg = fonts.get(19).render("Bitirdiğin resimler burada toplanır.", True, MUTED)
            screen.blit(msg, msg.get_rect(center=(screen.get_width() // 2, self.header_h + 120)))
        pygame.draw.rect(screen, BG, (0, 0, screen.get_width(), self.header_h))
        screen.blit(fonts.get(34, True).render("Sayılarla Boyama", True, TEXT), (40, 18))
        busy = len(self.game.pending)
        if busy:
            total = len(self.game.specs)
            ready = len(self.game.previews)
            note = fonts.get(15).render(f"Resimler hazırlanıyor… {ready}/{total}", True, MUTED)
            screen.blit(note, note.get_rect(midright=(self.btn_music.rect.left - 20, self.btn_music.rect.centery)))
        self.btn_music.draw(screen, fonts, off=not self.game.settings.music)
        self.btn_sfx.draw(screen, fonts, off=not self.game.settings.sfx)
        self.btn_settings.draw(screen, fonts)
        for rect, cat in self.tabs:
            active = cat == self.game.category
            color = ACCENT if active else ((232, 230, 240) if rect.collidepoint(mouse) else PANEL)
            pygame.draw.rect(screen, color, rect, border_radius=19)
            label = fonts.get(16, True).render(cat, True, (255, 255, 255) if active else TEXT)
            screen.blit(label, label.get_rect(center=rect.center))
