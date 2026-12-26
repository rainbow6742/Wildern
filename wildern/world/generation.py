"""Terrain generation: ground, water, caves, lava, ores, trees and biomes."""

import math
import random

import numpy as np

from wildern.blocks import BLOCK_ID, LAVA_TILES
from wildern.settings import WORLD_D, WORLD_H, WORLD_W
from wildern.utils import clamp

AIR = BLOCK_ID[None]
DEEPSLATE_LEVEL = 43
SECTION = 300  # lakes and biomes are laid out per section of this many columns
VALLEY_WALL = 8  # the ground rises towards the front and back edge of the world
BANK_WIDTH = 6  # how far from water the ground is levelled with it
ORE_VEINS = {"coal": 3600, "iron": 2300, "copper": 2300, "diamond": 560}  # per WORLD_W columns
VEIN_LENGTH = 4
TREE_SPACING = 7
TREE_CHANCE = 0.4


def _ball(radius):
    """Offsets of the blocks within a radius."""
    offsets = np.argwhere(np.ones((2 * radius + 1,) * 3)) - radius
    return offsets[(offsets ** 2).sum(axis=1) <= radius * radius + 1]


def _smooth_noise(rng, width, spacing):
    """Soft hills between -1 and 1 for every (x, z) column."""
    lattice = rng.uniform(-1, 1, (width // spacing + 2, WORLD_D // spacing + 2))

    def weights(length):
        position = np.arange(length) / spacing
        cell = position.astype(int)
        fraction = position - cell
        return cell, fraction * fraction * (3 - 2 * fraction)

    x, along_x = weights(width)
    z, along_z = weights(WORLD_D)
    along_x = along_x[:, None]
    near = lattice[x] * (1 - along_x) + lattice[x + 1] * along_x
    return near[:, z] * (1 - along_z) + near[:, z + 1] * along_z


class WorldGenerationMixin:
    def generate(self, width=None, left_edge=None, right_edge=None):
        """Fill the world with new terrain. For a section that joins existing terrain,
        left_edge or right_edge is the ground height of the column it will touch."""
        self.width = width or self.width
        self.water_flow = {}
        self.lava_flow = {}
        self.leaf_decay = {}
        rng = np.random.default_rng(self.seed)
        ground = self._ground_heights(rng, left_edge, right_edge)
        water, sandy = self._shape_water(rng, ground)
        self.surface = np.where(water > 0, water - 1, ground)
        self._fill_ground(ground, water, sandy)
        self._carve_caves(rng, ground)
        self._generate_lava(rng, ground)
        self._place_lava_vent(ground)
        self._generate_ores(rng)
        self._plant_trees(rng)
        self.tiles[:, WORLD_H - 1] = BLOCK_ID["bedrock"]
        self._generate_biomes()
        self._cover_with_snow()
        self.layout_version += 1
        self.reset_simulation()

    def _ground_heights(self, rng, left_edge, right_edge):
        profile = self._height_profile(left_edge if right_edge is None else right_edge)
        if right_edge is not None:
            profile = profile[::-1]
        smooth = np.convolve(np.pad(profile, 4, mode="edge"), np.full(9, 1 / 9), mode="valid")
        # Hills flatten out at both ends, so that neighbouring sections meet level.
        x = np.arange(self.width)
        flatten = np.clip((np.minimum(x, x[::-1]) - 6) / 24, 0, 1)
        hills = _smooth_noise(rng, self.width, 12) * 3.5 * flatten[:, None]
        z = np.arange(WORLD_D)
        wall = np.clip(VALLEY_WALL - np.minimum(z, z[::-1]), 0, None)
        return np.rint(smooth[:, None] - hills - wall).astype(int)

    def _height_profile(self, edge=None):
        """Ground heights along x, starting level with `edge` if given."""
        rng = random.Random(self.seed)
        profile = []
        h = 25 if edge is None else edge
        for x in range(self.width):
            h += rng.choice([-1, 0, 0, 0, 1])
            h += round(math.sin(x / 19) * 0.28 + math.sin(x / 53) * 0.2)
            h = clamp(h, 18, 33)
            previous = profile[-1] if profile else edge
            if previous is not None:
                h = clamp(h, previous - 1, previous + 1)
            profile.append(h)
        return np.array(profile)

    def _shape_water(self, rng, ground):
        """Dig lakes and rivers into the ground heights. Returns the water level per column
        (0 where dry) and where the ground is sandy."""
        water = np.zeros_like(ground)
        sandy = np.zeros(ground.shape, bool)
        taken = np.zeros(ground.shape, bool)
        for start in range(0, self.width - 200, 600):
            self._dig_basin(self._river_circles(rng, start), 2, ground, water, sandy, taken)
        for start in range(0, self.width, SECTION):
            for offset in (50, 150, 250):
                center = start + offset + rng.integers(-18, 19)
                if center + 20 >= self.width:
                    continue
                for _attempt in range(6):  # until there is room next to other water
                    circles = self._lake_circles(rng, center)
                    if self._dig_basin(circles, 4, ground, water, sandy, taken):
                        break
        return water, sandy

    def _river_circles(self, rng, start):
        first = start + 80 + rng.integers(0, 41)
        side = rng.choice((WORLD_D // 4, WORLD_D * 3 // 4))
        phase = rng.uniform(0, 6)
        return [(x, side + 3 * math.sin(x / 11 + phase), 2)
                for x in range(first, first + rng.integers(55, 91), 2)]

    def _lake_circles(self, rng, center):
        z = rng.integers(20, WORLD_D - 19)
        return [(center + rng.integers(-4, 5), z + rng.integers(-4, 5), rng.integers(4, 7))
                for _ in range(3)]

    def _dig_basin(self, circles, depth, ground, water, sandy, taken):
        """Dig one body of water made of (x, z, radius) circles, with banks that slope up
        from the water so that it is contained and easy to climb out of."""
        x, z = np.ogrid[:self.width, :WORLD_D]
        gap = np.min([np.hypot(x - cx, z - cz) - radius for cx, cz, radius in circles], axis=0)
        zone = gap < BANK_WIDTH
        if (taken & zone).any():
            return False
        taken |= zone
        wet = gap <= 0
        level = int(np.percentile(ground[wet], 70)) + 1
        slope = np.ceil(gap).astype(int) - 1
        ground[:] = np.where(zone, np.clip(ground, level - slope, level + slope), ground)
        ground[wet] = level + depth + np.minimum(3, -gap[wet] / 2).astype(int)
        water[wet] = level
        sandy |= gap <= 2
        return True

    def _fill_ground(self, ground, water, sandy):
        y = np.arange(WORLD_H)[None, :, None]
        ground, water, sandy = (grid[:, None, :] for grid in (ground, water, sandy))
        self.tiles = np.select(
            [(water > 0) & (y >= water) & (y < ground), y < ground,
             (y == ground) & sandy, y == ground, y < ground + 5, y >= DEEPSLATE_LEVEL],
            [BLOCK_ID[block] for block in
             ("water", None, "sand", "grass", "dirt", "deepslate")],
            BLOCK_ID["stone"],
        ).astype(np.uint8)

    def _carve_caves(self, rng, ground):
        """Winding tunnels that stay below the surface."""
        count, steps = self.width // 2, 60
        start = rng.integers((2, 30, 2), (self.width - 2, WORLD_H - 7, WORLD_D - 2), (count, 3))
        path = start[:, None] + np.cumsum(rng.integers(-1, 2, (count, steps, 3)), axis=1)
        length = rng.integers(20, steps + 1, (count, 1))
        in_use = np.arange(steps)[None] < length
        radius = rng.choice((1, 1, 2), (count, steps))
        for size in (1, 2):
            centers = path[in_use & (radius == size)]
            x, y, z = (centers[:, None] + _ball(size)[None]).reshape(-1, 3).T
            inside = ((x > 0) & (x < self.width - 1) & (z >= 0) & (z < WORLD_D)
                      & (y < WORLD_H - 2))
            x, y, z = x[inside], y[inside], z[inside]
            deep = y > ground[x, z] + 6
            self.tiles[x[deep], y[deep], z[deep]] = AIR

    def _generate_lava(self, rng, ground):
        for _ in range(max(12, self.width // 12)):
            center = (int(rng.integers(8, self.width - 8)),
                      int(rng.integers(DEEPSLATE_LEVEL, WORLD_H - 6)),
                      int(rng.integers(8, WORLD_D - 8)))
            radii = (int(rng.integers(3, 7)), int(rng.integers(2, 4)), int(rng.integers(3, 7)))
            self._dig_lava_pool(ground, center, radii, cover=12)

    def _dig_lava_pool(self, ground, center, radii, cover):
        """An ellipsoid with lava in its lower half and air above."""
        low = [c - r for c, r in zip(center, radii)]
        x, y, z = np.ogrid[tuple(slice(c - r, c + r + 1) for c, r in zip(center, radii))]
        inside = sum(((axis - c) / r) ** 2 for axis, c, r in zip((x, y, z), center, radii)) <= 1
        area = tuple(slice(a, a + size) for a, size in zip(low, inside.shape))
        inside = inside & (y > ground[area[0], area[2]][:, None, :] + cover) & (y < WORLD_H - 1)
        contents = np.where(y >= center[1], BLOCK_ID["lava"], AIR)
        self.tiles[area] = np.where(inside, contents, self.tiles[area])

    def _place_lava_vent(self, ground):
        """Every world has lava underground near its center."""
        x, z = self.width // 2, WORLD_D // 2
        y = min(WORLD_H - 8, max(36, int(ground[x, z]) + 11))
        if len(self.cells_near((x, y, z), (5, 3, 5), LAVA_TILES)) < 8:
            self._dig_lava_pool(ground, (x, y, z), (5, 3, 5), cover=8)

    def _generate_ores(self, rng):
        rock = (BLOCK_ID["stone"], BLOCK_ID["deepslate"])
        for ore, veins in ORE_VEINS.items():
            count = veins * self.width // WORLD_W
            top = 48 if ore == "diamond" else 32
            start = rng.integers((0, top, 0), (self.width, WORLD_H - 2, WORLD_D), (count, 3))
            walk = np.cumsum(rng.integers(-1, 2, (count, VEIN_LENGTH, 3)), axis=1)
            cells = np.clip((start[:, None] + walk).reshape(-1, 3), (0, top, 0),
                            (self.width - 1, WORLD_H - 2, WORLD_D - 1))
            x, y, z = cells.T
            is_rock = np.isin(self.tiles[x, y, z], rock)
            self.tiles[x[is_rock], y[is_rock], z[is_rock]] = BLOCK_ID[ore]

    def _plant_trees(self, rng):
        for x in range(4, self.width - 8, TREE_SPACING):
            for z in range(3, WORLD_D - 7, TREE_SPACING):
                tx, tz = x + int(rng.integers(0, 4)), z + int(rng.integers(0, 4))
                height = int(rng.integers(4, 7))
                if rng.random() < TREE_CHANCE:
                    self._plant_tree(tx, tz, height)

    def _plant_tree(self, tx, tz, height):
        ground_y = int(self.surface[tx, tz])
        top = ground_y - height
        if (top < 2 or self.tiles[tx, ground_y, tz] != BLOCK_ID["grass"]
                or (self.tiles[tx, top:ground_y, tz] != AIR).any()):
            return
        crown = (slice(tx - 2, tx + 3), slice(top - 2, top + 3), slice(tz - 2, tz + 3))
        x, y, z = np.ogrid[-2:3, -2:3, -2:3]
        leaves = (np.abs(x) + np.abs(y) + np.abs(z) < 5) & (self.tiles[crown] == AIR)
        self.tiles[crown] = np.where(leaves, BLOCK_ID["leaf"], self.tiles[crown])
        self.tiles[tx, top:ground_y, tz] = BLOCK_ID["wood"]

    def _generate_biomes(self):
        """One snowy stretch per section, kept clear of the section edges so that
        the spawn point and the seams between sections are always plains."""
        self.biomes = ["plains"] * self.width
        for segment in range((self.width + SECTION - 1) // SECTION):
            rng = random.Random(self.seed + 640007 + segment * 104729)
            length = rng.randint(70, 120)
            start = segment * SECTION + rng.randint(40, 260 - length)
            for x in range(start, min(self.width, start + length)):
                self.biomes[x] = "snow"

    def _cover_with_snow(self):
        snowy = (np.array(self.biomes) == "snow")[:, None, None]
        water = self.tiles == BLOCK_ID["water"]
        water_top = water.copy()
        water_top[:, 1:] &= ~water[:, :-1]
        self.tiles[snowy & (self.tiles == BLOCK_ID["grass"])] = BLOCK_ID["snow"]
        self.tiles[snowy & water_top] = BLOCK_ID["ice"]
