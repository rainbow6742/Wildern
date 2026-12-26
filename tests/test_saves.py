"""Saving and loading, also of worlds from the flat 2D game: python -m pytest tests/test_saves.py."""
import json
from unittest.mock import patch

import pytest
from helpers import hold, new_game

from wildern import paths
from wildern.blocks import WATER_TILES
from wildern.entities.physics import solid_cells
from wildern.settings import TILE, WORLD_D, WORLD_H
from wildern.world import World

MIDDLE = WORLD_D // 2


@pytest.fixture(autouse=True)
def save_folder(tmp_path):
    with patch.object(paths, "SAVE_DIR", tmp_path):
        yield tmp_path


def test_everything_survives_a_save():
    world = World("Round trip", seed=5)
    world.extend_left(300)
    world.set(400, 10, 7, "torch")
    world.set(401, 10, 7, "flowing_water")
    world.water_flow[(401, 10, 7)] = (3, 2)
    world.spawn = [1, 2, 3]
    loaded = World.load(world.save())
    assert (loaded.tiles == world.tiles).all()
    assert (loaded.surface == world.surface).all()
    assert loaded.biomes == world.biomes and loaded.width == 900
    assert loaded.water_flow == {(401, 10, 7): (3, 2)}
    assert loaded.spawn == [1, 2, 3]


def test_player_survives_a_save():
    game = new_game()
    player = game.player
    player.x += 40
    player.z += 70
    player.yaw, player.pitch = 1.5, -0.5
    player.inventory["stone"] = 7
    player.hotbar[3] = "stone"
    game.selected_world_path = game.world.save(player)
    game.start_world(World.load(game.selected_world_path))
    restored = game.player
    assert restored is not player
    assert (restored.x, restored.y, restored.z) == (player.x, player.y, player.z)
    assert (restored.yaw, restored.pitch) == (1.5, -0.5)
    assert restored.inventory["stone"] == 7 and restored.hotbar[3] == "stone"


def flat_save(folder):
    """A small world as the 2D game saved it: ground at 25, a tree, a lake and a hut."""
    columns = [[None] * 25 + ["grass"] + ["dirt"] * 4 + ["stone"] * (WORLD_H - 31) + ["bedrock"]
               for _ in range(600)]
    columns[310][21:25] = ["wood"] * 4
    columns[311][21] = "leaf"
    columns[320][24] = "planks"
    columns[330][40] = "diamond"
    for x in range(340, 350):
        columns[x][25:30] = ["water"] * 5
    path = folder / "Old.json"
    path.write_text(json.dumps({
        "name": "Old", "difficulty": "Normal", "hunger": True, "seed": 9, "width": 600,
        "tiles": columns, "surface": [25] * 600, "backgrounds": [[5, 30, "cave"]],
        "water_flow": [[1, 2, 3, 4]], "leaf_decay": [[311, 21, 9.5]],
        "spawn": [320, 25], "default_spawn": [300, 25],
        "player": {"character": "Explorer", "x": 310 * TILE + 16, "y": 25 * TILE - 48,
                   "health": 80, "inventory": {"dirt": 3}, "hotbar": ["dirt"] + [""] * 8,
                   "selected": "dirt", "selected_slot": 0},
    }))
    return path


def test_flat_saves_get_depth(save_folder):
    world = World.load(flat_save(save_folder))
    assert world.tiles.shape == (600, WORLD_H, WORLD_D)
    for z in (0, MIDDLE, WORLD_D - 1):
        assert world.get(300, 25, z) == "grass" and world.get(345, 27, z) in WATER_TILES
    # Buildings and ores are not stretched into walls.
    assert world.get(320, 24, MIDDLE) == "planks" and world.get(320, 24, MIDDLE + 1) != "planks"
    assert world.get(330, 40, MIDDLE) == "diamond"
    assert world.get(310, 24, MIDDLE) == "wood"
    assert world.spawn == [320, 25, MIDDLE]
    assert world.biomes == ["plains"] * 600
    json.loads(world.save().read_text())  # can be saved again


def test_flat_saves_can_be_played(save_folder):
    game = new_game()
    game.selected_world_path = flat_save(save_folder)
    game.start_world(World.load(game.selected_world_path))
    assert game.player.character["name"] == "Explorer"
    assert game.player.health == 80 and game.player.inventory["dirt"] == 3
    # The save has the player in front of a tree, which is solid now.
    hold(game)
    assert not solid_cells(game.player.box(), game.world)
    game.draw_world()
