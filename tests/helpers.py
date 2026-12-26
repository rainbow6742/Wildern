"""Shared by the tests: headless start-up and simple worlds to test in."""
import os
import random
import sys
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wildern.blocks import BLOCK_ID
from wildern.game import Game
from wildern.settings import TILE

# A block in the middle of the flat ground made by flat_game
X, GROUND, Z = 300, 20, 32
STEP = 1 / 60


def new_game():
    random.seed(57)
    game = Game()
    game.difficulty = "Peaceful"
    game.hunger = False
    game.world_seed_text = "12345"
    game.start_world()
    game.world.weather = "clear"
    return game


def flatten(world, block="stone", ground=GROUND):
    """Turn a world into a plain with open sky above."""
    world.tiles[:, :ground] = BLOCK_ID[None]
    world.tiles[:, ground] = BLOCK_ID[block]
    world.tiles[:, ground + 1:] = BLOCK_ID["stone"]
    world.surface[:] = ground
    world.layout_version += 1
    world.reset_simulation()


def flat_game(block="stone"):
    """A game with the player standing still on a plain, looking along +x."""
    game = new_game()
    flatten(game.world, block)
    game.clear_mobs()
    game.player.stand_on(X, GROUND, Z)
    game.player.yaw = game.player.pitch = 0
    hold(game)
    return game


def hold(game, *keys, frames=1):
    """Let the player move for some frames with keys held down."""
    pressed = defaultdict(bool, {key: True for key in keys})
    for _ in range(frames):
        game.player.update(game.world, pressed, STEP)


def blocks_from(game, start):
    """How far the player is from an earlier (x, z), in blocks along x and z."""
    return (game.player.x - start[0]) / TILE, (game.player.z - start[1]) / TILE
