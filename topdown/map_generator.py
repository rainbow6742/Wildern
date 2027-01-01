"""Makes the levels. The same seed always gives the same levels."""
import math
import random

from topdown.map_data import SIDES, MapData
from topdown.noise import Noise

# Every level has the same size: a hole leads to the same cell one level down.
SIZE = (96, 96)


def island(seed):
    level = MapData(SIZE)
    rng = random.Random(seed)
    height, forest, rocks = Noise(seed, 0.045), Noise(seed + 1, 0.09), Noise(seed + 2, 0.13)
    center = level.spawn = (SIZE[0] // 2, SIZE[1] // 2)
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            cell = (x, y)
            # Sinks into the sea towards the edges, and is always dry land in the middle.
            away = math.dist(cell, center) / (SIZE[0] * 0.5)
            # No hill is high enough to reach the edge of the map.
            hill = min(height.at(x, y), 0.6)
            land = 1.0 if away < 0.12 else hill + 0.42 - away ** 3 * 1.1
            level.ground[cell] = "water" if land < 0 else "sand" if land < 0.09 else "grass"
            if level.ground[cell] != "grass" or away < 0.08:
                continue
            if rocks.at(x, y) > 0.34:
                level.objects[cell] = "stone"
            elif rng.random() < 0.03 + max(0.0, forest.at(x, y)) * 0.55:
                level.objects[cell] = "tree" if rng.random() < 0.6 else "tree_light"
            elif rng.random() < 0.12:
                level.decor[cell] = rng.randrange(4)
    _put_cave_mouth(level)
    return level


def cave(seed, depth, entrance=None):
    """The cave at a depth, counted from 1. At the entrance there is a ladder up, with some
    room around it; without one, the player can only fall in."""
    level = MapData(SIZE)
    level.has_sky = False
    # Spread out, so that no two levels of a world share their noise.
    seed = seed * 1000 + depth * 10
    rng = random.Random(seed)
    hollow, ore = Noise(seed + 3, 0.1), Noise(seed + 4, 0.28)
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            cell = (x, y)
            level.ground[cell] = "cave"
            if x in (0, SIZE[0] - 1) or y in (0, SIZE[1] - 1):
                level.objects[cell] = "bedrock"
            elif entrance and math.dist(cell, entrance) < 3.5:
                continue
            elif hollow.at(x, y) < 0.08:
                level.objects[cell] = "stone"
                if ore.at(x, y) > 0.18:
                    # Better ores lie deeper, and further from the middle.
                    far = math.dist(cell, (SIZE[0] / 2, SIZE[1] / 2)) / SIZE[0]
                    roll = rng.random() + far * 0.5 + (depth - 1) * 0.1
                    level.objects[cell] = ("coal" if roll < 0.65 else
                                           "copper" if roll < 1.0 else "iron")
    if entrance:
        level.objects[entrance] = "ladder"
        level.spawn = level.free_cell_near(entrance)
    return level


def reachable(level):
    """Cells the player can get to from the spawn, nearest first, mining things on the way."""
    seen, queue = {level.spawn}, [level.spawn]
    for cell in queue:  # Grows while it is being gone through
        for x, y in SIDES:
            side = (cell[0] + x, cell[1] + y)
            if side not in seen and level.is_passable(side):
                seen.add(side)
                queue.append(side)
    return queue


def _put_cave_mouth(level):
    """Puts the cave mouth a short walk from the spawn, with the ground around it cleared."""
    for cell in reachable(level):
        around = [(cell[0] + x, cell[1] + y) for y in range(-3, 3) for x in range(-2, 3)]
        if math.dist(cell, level.spawn) < 9 or any(
                level.ground.get(near, "water") == "water" for near in around):
            continue
        for near in around:
            level.objects.pop(near, None)
            level.decor.pop(near, None)
        level.objects[cell] = "cave_mouth"
        return
    raise ValueError("No room for a cave mouth on this island")
