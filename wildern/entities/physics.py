"""Boxes, collisions with blocks, and rays: shared by the player, the mobs and mining.

Positions are in pixels (TILE per block) with y pointing down, like the world's blocks.
"""

import math
from typing import NamedTuple

from wildern.blocks import FLUID_TILES, SOLID_TILES
from wildern.settings import TILE

AXES = ("x", "y", "z")


class Box(NamedTuple):
    low: tuple
    high: tuple

    @classmethod
    def around(cls, x, top, z, width, height):
        half = width / 2
        return cls((x - half, top, z - half), (x + half, top + height, z + half))

    @classmethod
    def of_cell(cls, tx, ty, tz):
        return cls((tx * TILE, ty * TILE, tz * TILE),
                   ((tx + 1) * TILE, (ty + 1) * TILE, (tz + 1) * TILE))

    def grown(self, amount):
        return Box(tuple(v - amount for v in self.low), tuple(v + amount for v in self.high))

    def overlaps(self, other):
        return all(a < d and c < b for a, b, c, d in
                   zip(self.low, self.high, other.low, other.high))

    def distance_to(self, point):
        return math.dist(point, [max(low, min(value, high)) for low, value, high in
                                 zip(self.low, point, self.high)])

    def cells(self):
        """The blocks this box reaches into."""
        ranges = [range(math.floor(low / TILE), math.ceil(high / TILE))
                  for low, high in zip(self.low, self.high)]
        return [(x, y, z) for y in ranges[1] for x in ranges[0] for z in ranges[2]]


class RayHit(NamedTuple):
    cell: tuple
    face: tuple  # points from the block back to where the ray came from
    distance: float


def solid_cells(box, world):
    return [cell for cell in box.cells() if world.get(*cell) in SOLID_TILES]


def touches(box, world, tiles):
    return any(world.get(*cell) in tiles for cell in box.cells())


def move_axis(body, world, axis, distance):
    """Move a body along one axis up to the first solid block. Returns whether it hit one."""
    index = AXES.index(axis)
    setattr(body, axis, getattr(body, axis) + distance)
    box = body.box()
    hits = solid_cells(box, world)
    if not hits or not distance:
        return False
    if distance > 0:
        correction = min(cell[index] for cell in hits) * TILE - box.high[index]
    else:
        correction = (max(cell[index] for cell in hits) + 1) * TILE - box.low[index]
    # Rounding away the last digits keeps a body that rests on a block from sinking in.
    setattr(body, axis, round(getattr(body, axis) + correction, 6))
    return True


def lift_out_of_blocks(body, world):
    """Put a body that ended up inside blocks (fallen sand, a changed world) on top of them."""
    while hits := solid_cells(body.box(), world):
        body.y -= body.box().high[1] - min(cell[1] for cell in hits) * TILE


def cast_ray(world, origin, direction, reach):
    """The first block a ray meets within reach, looking through fluids, or None."""
    cell = [math.floor(value / TILE) for value in origin]
    step = [1 if d > 0 else -1 for d in direction]
    delta = [abs(TILE / d) if d else math.inf for d in direction]
    border = [
        ((cell[i] + (step[i] > 0)) * TILE - origin[i]) / direction[i] if direction[i]
        else math.inf for i in range(3)
    ]
    face, distance = (0, 0, 0), 0.0
    while distance <= reach:
        tile = world.get(*cell)
        if tile is not None and tile not in FLUID_TILES:
            return RayHit(tuple(cell), face, distance)
        axis = border.index(min(border))
        distance = border[axis]
        border[axis] += delta[axis]
        cell[axis] += step[axis]
        face = tuple(-step[axis] if i == axis else 0 for i in range(3))
    return None


def ray_to_box(origin, direction, box):
    """How far along a ray a box is, or None if the ray misses it."""
    near, far = 0.0, math.inf
    for start, d, low, high in zip(origin, direction, box.low, box.high):
        if not d:
            if not low <= start <= high:
                return None
            continue
        first, second = sorted(((low - start) / d, (high - start) / d))
        near, far = max(near, first), min(far, second)
    return near if near <= far else None
