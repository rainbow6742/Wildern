"""Headless snow biome tests: python tests/test_snow_biome.py."""
import json
import os
import random
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pygame

from wildern import paths
from wildern.blocks import ITEMS, ITEM_DESCRIPTIONS, ITEM_SLOT_LABELS
from wildern.game import Game
from wildern.settings import HEIGHT, TILE, WORLD_H
from wildern.world import World

SNOW = (244, 249, 255)
RAIN = (148, 192, 224)


def game():
    random.seed(57)
    g = Game()
    g.difficulty = "Peaceful"
    g.hunger = False
    g.world_seed_text = "12345"
    g.start_world()
    return g


def check_ground(world):
    assert len(world.biomes) == len(world.tiles) == world.width
    seen = set()
    for x, column in enumerate(world.tiles):
        if world.is_snowy(x):
            top = next(tile for tile in column if tile not in (None, "wood", "leaf"))
            assert top not in ("grass", "water"), (x, top)
            seen.add(top)
        else:
            assert "snow" not in column and "ice" not in column, x
    return seen


def test_generation_and_extension():
    seen = set()
    for seed in range(1, 40):
        world = World("Snow", seed=seed)
        seen |= check_ground(world)
        assert "snow" in world.biomes[:300] and "snow" in world.biomes[300:]
        assert not world.is_snowy(world.width // 2)
    assert {"snow", "ice"} <= seen
    before = world.biomes[:]
    assert World("Snow", seed=seed).biomes == before
    world.extend_to(900)
    assert world.biomes[:600] == before and "snow" in world.biomes[600:]
    check_ground(world)
    before = world.biomes[:]
    world.extend_left(300)
    assert world.biomes[300:] == before and "snow" in world.biomes[:300]
    check_ground(world)


def test_save_and_old_saves():
    world = World("Snow", seed=5)
    world.extend_left(300)
    with tempfile.TemporaryDirectory() as directory:
        with patch.object(paths, "SAVE_DIR", Path(directory)):
            path = world.save()
            assert World.load(path).biomes == world.biomes
            data = json.loads(path.read_text())
            del data["biomes"]
            path.write_text(json.dumps(data))
            old = World.load(path)
            assert old.biomes == ["plains"] * 900
            old.extend_to(1200)
            assert "snow" in old.biomes[900:]


def test_snows_only_when_raining():
    g = game()
    snowy = g.world.biomes.index("snow")

    def colours(tx, weather):
        g.world.weather = weather
        g.world.tiles[tx] = [None] * 10 + ["stone"] * (WORLD_H - 10)
        g.camera_x, g.camera_y = tx * TILE, 0
        g.screen.fill((0, 0, 0))
        g.draw_weather()
        below = {g.screen.get_at((x, y))[:3] for x in range(TILE)
                 for y in range(320, HEIGHT)}
        assert SNOW not in below and RAIN not in below
        return {g.screen.get_at((x, y))[:3] for x in range(TILE) for y in range(320)}

    for tick in (0, 3.7, 100.2):
        g.world_tick = tick
        for tx in (snowy + 5, 300):
            seen = colours(tx, "clear")
            assert SNOW not in seen and RAIN not in seen
        for weather in ("rain", "thunderstorm"):
            seen = colours(snowy + 5, weather)
            assert SNOW in seen and RAIN not in seen
            seen = colours(300, weather)
            assert RAIN in seen and SNOW not in seen


def test_mining_and_placing_snow_and_ice():
    g = game()
    tx, ty = g.world.biomes.index("snow") + 5, 20
    center = (tx * TILE + 16, ty * TILE + 16)
    for block in ("snow", "ice"):
        g.world.tiles[tx] = [None] * ty + [block] + ["dirt"] * (WORLD_H - ty - 1)
        g.player.x = tx * TILE + 16
        g.player.y = ty * TILE - g.player.h
        g.mine_or_place(center, False)
        assert g.world.get(tx, ty) is None
        assert g.player.inventory[block] == 1
        g.player.selected = block
        g.mine_or_place(center, True)
        assert g.world.get(tx, ty) == block
        assert g.player.inventory[block] == 0


def test_inventory_shows_every_item():
    g = game()
    assert set(ITEMS) == set(ITEM_SLOT_LABELS) == set(ITEM_DESCRIPTIONS)
    rows = -(-len(ITEMS) // 6)
    assert 145 + rows * 56 - 4 <= 422  # the slots end above the details panel
    g.inventory_open = True
    g.draw_world()


def test_sliding_on_ice():
    def world_of(block):
        g = game()
        for tx in range(250, 350):
            g.world.tiles[tx] = [None] * 20 + [block] + ["stone"] * (WORLD_H - 21)
        g.player.x, g.player.y = 300 * TILE, 20 * TILE - g.player.h
        g.player.vx = g.player.vy = 0
        return g

    def step(g, *keys, frames=1):
        pressed = {key: True for key in keys}
        for _ in range(frames):
            g.player.update(g.world, defaultdict(bool, pressed), 1 / 60, "")

    for block, slides in (("snow", False), ("ice", True)):
        g = world_of(block)
        step(g, frames=5)
        assert g.player.on_ice == slides
        full_speed = 210 * g.player.character["speed"]
        step(g, pygame.K_d)
        assert (0 < g.player.vx < full_speed / 10) if slides else g.player.vx == full_speed
        step(g, pygame.K_d, frames=90)
        assert abs(g.player.vx - full_speed) < 0.01
        released_at = g.player.x
        step(g, frames=120)
        assert g.player.vx == 0
        distance = (g.player.x - released_at) / TILE
        assert 2 < distance < 5 if slides else distance == 0, distance

    # A jump keeps the slide going, and landing on other ground stops it.
    step(g, pygame.K_d, frames=90)
    step(g, pygame.K_SPACE)
    step(g, frames=5)
    assert g.player.vx > 100 and not g.player.on_ground
    for tx in range(250, 350):
        g.world.tiles[tx][20] = "snow"
    step(g, frames=60)
    assert g.player.vx == 0 and not g.player.on_ice


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(name, "PASS")
    pygame.quit()
