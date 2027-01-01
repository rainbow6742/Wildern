"""Builds Wildern into a single executable in dist/: python build.py

Needs PyInstaller (requirements-dev.txt). It always builds for the system it runs on, so
Wildern.exe can only be made on Windows; GitHub does that for every push.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build_command():
    return [sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--noconfirm",
            "--icon=Wildernlogo.ico",
            "--add-data", f"topdown/assets{os.pathsep}topdown/assets",
            "--add-data", f"topdown/icon.png{os.pathsep}topdown",
            "--name=Wildern", "main.py"]


if __name__ == "__main__":
    sys.exit(subprocess.run(build_command(), cwd=ROOT).returncode)
