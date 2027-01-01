# Inside the game

The Godot 4.8 project. How to play, run, test and build it is in the
[main README](../README.md). Without make, open `project.godot` in Godot 4.8 (the standard
version, not .NET) and press F5.

## Code layout

| Path | What is in it |
| --- | --- |
| `scripts/catalog.gd` | Objects, items and diggable ground: the tables to edit when adding one |
| `scripts/map_data.gd` | One map as plain data |
| `scripts/map_generator.gd` | Makes the island and the cave from a seed |
| `scripts/world_map.gd`, `tiles.gd` | Show a map with tile layers |
| `scripts/player.gd` | Movement and animation |
| `scripts/title.gd`, `title_logo.gd` | Title screen, which the game starts with |
| `scripts/main.gd` | Mining, placing, travelling between maps, time |
| `scripts/hud.gd`, `lights.gd`, `target_marker.gd` | Hotbar and texts; light and daylight; mouse frame |
| `scripts/fullscreen.gd` | F4, for the title screen and the game |
| `tests/run_tests.gd` | The tests |
| `tools/` | Scripts for development, not part of the game |
| `export_presets.cfg` | How `Wildern.exe` is built |

To play the same world every time, set `World Seed` on the `Main` node.

## Art

The PNGs in `assets/` are placeholders drawn by `tools/make_placeholder_art.py`. To use
your own, save over a PNG with the same size and layout (the layouts are described in that
script), and do not run the script again. `player.png` has 32x32 frames: rows are down, up
and right; columns are idle x2, walk x4 and tool swing x3. Left is right, mirrored.
