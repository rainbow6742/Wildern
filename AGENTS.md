# Working on Wildern

Wildern is a top-down survival game in `topdown/` (Python 3.12, Pygame 2.6.1). All work goes
there. `main.py` starts it.

`wildern/` holds the original side-view game. It is retired: do not extend, fix or release it.
It stays for now as the source for rules to bring over; see [`TODO.md`](TODO.md). It can still
be started with `python -m wildern`.

## Commands

```bash
make setup       # download what is needed into .venv, once
make run         # play; stays open until the window is closed
make test        # all tests of the game, a few seconds, no window
make build       # dist/Wildern, for the system it runs on
```

Run `make test` after every change in `topdown/`.

## How the game fits together

`App` (window, input) passes `Controls` to `Game` (rules), which works on the levels in
`World`. Each level is a `MapData`. `View` draws them again from the data in every frame, so
changing the data is enough to change the picture.

- `catalog.py`, `map_data.py`, `map_generator.py`, `world.py`, `player.py`, `mobs.py` and
  `game.py` do not import pygame. That keeps them testable, and saving will build on it.
- The same seed must give the same levels. In the generator use a seeded `random.Random`,
  never the functions of `random` itself.
- Level 0 is the island, and the caves below it go on without end. All levels have the same
  size, because a hole leads to the same cell one level down.
- Digging (`MapData.dug`) is about the ground, mining about what stands on it. Digging turns on
  the view from straight above (`Game.flat`); leaving the hole turns it off.
- Heights are in blocks above the untouched ground (`MapData.height()`), below zero in holes.
  Everything higher than `Player.z` is a wall to the player. Blocks are stacked in
  `MapData.above`, and blocks with room below them are in `MapData.bridges`, by the height of
  their bottom. Ask `floor()` and `stops()` where someone can be; change a level with `put()`,
  `take()` and `dig()`, which keep that in order.

### Adding an object or item

1. Add the picture to a sheet. Blocks are 16x28: a 16x16 top over a 16x12 front.
2. Add a row to `OBJECTS`, and to `ITEMS` if it can be carried. The order of `ITEMS` is the
   column order in `items.png` and the order of the hotbar keys.
3. To have it appear in the world, place it in `map_generator.py`.

The tests check the tables for mistakes.

## Art

Everything in `topdown/assets/` is a placeholder made by `tools/make_placeholder_art.py`.
Running that script overwrites all sheets, so do not run it once real art has been added.

## Checking your work

Tests do not show how things look. After a visual change, save a screenshot and look at it. For smaller change, just ask me to test, it's faster.
This works without a window:

```bash
SDL_VIDEODRIVER=dummy .venv/bin/python main.py --play --seed 7 --frames 60 --screenshot out.png
```

## Style

- Lines up to 100 characters, docstrings and comments that say why.
- `tools/` uses the standard library only.

## Builds and releases

Always let me test the app locally first before pushing or submitting a PR.

`.github/workflows/build.yml` tests every push, builds the exe on Windows and starts it there.
**A push to `main` also replaces the public "Latest build" download**, so `main` has to stay
playable; try bigger changes on a branch first.

PyInstaller cannot make a Windows exe on Linux, so `make build` in WSL only shows whether
packing works. Files that the game loads must be listed in `build.py`.

## What to work on

[`TODO.md`](TODO.md) lists the features to bring over from the side-view game, in order, with
the old numbers and where to find them. Tick off what is done there, and update the list of
missing features at the top of `README.md`. Do not delete the side-view game unless asked.
