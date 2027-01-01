# Working on Wildern

Two separate games share this repository:

- `godot/`: the top-down remake (Godot 4.8, GDScript). **New work goes here.**
- `wildern/`, `main.py`, `tests/`: the original side-view game (Python, Pygame). Players
  still download it. Leave it alone unless the task is about it, but use it as the source
  for rules to bring over: recipes, tool tiers and armour in `wildern/blocks.py`, rates and
  timings in `wildern/settings.py`.

## Commands

```bash
make run         # play; stays open until the window is closed
make -j test     # all remake tests, a few seconds, no window
make test-maps   # only tables and map generation
make test-play   # only playing the main scene
```

Run `make -j test` after every change in `godot/`. Make imports new art and scripts first;
without make, run Godot with `--headless --path godot --import` before anything else, or new
`class_name`s are not found.

## How the remake fits together

`main.gd` owns the maps, inventory and time, and turns input into actions. Each map is a
`MapData` (plain data, no nodes) shown by a `WorldMap` (tile layers, lights).

- Change a map through `WorldMap.put()` and `remove()`. Writing to `MapData.objects`
  directly leaves the picture, collisions and lights behind.
- Keep nodes out of `MapData` and `MapGenerator`: that keeps them testable, and saving will
  build on it.
- The same seed must give the same maps. In the generator use the seeded
  `RandomNumberGenerator`, never the global `randf()`.
- Things that overlap by depth go in `WorldMap.sorted`, with their origin at the feet.
- The map that is not shown is outside the scene tree, so it does not run.
- Tile sets are built in `tiles.gd` from `catalog.gd`, not in the editor.

### Adding an object or item

1. Add the picture to a sheet. Blocks are 16x28: a 16x16 top over a 16x12 front.
2. Add a row to `Catalog.OBJECTS`, and to `Catalog.ITEMS` if it can be carried. The order of
   `ITEMS` is the column order in `items.png` and the order of the hotbar keys.
3. To have it appear in the world, place it in `map_generator.gd`.

`tests/run_tests.gd` checks the tables for mistakes.

## Art

Everything in `godot/assets/` is a placeholder made by `godot/tools/make_placeholder_art.py`.
Running that script overwrites all sheets, so do not run it once real art has been added.

## Checking your work

- Tests do not show how things look. After a visual change, run the game and look, or save
  a screenshot with `root.get_texture().get_image().save_png(...)` from a `SceneTree` script.
  Screenshots need a window; `--headless` draws nothing.
- Simulated mouse positions only work with `--headless`. In a window, Godot uses the real
  pointer.
- In WSL, `make run` starts the Windows version of Godot. Stopping make does not close it.
  For a run that ends by itself, add `--quit-after <frames>` to a direct Godot command.

## Style

- GDScript: typed, tabs, lines up to 100 characters, `##` doc comments that say why.
- Python: standard library only in `godot/tools/`.
- Commit the `.import` and `.uid` files that Godot makes; `godot/.godot/` is ignored.

## Releases

**Every push to `main` rebuilds `Wildern.exe` from the Python game and replaces the public
"Latest build" release** (`.github/workflows/build.yml`). The remake is not built or tested
in GitHub Actions yet.

## Python game

Install `requirements.txt` and pytest, then `python -m pytest tests`. `pygame` 2.6.1 has no
package for Python 3.14; use 3.12, as the release build does.

## Not in the remake yet

In the planned order: crafting and tool tiers, saving, health and hunger, mobs and combat,
weather, music, menus, a Windows build in GitHub Actions.
