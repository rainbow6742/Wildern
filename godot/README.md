# Wildern, top-down remake (prototype)

A Godot 4.8 remake of Wildern seen from above at a tilt, in the style of Stardew Valley.
The original Python game, in `wildern/`, is separate and still works.

## Run it

From the repository folder, with Godot 4.8 in `~/tools/godot-4.8`:

```bash
make run    # play
make edit   # open the editor
```

For Godot somewhere else, add `GODOT=/path/to/godot`. Without make, open `project.godot`
in Godot 4.8 (the standard version, not .NET) and press F5.

| Key | Action |
| --- | --- |
| WASD or arrows | Move |
| Left mouse (hold) | Chop or mine |
| Right mouse | Place the selected item |
| 1-7 or mouse wheel | Select an item |
| E | Enter or leave the cave |
| F4 | Fullscreen |

Crafting, saving, health and mobs are not in yet. You start with planks and torches.

## Code layout

| Path | What is in it |
| --- | --- |
| `scripts/catalog.gd` | Objects and items: the tables to edit when adding one |
| `scripts/map_data.gd` | One map as plain data |
| `scripts/map_generator.gd` | Makes the island and the cave from a seed |
| `scripts/world_map.gd`, `tiles.gd` | Show a map with tile layers |
| `scripts/player.gd` | Movement and animation |
| `scripts/main.gd` | Mining, placing, travelling between maps, time |
| `scripts/hud.gd`, `lights.gd`, `target_marker.gd` | Hotbar and texts; light and daylight; mouse frame |

To play the same world every time, set `World Seed` on the `Main` node.

## Art

The PNGs in `assets/` are placeholders drawn by `tools/make_placeholder_art.py`. To use
your own, save over a PNG with the same size and layout (the layouts are described in that
script), and do not run the script again. `player.png` has 32x32 frames: rows are down, up
and right; columns are idle x2, walk x4 and tool swing x3. Left is right, mirrored.

## Tests

```bash
make -j test
```
