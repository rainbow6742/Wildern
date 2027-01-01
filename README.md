# Wildern

A 2D survival game seen from above: explore an island, chop trees, mine, build, and dig for
ore in the caves, by day and by night. Every spot can be dug for ever: below each cave is
another one.

It is an early version. Crafting, saving, hunger, more mobs, weather and music are still to come.

## Download

Windows: https://github.com/rainbow6742/Wildern/releases/download/latest/Wildern.exe

It is a single file, with nothing to install. It is rebuilt with every change, so download
it again to update.

## Controls

| Key | Action |
| --- | --- |
| WASD or arrows | Move |
| Space | Jump; in water: swim up |
| F, or left mouse on a mob | Hit |
| R | Eat a vegetable |
| Left mouse (hold) | Chop, mine, or dig up the ground |
| Right mouse | Place the selected item, also on top of blocks |
| 1-9, 0 or mouse wheel | Select an item |
| E | Enter the cave, or climb a ladder |
| F4 | Fullscreen |

You start with planks and torches to build with.

While you dig, you look at the world from straight above, flat like a map; darker ground is
deeper. Dig through all four layers of a spot and you fall into the cave below, where the picture is at a tilt again.
There is a ladder back up wherever you land.

You jump one and a half blocks high: onto a block, out of a hole of one layer, or over a hole.
Blocks can be stacked up to six high. Standing on a block, right-click next to it to build on at
the same height: a bridge, also over water. Two blocks of room are enough to walk under it. To
get out of a deeper hole, dig yourself steps, or jump and place a block below you. You can also
mine the sides: hold the left mouse button on one to open it up as deep as you stand, and walk
in.

You have 100 health, which slowly comes back. Falling more than three blocks hurts, and a jump
off the highest stack is deadly. If you die, you wake up where you started, without your items.

Hold Space in the water to stay afloat, or you sink. Under water your breath lasts 15 seconds.

Slimes hop about by day. At night zombies come after you and skeletons shoot arrows; blocks stop
both. They are gone in the morning.

Plant lettuce and tomato seeds on grass or dirt. They are ripe after two minutes, and give
vegetables, which heal, and new seeds. Digging up wild flowers and tufts of grass gives seeds too.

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
