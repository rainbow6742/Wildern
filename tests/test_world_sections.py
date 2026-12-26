"""Terrain: water, and joins where the world grows: python -m pytest tests/test_world_sections.py."""
import helpers  # noqa: F401  (sets up the import path)
import numpy as np

from wildern.blocks import BLOCK_ID, FLUID_TILES, WATER_TILES, block_ids
from wildern.settings import WORLD_D, WORLD_H
from wildern.world import World


def check_join(world, boundary):
    columns = slice(boundary - 6, boundary + 6)
    assert np.abs(np.diff(world.surface[columns], axis=0)).max() <= 1
    x, z = np.mgrid[columns, 0:WORLD_D]
    assert (world.tiles[x, world.surface[x, z], z] == BLOCK_ID["grass"]).all()
    assert (world.tiles[x, world.surface[x, z] + 1, z] == BLOCK_ID["dirt"]).all()
    assert not np.isin(world.tiles[columns], block_ids(*WATER_TILES)).any()


def test_new_sections_join_smoothly_and_keep_old_terrain():
    for seed in range(1, 13):
        world = World("Sections", seed=seed)
        world.spawn, world.default_spawn = [300, 20, 32], [300, 20, 32]
        world.leaf_decay[(6, 10, 4)] = 3.0

        before = world.tiles.copy()
        world.extend_to(900)
        assert (world.tiles[:600] == before).all()
        check_join(world, 600)

        before = world.tiles.copy()
        world.extend_left(300)
        assert (world.tiles[300:] == before).all()
        check_join(world, 300)
        assert world.spawn == world.default_spawn == [600, 20, 32]
        assert world.leaf_decay[(306, 10, 4)] == 3.0
        assert (world.width == len(world.tiles) == len(world.surface)
                == len(world.biomes) == 1200)


def test_terrain_is_three_dimensional():
    world = World("Depth", seed=3)
    assert world.tiles.shape == (600, WORLD_H, WORLD_D)
    middle = world.surface[:, 12:-12]
    assert (middle != middle[:, :1]).any()
    # The ground rises like valley walls at the front and back edge.
    assert world.surface[:, 0].mean() < middle.mean() - 5
    assert world.surface[:, -1].mean() < middle.mean() - 5


def test_lakes_stay_inside_their_banks():
    for seed in range(1, 13):
        world = World("Lakes", seed=seed)
        assert (world.tiles == BLOCK_ID["water"]).sum() > 500
        assert not world.awake["water"], seed


def test_a_hole_in_a_bank_lets_water_out():
    world = World("Flow", seed=1)
    helpers.flatten(world)
    world.set(300, 19, 32, "water")
    world.set(303, 20, 32, None)
    for _ in range(5):
        world.update_water()
    assert world.get(301, 19, 32) == world.get(300, 19, 33) == "flowing_water"
    assert world.get(303, 20, 32) == "flowing_water"
    for _ in range(40):
        world.update_water()
    assert not world.awake["water"]
    wet = np.isin(world.tiles, block_ids(*FLUID_TILES))
    assert wet[:, :19].sum() == 0 and wet[290:312, 19].sum() == wet[:, 19].sum()


def test_sand_falls_and_leaves_decay():
    world = World("Falling", seed=1)
    helpers.flatten(world)
    world.set(10, 15, 10, "sand")
    for _ in range(10):
        world.update_sand()
    assert world.get(10, 19, 10) == "sand" and world.get(10, 15, 10) is None

    world.set(20, 19, 20, "wood")
    world.set(21, 19, 20, "leaf")
    world.set(20, 19, 23, "leaf")
    world.update_leaf_decay(100)
    assert world.get(21, 19, 20) == "leaf"
    world.set(20, 19, 20, None)
    for _ in range(2):
        world.update_leaf_decay(100)
    assert world.get(21, 19, 20) is None and world.get(20, 19, 23) is None
