# Wildern

A small first-person block-building survival game made with Python, Pygame and OpenGL.
The world is 2.5D: real 3D blocks in a valley that is 64 blocks deep and goes on without
end to the left and right.

## Run

Windows (Python 3.12):

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 main.py
```

To package it as a Windows app:

```powershell
py -3.12 -m pip install pyinstaller
py -3.12 build.py
```

This creates `Wildern.exe` in the project folder, with the music built in, so the
file can be shared on its own. On Linux, `python build.py` creates `dist/Wildern`.

GitHub also builds `Wildern.exe` on every push. The newest build of `main` can be
downloaded from the [latest release](https://github.com/rainbow6742/Wildern/releases/latest);
builds of other branches are under Artifacts in their run on the Actions tab.

The game needs a graphics driver with OpenGL 3.3 or newer.

Linux:

```bash
cd /root/wildern
.venv/bin/python main.py
```

## Code layout

`main.py` only starts the game; the code lives in the `wildern` package.

| Path | What is in it |
| --- | --- |
| `wildern/settings.py` | Tuning values: sizes, timings, rates |
| `wildern/blocks.py` | Blocks, items, tools and recipes |
| `wildern/paths.py` | Where saves and assets are found |
| `wildern/ui.py`, `wildern/utils.py` | Pixel font, buttons, slider and scrolling pages; small helpers |
| `wildern/world/` | `World`: `generation`, `simulation` (fluids, sand, leaves), `storage` (saves) |
| `wildern/entities/` | The player and the mobs; `physics` has collisions and rays |
| `wildern/render/` | Draws a `Scene` with OpenGL: `textures` and `meshing` (blocks), `models` (creatures), `sky`, `camera`, `renderer` |
| `wildern/game/` | `Game`: `game.py` has start-up and the main loop, with one module per feature (`menus`, `controls`, `mining`, `combat`, `weather`, `rendering`, `hud`, ...) |

`World` and `Game` are assembled from one mixin class per module.

Positions are (x, y, z) with y pointing down: blocks in the world, and 32 pixels per block
for everything that moves. Only `wildern/render/` turns y around to point up.

To add a block, list it in `blocks.py` (`BLOCKS`, colour, solidity, mining time, and the item
with its description; add it to `PLACEABLE_ITEMS` if it can be placed), and paint its
texture in `render/textures.py`.

Run the tests with:

```bash
python -m pip install -r requirements.txt pytest
python -m pytest tests
```

## Controls

- Move: W, A, S, D or the arrow keys
- Look around: mouse, or hold Q/E to turn left/right. In WSL, where the mouse cannot be
  locked, hold it at the window's edge to keep turning
- Jump: Space; hold it to swim up
- Swim downward faster: hold Shift in water or lava
- Mine: hold the left mouse button on the outlined block, up to five blocks away
- Place: right mouse button, against the block you look at
- Attack: click a mob in front of you, or hold F to keep attacking
- Settings (main menu or pause menu): scroll with the mouse wheel. The perspective slider
  goes from 1.00 (closest) to 0.50; lower values show more, and 0.50 is third person.
  Clouds can be turned on or off
- Open inventory and hand-crafting: I
- Place a workbench, stand nearby, then press Enter for workbench recipes; press Enter again to close
- Pause / resume: Escape
- Eat an apple: Enter (or R when not near a workbench)
- Choose hotbar slot: number keys 1-9 or the mouse wheel
- Save: F5
- Fullscreen on/off: F4 (Fn+F4 on most laptops)
- Right-click a placed bed to set your respawn point; use one at night to skip to sunrise
- Pause menu: Save & Exit saves before closing; Exit asks whether to discard unsaved changes

Worlds have caves, underground coal/iron/copper/diamond, lakes and rivers,
deep slate, and an unbreakable bedrock floor. Trees and leaves are solid
and mineable. Normal and Hard worlds contain hopping hostile slimes; zombies
appear only at night. A day/night cycle shows the sun during the day and the moon
and stars at night, with four minutes each of day and night. Passive fish and
squid can appear in water at any time, and can be attacked along with the
hostile mobs. Slimes have 3-4 HP, zombies 4-5, fish and squid 2, and Laroms 5.
The player and mobs are 3D figures made of pixelated boxes, and flowers are a stem with
petals, a fifth of a block tall. Cracks show on all six sides of a block while it is mined,
except on blocks that break instantly. Menus and HUD text use a crisp 5x7 block-glyph
font. The player animates while walking, and falling
is slowed in water and lava. Daylight fades gradually into night and back again.
Damaged mobs show a health bar; it is hidden while they are at full health.
The inventory begins empty and has a fixed icon-only slot for every item.
Hover over or select an item to see its count and description in the inventory
details panel. Craft planks, sticks, and a workbench by hand; place the workbench
and press Enter nearby to reveal and use the advanced crafting recipes. Crafting
rows have extra spacing, and the mouse wheel scrolls through longer recipe lists.
You can break stone and ore blocks by hand, but need the right pickaxe to get
their drops: wood for stone/deepslate, stone for coal, copper, and iron, and
iron for diamond. Leaves break instantly, and wood takes longer than dirt.
Unsupported leaves decay one at a time after 45 seconds without nearby wood.
Unsupported sand falls but stops above water and lava instead of replacing them.
Higher-tier pickaxes speed up all breakable blocks; harder blocks take longer.
The inventory has dedicated icon-only slots with item names
shown on selection or hover. Combat includes a visible swing animation.
Torches, tools, armor, and beds are craftable at a workbench. The world has no
horizontal border and generates new sections as you explore in either
direction, with gradual terrain at generated edges. Falls of 12 blocks
or more cause damage; death returns you to your placed bed or original spawn.
Clouds can be toggled in Settings, and the sun and moon are larger.
Lakes are at least four blocks deep, and river channels are carved into the terrain with sandy banks.
River and lake edges have a low, climbable shore; jumping in water or lava near
land can lift you about 1.5 blocks to help you get out.
Water visibly animates, falls into open spaces, and spreads a limited distance
when blocked, up to 10 tiles; it can fall up to 99,999 tiles (subject to the
world's height) and is generated in newly explored sections. It does not push
the player, and landing in water cancels fall damage. Blocks can be placed in
water or lava. Empty hotbar slots disappear when their item count reaches zero
and return when the item is collected again. Underground lava also flows and can be swum
through; a guaranteed lava vent sits underground near the world center, with
additional deep pools. Lava slows upward movement and deals 15 HP/s; Laroms in
lava attack for 10 damage. Hostile cave spiders spawn underground and attack
for 10 damage. Slimes and zombies jump while chasing and jump over obstacles.
Wood, stone, iron, and diamond armor can be crafted
at a workbench and equipped from the inventory; each tier reduces incoming
damage. Health naturally regenerates at 1 HP/s. Eating an apple grants
Regeneration I for 100 seconds, adding 3 HP/s; the effect and remaining time
appear at the screen edge. Staying fully underwater for 15 seconds starts
drowning at 8 HP/s, with an underwater warning and a numbered damage counter.
World creation and world settings include a Keep Inventory on Death option;
when disabled, death clears carried items and the hotbar. Worlds from the
older 2D game still load: their ground is stretched through the new depth, with buildings
in the middle, and saving stores them in the new format.

Snow biomes appear along the way as you explore, with snow blocks on the
ground, snow-capped trees, and ice over lakes and rivers. Snow and ice can be
mined by hand, collected, and placed. Ice is slippery: you speed up slowly and slide to a stop. It snows there only while the world has rain or a thunderstorm; the rest
of the world gets rain as usual. The snow biome has its own song above ground, day and
night and in any weather; underground the cave song plays. Worlds saved before snow biomes were added keep
their explored terrain and get snow biomes in newly generated sections.

In the Worlds menu, select a save to play, edit its name/difficulty/hunger,
or delete it after confirmation. The pause menu can also edit the current world
or load another saved world. The terrain is preserved when settings change.
Choose a numeric seed when creating a world; the same seed recreates the same
terrain, while leaving it blank picks a random seed. Seeds appear in the world
list for reference.
Worlds are saved as JSON files in `worlds/`. Packaged Windows builds save them
under `%APPDATA%\Wildern\worlds`.

## Bug log

| Bug | Cause | Status |
| --- | --- | --- |
| Question marks instead of `•` and `—` in menus, the HUD and the inventory, such as "GATHER ? BUILD ? EXPLORE" on the main menu | These characters were garbled in the font (`PixelFont.GLYPHS` in `wildern/ui.py`) and in the texts, by saving the files with the wrong encoding | Fixed; `tests/test_ui.py` checks that the font has every character used. Save source files as UTF-8 |
| In WSL the mouse is not captured: it leaves the window and the view stops turning | WSL does not let Linux programs lock the Windows cursor | Worked around: the view follows the cursor and keeps turning while it is at the window's edge. `Wildern.exe` locks the mouse as usual |
