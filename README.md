# Wildern

A small 2.5D block-building survival game made with Python and Pygame.

## Run

Windows (Python 3.12):

```powershell
py -3.12 -m pip install pygame
py -3.12 main.py
```

To package it as a Windows app:

```powershell
py -3.12 -m pip install pyinstaller
py -3.12 -m PyInstaller --onefile --windowed main.py
```

The executable is created at `dist\main.exe`.

Linux:

```bash
cd /root/wildern
.venv/bin/python main.py
```

## Controls

- Move: A/D or arrow keys
- Jump: W, Up arrow, or Space
- Look left/right: Q/E; hold Shift with Q or E to recenter
- Mine: left mouse button
- Place: right mouse button
- Attack nearby slimes: F or click a slime
- Open inventory/crafting: I
- Eat an apple: R
- Choose hotbar slot: number keys 1-9 or click a slot
- Save: F5
- Save and return to menu: Escape

Worlds have caves, underground coal/iron/copper/diamond, lakes and rivers,
deep slate, and an unbreakable bedrock floor. Trees and leaves are mineable
but walk-through. Worlds are 600 blocks wide; Normal and Hard worlds contain
hostile slimes. The inventory begins empty. Craft planks and a workbench from
gathered wood, then craft tools and torches in the inventory screen.

Worlds are saved as JSON files in `worlds/`. Packaged Windows builds save them
under `%APPDATA%\Wildern\worlds`.
