# Wildern

A 2D survival game seen from above: explore an island, chop trees, mine, build, and dig for
ore in the cave, by day and by night.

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
| E | Enter or leave the cave |
| F4 | Fullscreen |

You start with planks and torches to build with.

## Development

The game is made with [Godot 4.8](https://godotengine.org/) and lives in
[`godot/`](godot/README.md). On Linux or WSL, with make and Python 3.11 or newer:

```bash
make setup      # download Godot, once
make run        # play
make edit       # open the project in the Godot editor
make -j test    # run the tests
make build      # build dist/Wildern.exe; the first time downloads over 1 GB
```

- [`godot/README.md`](godot/README.md): code layout, and how to replace the placeholder art
- [`TODO.md`](TODO.md): what is planned, in order
- [`AGENTS.md`](AGENTS.md): conventions and pitfalls, for AI agents and people

Every push is tested and built by GitHub Actions, and a push to `main` also replaces the
download above.

The original side-view game, made with Python, is in [`wildern/`](wildern/README.md). It is
retired and will be removed.
