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
- Attack nearby monsters: F or click a slime or zombie
- Open inventory/crafting: I
- Pause / resume: Escape
- Eat an apple: R
- Choose hotbar slot: number keys 1-9 or click a slot
- Save: F5
- Click a placed bed to set your respawn point

Worlds have caves, underground coal/iron/copper/diamond, lakes and rivers,
deep slate, and an unbreakable bedrock floor. Trees and leaves are mineable
but walk-through. Normal and Hard worlds contain hostile slimes and zombies.
The inventory begins empty. Craft planks and a workbench from gathered wood,
then craft tools, torches, and beds in the inventory screen. The world extends
east in generated sections as you explore. Falls cause damage; death returns
you to your placed bed or original spawn. Clouds are blocky and caves have a
dark rock backdrop. Lakes and river channels are carved into the terrain, with
still water and fixed surface highlights; water does not push the player.

In the Worlds menu, select a save to play, edit its name/difficulty/hunger,
or delete it after confirmation. The terrain is preserved when settings change.
Choose a numeric seed when creating a world; the same seed recreates the same
terrain, while leaving it blank picks a random seed. Seeds appear in the world
list for reference.
Worlds are saved as JSON files in `worlds/`. Packaged Windows builds save them
under `%APPDATA%\Wildern\worlds`.
