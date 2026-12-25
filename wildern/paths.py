"""Where saves and assets live, both from source and in a packaged build."""

import os
import sys
from pathlib import Path

# The project folder: the one holding main.py, assets/ and worlds/.
ROOT_DIR = Path(__file__).resolve().parents[1]
if getattr(sys, "frozen", False):
    SAVE_DIR = Path(os.environ.get("APPDATA", Path.home())) / "Wildern" / "worlds"
else:
    SAVE_DIR = ROOT_DIR / "worlds"
# Music files live in assets/. A PyInstaller --onefile exe unpacks them to sys._MEIPASS
# (build with --add-data "assets;assets"); an assets folder next to the exe works too.
ASSET_DIRS = [Path(d) / "assets" for d in (
    getattr(sys, "_MEIPASS", None),
    Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else None,
    ROOT_DIR) if d]


def find_asset(name):
    return next((d / name for d in ASSET_DIRS if (d / name).is_file()), None)
