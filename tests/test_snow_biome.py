"""Snow biome: python -m pytest tests/test_snow_biome.py."""
import math

import numpy as np
import pygame
import pytest
from helpers import GROUND, X, Z, flat_game, flatten, hold, new_game

from wildern.blocks import BLOCK_ID, ITEM_DESCRIPTIONS, ITEM_SLOT_LABELS, ITEMS, block_ids
from wildern.render.boxes import CENTER, COLOR
from wildern.render.camera import Camera
from wildern.render.sky import RAIN, SNOW, precipitation_boxes
from wildern.settings import TILE
from wildern.world import World


def check_ground(world):
    assert len(world.biomes) == len(world.tiles) == world.width
    snowy = np.array(world.biomes) == "snow"
    assert not np.isin(world.tiles[snowy], block_ids("grass")).any()
    assert not np.isin(world.tiles[~snowy], block_ids("snow", "ice")).any()
    seen = {block for block in ("snow", "ice") if (world.tiles == BLOCK_ID[block]).any()}
    # No open water: it is below ice wherever it is snowy.
    water = world.tiles[snowy] == BLOCK_ID["water"]
    assert not (water[:, 1:] & (world.tiles[snowy][:, :-1] == BLOCK_ID[None])).any()
    return seen


def test_generation_and_extension():
    seen = set()
    for seed in range(1, 15):
        world = World("Snow", seed=seed)
        seen |= check_ground(world)
        assert "snow" in world.biomes[:300] and "snow" in world.biomes[300:]
        assert not world.is_snowy(world.width // 2)
    assert {"snow", "ice"} <= seen
    before = world.biomes[:]
    again = World("Snow", seed=seed)
    assert again.biomes == before and (again.tiles == world.tiles).all()
    world.extend_to(900)
    assert world.biomes[:600] == before and "snow" in world.biomes[600:]
    before = world.biomes[:]
    world.extend_left(300)
    assert world.biomes[300:] == before and "snow" in world.biomes[:300]
    check_ground(world)


def test_snows_only_when_raining():
    world = World("Snow", seed=12345)
    flatten(world)
    snowy = world.biomes.index("snow") + 25

    def colors(tx, weather, time):
        world.weather = weather
        camera = Camera((tx + 0.5) * TILE, (GROUND - 2) * TILE, Z * TILE)
        boxes = precipitation_boxes(world, time, camera)
        assert (boxes[:, CENTER][:, 1] > -GROUND).all()  # nothing falls into the ground
        return {tuple(int(round(float(c) * 255)) for c in color) for color in boxes[:, COLOR]}

    for time in (0, 3.7, 100.2):
        for tx in (snowy, 300):
            assert colors(tx, "clear", time) == set()
        for weather in ("rain", "thunderstorm"):
            assert colors(snowy, weather, time) == {SNOW}
            assert colors(300, weather, time) == {RAIN}


def test_mining_and_placing_snow_and_ice():
    game = new_game()
    cell = (game.world.biomes.index("snow") + 5, 5, Z)
    for block in ("snow", "ice"):
        game.world.set(*cell, block)
        game.break_block(cell)
        assert game.world.get(*cell) is None
        assert game.player.inventory[block] == 1
        game.player.selected = block
        game.place_block(cell)
        assert game.world.get(*cell) == block
        assert game.player.inventory[block] == 0


def test_inventory_shows_every_item():
    game = new_game()
    assert set(ITEMS) == set(ITEM_SLOT_LABELS) == set(ITEM_DESCRIPTIONS)
    rows = -(-len(ITEMS) // 6)
    assert 145 + rows * 56 - 4 <= 422  # the slots end above the details panel
    game.inventory_open = True
    game.draw_world()


def test_sliding_on_ice():
    for block, slides in (("snow", False), ("ice", True)):
        game = flat_game(block)
        player = game.player
        player.yaw = 0.7
        assert player.on_ice == slides

        def speed():
            return math.hypot(player.vx, player.vz)

        full_speed = 210 * player.character["speed"]
        hold(game, pygame.K_w)
        if slides:
            assert 0 < speed() < full_speed / 10
        else:
            assert speed() == pytest.approx(full_speed)
        hold(game, pygame.K_w, frames=90)
        assert speed() == pytest.approx(full_speed)
        released_at = player.x, player.z
        hold(game, frames=120)
        assert speed() == pytest.approx(0, abs=1e-6)
        distance = math.dist(released_at, (player.x, player.z)) / TILE
        assert 2 < distance < 5 if slides else distance == 0, distance

    # A jump keeps the slide going, and landing on other ground stops it.
    hold(game, pygame.K_w, frames=90)
    hold(game, pygame.K_SPACE)
    hold(game, frames=5)
    assert speed() > 100 and not player.on_ground
    flatten(game.world, "snow")
    hold(game, frames=60)
    assert speed() == 0 and not player.on_ice and player.on_ground
    assert abs(player.x / TILE - X) < 60
