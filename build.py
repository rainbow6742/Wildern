"""Builds Wildern into a single executable: python build.py

Needs PyInstaller: python -m pip install pyinstaller
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build_command(platform=sys.platform):
    windows = platform == "win32"
    # Without the .exe suffix the output could clash with the wildern/ source folder,
    # so only Windows builds go straight into the project folder.
    return [sys.executable, "-m", "PyInstaller", "--onefile", "--windowed",
            "--icon=Wildernlogo.ico",
            "--add-data", "assets;assets" if windows else "assets:assets",
            "--distpath", "." if windows else "dist",
            # moderngl loads this one by name, so PyInstaller cannot see it
            "--hidden-import", "glcontext",
            "--name=Wildern", "main.py"]


if __name__ == "__main__":
    sys.exit(subprocess.run(build_command(), cwd=ROOT).returncode)
