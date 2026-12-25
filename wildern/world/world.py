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

    def extend_to(self, width):
        if width <= self.width:
            return
        previous_width = self.width
        previous_tiles = self.tiles
        previous_surface = self.surface
        previous_biomes = self.biomes
        previous_backgrounds = self.backgrounds.copy()
        previous_water_flow = self.water_flow.copy()
        previous_lava_flow = self.lava_flow.copy()
        previous_leaf_decay = self.leaf_decay.copy()
        self.generate(width)
        self.tiles[:previous_width] = previous_tiles
        self.surface[:previous_width] = previous_surface
        self.biomes[:previous_width] = previous_biomes
        self.backgrounds.update(previous_backgrounds)
        self.water_flow.update(previous_water_flow)
        self.lava_flow.update(previous_lava_flow)
        self.leaf_decay.update(previous_leaf_decay)
        self._blend_surface_seam(previous_width)

    def extend_left(self, columns):
        if columns <= 0:
            return
        segment_seed = self.seed + self.width * 1009
        segment = World(self.name, self.difficulty, self.hunger, segment_seed,
                        self.keep_inventory)
        segment.generate(columns)
        self.tiles = segment.tiles + self.tiles
        self.surface = segment.surface + self.surface
        self.biomes = segment.biomes + self.biomes
        self.backgrounds = segment.backgrounds | {
            (x + columns, y): background
            for (x, y), background in self.backgrounds.items()
        }
        self.water_flow = segment.water_flow | {
            (x + columns, y): flow for (x, y), flow in self.water_flow.items()
        }
        self.lava_flow = segment.lava_flow | {
            (x + columns, y): flow for (x, y), flow in self.lava_flow.items()
        }
        self.leaf_decay = segment.leaf_decay | {
            (x + columns, y): remaining
            for (x, y), remaining in self.leaf_decay.items()
        }
        self.width += columns
        self._blend_surface_seam(columns, generated_left=True)
        for spawn in (self.spawn, self.default_spawn):
            if spawn:
                spawn[0] += columns
