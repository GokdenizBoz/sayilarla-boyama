"""Start the paint-by-number game: python main.py"""

import multiprocessing
import os
import sys
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

if __name__ == "__main__":
    multiprocessing.freeze_support()
    if len(sys.argv) >= 3 and sys.argv[1] == "--selftest":
        # headless check of a build, with its own empty data folder
        report = Path(sys.argv[2]).resolve()
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        os.environ["LOCALAPPDATA"] = str(report.parent / "selftest-data")
        from zenpaint.selftest import run

        sys.exit(run(report))
    from zenpaint.game import main

    main()
