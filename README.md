# Wildern

A 2D survival game seen from above: explore an island, chop trees, mine, build, and dig for
ore in the caves, by day and by night. Every spot can be dug for ever: below each cave is
another one.

It is an early version. Crafting, saving, health, mobs, weather and music are still to come.

## Download

Windows: https://github.com/rainbow6742/Wildern/releases/download/latest/Wildern.exe

It is a single file, with nothing to install. It is rebuilt with every change, so download
it again to update.

## Controls

| Key | Action |
| --- | --- |
| WASD or arrows | Move |
| Left mouse (hold) | Chop, mine, or dig up the ground |
| Right mouse | Place the selected item |
| 1-9 or mouse wheel | Select an item |
| E | Enter the cave, or climb a ladder |
| F4 | Fullscreen |

You start with planks and torches to build with.

Digging turns the picture into a flat map, on which darker squares are deeper. Dig through all
four layers of a spot and you fall into the cave below, where the picture is at a tilt again.
There is a ladder back up wherever you land.

## Development

The game is made with Python and [Pygame](https://www.pygame.org/), and lives in
[`topdown/`](topdown/README.md). On Linux or WSL, with make and either
[uv](https://docs.astral.sh/uv/) or Python 3.12:

```bash
make setup      # download what it needs into .venv
make run        # play
make test       # run the tests
make build      # build an executable for this system in dist/
```

On Windows, with Python 3.12 (`pygame` 2.6.1 has no package for 3.14):

```bash
python -m pip install -r requirements-dev.txt
python main.py
python build.py   # dist/Wildern.exe
```

- [`topdown/README.md`](topdown/README.md): code layout, and how to replace the placeholder art
- [`TODO.md`](TODO.md): what is planned, in order
- [`AGENTS.md`](AGENTS.md): conventions and pitfalls, for AI agents and people

Every push is tested and built by GitHub Actions, and a push to `main` also replaces the
download above.

The original side-view game is in [`wildern/`](wildern/README.md). It is
retired and will be removed.
