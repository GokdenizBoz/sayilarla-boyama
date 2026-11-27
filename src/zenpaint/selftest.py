"""Headless smoke test of a build: `SayilarlaBoyama.exe --selftest <report-file>`.

Runs without showing a window, exercises the main features and writes a report.
"""

from __future__ import annotations

import time
import traceback
from pathlib import Path


def run(report: Path) -> int:
    lines: list[str] = []

    def log(msg: str) -> None:
        lines.append(msg)
        report.write_text("\n".join(lines), encoding="utf-8")

    try:
        import pygame

        from . import paths
        from .game import Game

        log(f"frozen={paths.FROZEN} data={paths.DATA}")
        start = time.time()
        game = Game()
        while game.pending or len(game.previews) < len(game.specs):
            if time.time() - start > 300:
                raise TimeoutError("pictures not ready")
            time.sleep(0.2)
        log(f"previews ready: {len(game.previews)} in {time.time() - start:.1f}s, failed={sorted(game.failed)}")
        cached = len(list(paths.CACHE.glob("*.npz")))
        log(f"cache files: {cached}")

        from .play import PlayScene

        spec = next(s for s in game.specs if s.id == "owl")
        scene = PlayScene(game, spec)
        game.scene = scene
        scene.draw(game.screen)
        painted = 0
        for region in scene.puzzle.regions:
            if region.color_index == scene.selected and painted < 5:
                pos = scene.to_screen(*region.label_pos)
                scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
                scene.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos))
                painted += 1
        for _ in range(40):
            scene.update(1 / 60)
            scene.draw(game.screen)
        scene.zoom_at(6, scene.canvas_rect().center)
        for _ in range(30):
            scene.draw(game.screen)
        log(f"painted={len(scene.session.order)} tiles={len(scene.tiles)}")

        from .raster import export_png

        out = export_png(scene.puzzle, paths.DATA / "selftest.png", long_side=1200)
        log(f"export ok: {out.stat().st_size} bytes")

        new = game.generate_new("Mandalalar")
        t = time.time()
        while new.id not in game.previews and new.id not in game.failed and time.time() - t < 120:
            time.sleep(0.2)
        log(f"generated {new.title}: ready={new.id in game.previews} in {time.time() - t:.1f}s")

        scene.leave()
        game.running = False
        if game.pool is not None:
            game.pool.shutdown(wait=True)
        pygame.quit()
        ok = not game.failed and new.id in game.previews and painted == 5
        log("RESULT: OK" if ok else "RESULT: FAILED")
        return 0 if ok else 1
    except Exception:
        log(traceback.format_exc())
        log("RESULT: FAILED")
        return 1
