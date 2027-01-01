# Wildern

A small block-building survival game, in two versions:

| Version | Made with | Status |
| --- | --- | --- |
| **Top-down remake**, in [`godot/`](godot/README.md) | Godot 4.8 | New work happens here. A playable prototype |
| **Original side view**, in `wildern/` | Python and Pygame | Complete, and the one you can download |

## Top-down remake

Walk around a generated island, chop trees, mine, build, and dig for ore in a cave, by day
and by night. Crafting, saving, health, mobs, weather and music are still to come.

```bash
make run        # play
make edit       # open the project in the Godot editor
make -j test    # run the tests
```

This needs make and [Godot 4.8](https://godotengine.org/download/archive/4.8-stable/) in
`~/tools/godot-4.8`; for a copy somewhere else, add `GODOT=/path/to/godot`. Controls, code
layout and how to replace the placeholder art are in [`godot/README.md`](godot/README.md).

Working on the code with an AI agent? See [`AGENTS.md`](AGENTS.md).

# Original side-view game

## Download

Windows: https://github.com/rainbow6742/Wildern/releases/download/latest/Wildern.exe

To run it from the source instead:

```bash
python -m pip install -r requirements.txt
python main.py
```

## Code layout

`main.py` only starts the game; the code lives in the `wildern` package.

| Path | What is in it |
| --- | --- |
| `wildern/settings.py` | Tuning values: sizes, timings, rates |
| `wildern/blocks.py` | Blocks, items, tools and recipes |
| `wildern/paths.py` | Where saves and assets are found |
| `wildern/ui.py`, `wildern/utils.py` | Pixel font and buttons; small helpers |
| `wildern/world/` | `World`: `generation`, `simulation` (fluids, sand, leaves), `storage` (saves) |
| `wildern/entities/` | The player and the mobs |
| `wildern/game/` | `Game`: `game.py` has start-up and the main loop, with one module per feature (`menus`, `controls`, `mining`, `combat`, `weather`, `rendering`, `hud`, ...) |

`World` and `Game` are assembled from one mixin class per module.

To add a block, list it in `blocks.py` (colour, item, description, solidity), give
it a mining time in `game/mining.py` (and add it to `placeable` there), and draw
its details in `game/rendering.py`.

Run the tests with:

```bash
python -m pip install pytest
python -m pytest tests
```

## Controls

- Move: A/D or arrow keys
- Jump: W, Up arrow, or Space
- Swim downward faster: hold S or Down arrow in water or lava
- Look left/right: Q/E; hold Shift with Q or E to recenter
- Settings (main menu or pause menu): choose left, normal, or right view,
  adjust zoom, and toggle clouds on or off
- Mine: hold the left mouse button to mine within five blocks; walls are mined
  first, so you cannot mine through them
- Place: right mouse button
- Hold F to keep attacking; click a nearby mob to strike it
- Open inventory and hand-crafting: I
- Place a workbench, stand nearby, then press Enter for workbench recipes; press Enter again to close
- Pause / resume: Escape
- Eat an apple: Enter (or R when not near a workbench)
- Choose hotbar slot: number keys 1-9 or click a slot
- Save: F5
- Fullscreen on/off: F4 (Fn+F4 on most laptops)
- Click a placed bed to set your respawn point; use one at night to skip to sunrise
- Pause menu: Save & Exit saves before closing; Exit asks whether to discard unsaved changes

Worlds have caves, underground coal/iron/copper/diamond, lakes and rivers,
deep slate, and an unbreakable bedrock floor. Trees and leaves are mineable
but walk-through. Normal and Hard worlds contain hopping hostile slimes; zombies
appear only at night. A day/night cycle shows the sun during the day and the moon
and stars at night, with four minutes each of day and night. Passive fish and
squid can appear in water at any time, and can be attacked along with the
hostile mobs. Slimes have 3-4 HP, zombies 4-5, fish and squid 2, and Laroms 5.
The player, mobs, and flowers use blocky square shapes, and menus and HUD text
use a crisp 5x7 block-glyph font. The player animates while walking, and falling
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
Clouds can be toggled in Settings, and the sun and moon are larger. The natural
cave backdrop starts five blocks below the surface. Breaking dirt or grass
leaves a dirt background; breaking stone or ore
reveals a cave background. Lakes are at least four blocks deep, and river
channels are carved into the terrain with sandy banks.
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
when disabled, death clears carried items and the hotbar. Older saves are updated to include the central
lava vent.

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
