# Working on Wildern

Wildern is a top-down survival game in `godot/` (Godot 4.8, GDScript). All work goes there.

`wildern/` holds the original Python game. It is retired: do not extend, fix or release it.
It stays for now as the source for rules to bring over; see [`TODO.md`](TODO.md).

## Commands

```bash
make setup       # download Godot, once
make run         # play; stays open until the window is closed
make -j test     # all tests, a few seconds, no window
make test-maps   # only tables and map generation
make test-play   # only playing the main scene
make build       # dist/Wildern.exe, the same way GitHub builds it
```

Run `make -j test` after every change in `godot/`. Make imports new art and scripts first;
without make, run Godot with `--headless --path godot --import` before anything else, or new
`class_name`s are not found.

## How the game fits together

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
- Python, in `godot/tools/`: standard library only.
- Commit the `.import` and `.uid` files that Godot makes; `godot/.godot/` is ignored.

## Builds and releases

`.github/workflows/build.yml` tests and builds every push, and starts the exe on Windows.
**A push to `main` also replaces the public "Latest build" download**, so `main` has to stay
playable; try bigger changes on a branch first. The workflow only calls make, so a failure
can be repeated here with the same command.

- `godot/tests/` and `godot/tools/` are left out of the exe (`godot/export_presets.cfg`).
- For a new Godot version, change the version and checksums in `godot/tools/get_godot.py`,
  the names in the `Makefile`, and the version in the READMEs and this file.

## What to work on

[`TODO.md`](TODO.md) lists the features to bring over from the Python game, in order, with
the old numbers and where to find them. Tick off what is done there, and update the list of
missing features at the top of `README.md`. Do not delete the Python game unless asked.
