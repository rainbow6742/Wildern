"""The block world: its state, block access and growth at the edges.

Positions are (x, y, z) in blocks: x runs along the endless side of the world, y runs down
from the sky and z runs across its fixed depth.
"""

import random

import numpy as np

from wildern.blocks import BLOCK_ID, BLOCKS, SOLID_TILES, SURFACE_TILES, block_ids
from wildern.settings import DAY_CYCLE_LENGTH, WORLD_D, WORLD_H, WORLD_W
from wildern.world.generation import WorldGenerationMixin
from wildern.world.simulation import WorldSimulationMixin
from wildern.world.storage import WorldStorageMixin

IS_SOLID = np.isin(np.arange(len(BLOCKS)), block_ids(*SOLID_TILES))
SURFACE_IDS = block_ids(*SURFACE_TILES)


class World(WorldGenerationMixin, WorldSimulationMixin, WorldStorageMixin):
    def __init__(self, name, difficulty="Normal", hunger=True, seed=None,
                 keep_inventory=False, generate=True):
        self.name = name
        self.difficulty = difficulty
        self.hunger = hunger
        self.keep_inventory = keep_inventory
        self.seed = seed if seed is not None else random.randint(1, 999999)
        self.width = WORLD_W
        self.tiles = None  # block numbers, indexed [x, y, z]
        self.surface = None  # natural ground level, indexed [x, z]
        self.biomes = []  # one per x
        self.water_flow = {}
        self.lava_flow = {}
        self.leaf_decay = {}
        self.day_time = 0.0
        self.weather = "clear"
        self.spawn = None
        self.default_spawn = None
        self.player_data = None
        # For the renderer: columns with changed blocks, and a number that goes up when
        # everything moved or was replaced.
        self.changed_columns = set()
        self.layout_version = 0
        self.reset_simulation()
        if generate:
            self.generate()

    def roll_weather(self):
        roll = random.randrange(16)
        self.weather = "thunderstorm" if roll == 0 else "rain" if roll < 3 else "clear"

    def advance_time(self, dt):
        elapsed = self.day_time + dt
        for _ in range(int(elapsed // DAY_CYCLE_LENGTH)):
            self.roll_weather()
        self.day_time = elapsed % DAY_CYCLE_LENGTH

    def contains(self, tx, ty, tz):
        return 0 <= tx < self.width and 0 <= ty < WORLD_H and 0 <= tz < WORLD_D

    def is_underground(self, tx, ty, tz):
        """True below the world's natural ground level (caves, tunnels, mine shafts)."""
        return self.contains(tx, ty, tz) and bool(ty > self.surface[tx, tz])

    def sky_surface(self, tx, tz):
        """The first solid block below the sky, or WORLD_H if there is none."""
        solid = IS_SOLID[self.tiles[tx, :, tz]]
        return int(solid.argmax()) if solid.any() else WORLD_H

    def ground_level(self, tx, tz):
        """The highest grass, sand, snow or ice block of a column, or None."""
        ground = np.isin(self.tiles[tx, :, tz], SURFACE_IDS)
        return int(ground.argmax()) if ground.any() else None

    def find_spawn(self):
        """The open grass block closest to the middle of the world."""
        grass = self.tiles == BLOCK_ID["grass"]
        for above in (1, 2):
            grass[:, above:] &= self.tiles[:, :-above] == BLOCK_ID[None]
        cells = np.argwhere(grass)
        middle = self.width // 2, WORLD_D // 2
        if not len(cells):
            return middle[0], self.sky_surface(*middle), middle[1]
        distance = np.abs(cells[:, 0] - middle[0]) + np.abs(cells[:, 2] - middle[1])
        return tuple(int(value) for value in cells[distance.argmin()])

    def is_snowy(self, tx):
        return 0 <= tx < self.width and self.biomes[tx] == "snow"

    def get(self, tx, ty, tz):
        if 0 <= tx < self.width and 0 <= ty < WORLD_H and 0 <= tz < WORLD_D:
            return BLOCKS[self.tiles[tx, ty, tz]]
        return "bedrock" if ty >= WORLD_H else None

    def set(self, tx, ty, tz, tile):
        if not self.contains(tx, ty, tz):
            return
        cell = (tx, ty, tz)
        previous = BLOCKS[self.tiles[cell]]
        self.tiles[cell] = BLOCK_ID[tile]
        self.changed_columns.add((tx, tz))
        if previous == "leaf" and tile != "leaf":
            self.leaf_decay.pop(cell, None)
        if previous == "wood" and tile != "wood":
            self._schedule_leaves_around(*cell)
        if tile != "flowing_water":
            self.water_flow.pop(cell, None)
        if tile != "flowing_lava":
            self.lava_flow.pop(cell, None)
        self.wake_around(*cell)

    def cells_near(self, center, radii, blocks):
        """Positions of the given blocks in a box around a position, as rows of (x, y, z)."""
        low = [max(0, int(c) - r) for c, r in zip(center, radii)]
        high = [max(0, int(c) + r + 1) for c, r in zip(center, radii)]
        area = self.tiles[tuple(slice(a, b) for a, b in zip(low, high))]
        return np.argwhere(np.isin(area, block_ids(*blocks))) + low

    def _new_section(self, columns, **edge):
        # The world only ever grows, so every section gets a seed of its own.
        section = World(self.name, self.difficulty, self.hunger,
                        self.seed + self.width * 1009, self.keep_inventory, generate=False)
        section.generate(columns, **edge)
        return section

    def _join(self, left, right):
        """Put two stretches of terrain side by side; either may be this world."""
        offset = left.width

        def joined(name):
            return getattr(left, name) | {
                (x + offset, y, z): value
                for (x, y, z), value in getattr(right, name).items()
            }

        for name in ("water_flow", "lava_flow", "leaf_decay"):
            setattr(self, name, joined(name))
        self.tiles = np.concatenate((left.tiles, right.tiles))
        self.surface = np.concatenate((left.surface, right.surface))
        self.biomes = left.biomes + right.biomes
        self.width = left.width + right.width
        self.layout_version += 1
        self.reset_simulation()

    def extend_to(self, width):
        if width <= self.width:
            return
        section = self._new_section(width - self.width,
                                    left_edge=int(self.surface[-1, WORLD_D // 2]))
        self._join(self, section)

    def extend_left(self, columns):
        if columns <= 0:
            return
        section = self._new_section(columns, right_edge=int(self.surface[0, WORLD_D // 2]))
        self._join(section, self)
        for spawn in (self.spawn, self.default_spawn):
            if spawn:
                spawn[0] += columns
