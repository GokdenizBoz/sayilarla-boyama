# PyInstaller spec: a one-folder Windows build (fast start, works with multiprocessing).
# Build with tools/build.ps1, which prepares build/cache and assets/ first.
from pathlib import Path

root = Path(SPECPATH).parent

a = Analysis(
    [str(root / "main.py")],
    pathex=[str(root / "src")],
    datas=[
        (str(root / "build" / "cache"), "cache"),
        (str(root / "assets" / "icon.png"), "assets"),
    ],
    hiddenimports=[],
    excludes=["tkinter", "matplotlib", "IPython", "pytest", "PyQt5", "PySide6"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SayilarlaBoyama",
    console=False,
    icon=str(root / "assets" / "icon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="SayilarlaBoyama")
