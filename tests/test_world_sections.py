"""Terrain joins where the world grows: python tests/test_world_sections.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wildern.blocks import WATER_TILES
from wildern.settings import WORLD_H
from wildern.world import World


def check_join(world, boundary):
    columns = range(boundary - 18, boundary + 18)
    for x in columns:
        assert abs(world.surface[x] - world.surface[x + 1]) <= 1, x
        ground = world.surface[x]
        assert world.get(x, ground) == "grass", x
        assert world.get(x, ground + 1) == "dirt", x
        for y in range(WORLD_H):
            tile = world.get(x, y)
            assert tile not in WATER_TILES, (x, y)
            if tile == "leaf":
                assert world._has_leaf_support(x, y), (x, y)
            if tile == "wood":
                assert world.get(x, y + 1) in ("wood", "grass"), (x, y)


def test_new_sections_join_smoothly_and_keep_old_terrain():
    for seed in range(1, 31):
        world = World("Sections", seed=seed)
        world.spawn, world.default_spawn = [300, 20], [300, 20]
        world.backgrounds[(5, 40)] = "cave"
        world.leaf_decay[(6, 10)] = 3.0

        before = [column[:] for column in world.tiles]
        world.extend_to(900)
        assert world.tiles[:600] == before
        check_join(world, 600)

        before = [column[:] for column in world.tiles]
        world.extend_left(300)
        assert world.tiles[300:] == before
        check_join(world, 300)
        assert world.spawn == world.default_spawn == [600, 20]
        assert world.backgrounds[(305, 40)] == "cave"
        assert world.leaf_decay[(306, 10)] == 3.0

        world.extend_to(1500)
        check_join(world, 1200)
        assert (world.width == len(world.tiles) == len(world.surface)
                == len(world.biomes) == 1500)


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(name, "PASS")
