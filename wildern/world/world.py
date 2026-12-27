"""The block world: its state, block access and growth at the edges."""

import random

from wildern.blocks import SOLID_TILES
from wildern.settings import DAY_CYCLE_LENGTH, WORLD_H, WORLD_W
from wildern.world.generation import WorldGenerationMixin
from wildern.world.simulation import WorldSimulationMixin
from wildern.world.storage import WorldStorageMixin


class World(WorldGenerationMixin, WorldSimulationMixin, WorldStorageMixin):
    def __init__(self, name, difficulty="Normal", hunger=True, seed=None,
                 keep_inventory=False):
        self.name = name
        self.difficulty = difficulty
        self.hunger = hunger
        self.keep_inventory = keep_inventory
        self.seed = seed if seed is not None else random.randint(1, 999999)
        self.width = WORLD_W
        self.tiles = []
        self.surface = []
        self.biomes = []
        self.backgrounds = {}
        self.water_flow = {}
        self.lava_flow = {}
        self.leaf_decay = {}
        self.day_time = 0.0
        self.weather = "clear"
        self.spawn = None
        self.default_spawn = None
        self.generate()

    def roll_weather(self):
        roll = random.randrange(16)
        self.weather = "thunderstorm" if roll == 0 else "rain" if roll < 3 else "clear"

    def advance_time(self, dt):
        elapsed = self.day_time + dt
        for _ in range(int(elapsed // DAY_CYCLE_LENGTH)):
            self.roll_weather()
        self.day_time = elapsed % DAY_CYCLE_LENGTH

    def is_underground(self, tx, ty):
        """True below the world's natural ground level (caves, tunnels, mine shafts)."""
        if not (0 <= tx < self.width and 0 <= ty < WORLD_H):
            return False
        return ty > self.surface[tx]

    def sky_surface(self, tx):
        return next((y for y, tile in enumerate(self.tiles[tx])
                     if tile in SOLID_TILES), WORLD_H)

    def is_snowy(self, tx):
        return 0 <= tx < self.width and self.biomes[tx] == "snow"

    def get(self, tx, ty):
        if 0 <= tx < self.width and 0 <= ty < WORLD_H:
            return self.tiles[tx][ty]
        return "bedrock" if ty >= WORLD_H else None

    def set(self, tx, ty, tile):
        if 0 <= tx < self.width and 0 <= ty < WORLD_H:
            previous = self.tiles[tx][ty]
            self.tiles[tx][ty] = tile
            if previous == "leaf" and tile != "leaf":
                self.leaf_decay.pop((tx, ty), None)
            if previous == "wood" and tile != "wood":
                self._schedule_unsupported_leaves(tx, ty)
            if tile != "flowing_water":
                self.water_flow.pop((tx, ty), None)
            if tile != "flowing_lava":
                self.lava_flow.pop((tx, ty), None)

    def _new_section(self, columns, **edge):
        # The world only ever grows, so every section gets a seed of its own.
        section = World(self.name, self.difficulty, self.hunger,
                        self.seed + self.width * 1009, self.keep_inventory)
        section.generate(columns, **edge)
        return section

    def _join(self, left, right):
        """Put two stretches of terrain side by side; either may be this world."""
        offset = left.width

        def joined(name):
            return getattr(left, name) | {
                (x + offset, y): value for (x, y), value in getattr(right, name).items()
            }

        for name in ("backgrounds", "water_flow", "lava_flow", "leaf_decay"):
            setattr(self, name, joined(name))
        self.tiles = left.tiles + right.tiles
        self.surface = left.surface + right.surface
        self.biomes = left.biomes + right.biomes
        self.width = left.width + right.width

    def extend_to(self, width):
        if width <= self.width:
            return
        section = self._new_section(width - self.width, left_edge=self.surface[-1])
        self._join(self, section)

    def extend_left(self, columns):
        if columns <= 0:
            return
        section = self._new_section(columns, right_edge=self.surface[0])
        self._join(section, self)
        for spawn in (self.spawn, self.default_spawn):
            if spawn:
                spawn[0] += columns
