# Inside the game

How to play, run, test and build it is in the [main README](../README.md).

## Code layout

| Path | What is in it |
| --- | --- |
| `catalog.py` | Objects, items and layers of the ground: the tables to edit when adding one |
| `map_data.py` | One level as plain data |
| `map_generator.py`, `noise.py` | Make the island and the caves from a seed |
| `world.py` | All levels of a world, and landing in a cave |
| `player.py` | Movement and collisions of the player and the mobs |
| `mobs.py` | Slimes, zombies, skeletons and arrows |
| `game.py` | The rules: mining, digging, placing, travelling between levels, time |
| `view.py`, `sprites.py`, `lights.py` | Draw a level, at a tilt or from straight above |
| `hud.py`, `title.py` | Hotbar and texts; title screen |
| `app.py` | Window, input, main loop and command-line options |
| `../tests/test_topdown.py` | The tests |

To play the same world every time: `python main.py --seed 7`.

## Art

The PNGs in `assets/` are placeholders drawn by `tools/make_placeholder_art.py`. To use your
own, save over a PNG with the same size and layout (the layouts are described in that
script), and do not run the script again. `player.png` has 32x32 frames: rows are down, up
and right; columns are idle x2, walk x4 and tool swing x3. Left is right, mirrored.

While digging, everything is seen from straight above. That uses the same pictures, cut down to
the part on top (`TOPS` in `sprites.py`). Only people have a sheet of their own for it,
such as `player_above.png`: one row, facing down, with the same columns as `player.png`.
