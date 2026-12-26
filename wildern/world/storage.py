"""Saving worlds to JSON and loading them, including saves from the flat 2D game."""

import base64
import json
import math
import zlib

import numpy as np

from wildern import paths
from wildern.blocks import BLOCK_ID, BLOCKS, ORE_TILES, SOLID_TILES, WATER_TILES, block_ids
from wildern.settings import (
    BIOMES, MAX_LAVA_FALL, MAX_LAVA_SPREAD, MAX_WATER_FALL, MAX_WATER_SPREAD, WORLD_D, WORLD_H,
)
from wildern.utils import clamp
from wildern.world.generation import DEEPSLATE_LEVEL

# In a flat save, these stay where they are instead of being stretched through the depth.
FLAT_ONLY_BLOCKS = ("wood", "leaf", "planks", "workbench", "torch", "bed", *ORE_TILES)


def _pack(array):
    return base64.b64encode(zlib.compress(array.astype(np.uint8).tobytes(), 1)).decode("ascii")


def _unpack(text, shape):
    data = zlib.decompress(base64.b64decode(text))
    return np.frombuffer(data, np.uint8).reshape(shape).copy()


def _is_cell(values):
    return len(values) == 3 and all(isinstance(value, int) for value in values)


class WorldStorageMixin:
    def save(self, player=None):
        paths.SAVE_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(c for c in self.name if c.isalnum() or c in " -_").strip()
        safe_name = safe_name or "Untitled"
        path = paths.SAVE_DIR / f"{safe_name}.json"
        data = {
            "name": self.name,
            "difficulty": self.difficulty,
            "hunger": self.hunger,
            "keep_inventory": self.keep_inventory,
            "seed": self.seed,
            "width": self.width,
            "depth": WORLD_D,
            "blocks": BLOCKS,
            "tiles": _pack(self.tiles),
            "surface": _pack(self.surface),
            "biomes": self.biomes,
            "water_flow": [[*cell, *flow] for cell, flow in self.water_flow.items()],
            "lava_flow": [[*cell, *flow] for cell, flow in self.lava_flow.items()],
            "leaf_decay": [[*cell, remaining] for cell, remaining in self.leaf_decay.items()],
            "day_time": self.day_time,
            "weather": self.weather,
            "spawn": self.spawn,
            "default_spawn": self.default_spawn,
        }
        if player is not None:
            data["player"] = player.to_save()
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path):
        data = json.loads(path.read_text(encoding="utf-8"))
        world = cls(data["name"], data["difficulty"], data["hunger"], data["seed"],
                    data.get("keep_inventory", False), generate=False)
        if isinstance(data["tiles"], list):
            world._load_flat_terrain(data)
        else:
            world._load_terrain(data)
        world._load_flows(data)
        world._load_leaf_decay(data)
        world.schedule_unsupported_leaves()
        world.reset_simulation()
        world.day_time = max(0.0, data.get("day_time", 0.0))
        weather = data.get("weather", "clear")
        world.weather = weather if weather in ("clear", "rain", "thunderstorm") else "clear"
        world.spawn = data.get("spawn")
        world.default_spawn = data.get("default_spawn")
        for spawn in (world.spawn, world.default_spawn):
            if spawn and len(spawn) == 2:  # from a flat save
                spawn.append(WORLD_D // 2)
        world.player_data = data.get("player")
        return world

    def _load_terrain(self, data):
        self.width = data["width"]
        saved = _unpack(data["tiles"], (self.width, WORLD_H, data["depth"]))
        renumber = np.array([BLOCK_ID.get(block, BLOCK_ID["stone"]) for block in data["blocks"]],
                            np.uint8)
        self.tiles = renumber[saved]
        self.surface = _unpack(data["surface"], (self.width, data["depth"])).astype(int)
        self.biomes = data["biomes"]

    def _load_flat_terrain(self, data):
        """Give a save from the 2D game depth: its ground is stretched from front to back,
        while its buildings, trees and ores stay in the middle, with new ones around them."""
        columns = data["tiles"]
        self.width = len(columns)
        flat = np.array([[BLOCK_ID.get(tile, BLOCK_ID[None]) for tile in column[:WORLD_H]]
                         for column in columns], np.uint8)
        if flat.shape != (self.width, WORLD_H):
            raise KeyError("this save has an unknown world height")
        self.surface = np.repeat(self._flat_surface(flat, data)[:, None], WORLD_D, axis=1)

        ground = flat.copy()
        ground[np.isin(ground, block_ids(*FLAT_ONLY_BLOCKS))] = BLOCK_ID[None]
        ores = np.isin(flat, block_ids(*ORE_TILES))
        y = np.arange(WORLD_H)[None]
        rock = np.where(y >= DEEPSLATE_LEVEL, BLOCK_ID["deepslate"], BLOCK_ID["stone"])
        ground = np.where(ores, rock, ground)
        self.tiles = np.repeat(ground[:, :, None], WORLD_D, axis=2).astype(np.uint8)
        rng = np.random.default_rng(self.seed)
        self._generate_ores(rng)
        middle = WORLD_D // 2
        self.tiles[:, :, middle] = flat
        self._plant_trees(rng)
        self.tiles[:, :, middle] = flat
        self._place_lava_vent(self.surface)

        biomes = data.get("biomes")
        valid = (isinstance(biomes, list) and len(biomes) == self.width
                 and all(biome in BIOMES for biome in biomes))
        self.biomes = biomes if valid else ["plains"] * self.width

    def _flat_surface(self, flat, data):
        """The ground level per column of a 2D save; at lakes it is just above the water."""
        saved = data.get("surface")
        if isinstance(saved, list) and len(saved) == self.width:
            surface = np.array(saved)
        else:
            natural = SOLID_TILES - set(FLAT_ONLY_BLOCKS)
            surface = np.isin(flat, block_ids(*natural)).argmax(axis=1)
        water = np.isin(flat, block_ids(*WATER_TILES))
        return np.where(water.any(axis=1), water.argmax(axis=1) - 1, surface)

    def _load_flows(self, data):
        """Flow maps of a flat save have no z and are skipped; that water stays still."""
        for name, tile, max_fall, max_spread in (
            ("water_flow", "flowing_water", MAX_WATER_FALL, MAX_WATER_SPREAD),
            ("lava_flow", "flowing_lava", MAX_LAVA_FALL, MAX_LAVA_SPREAD),
        ):
            flow_map = getattr(self, name)
            for *cell, fall, spread in data.get(name, []):
                if _is_cell(cell) and self.get(*cell) == tile:
                    flow_map[tuple(cell)] = (clamp(fall, 0, max_fall),
                                             clamp(spread, 0, max_spread))

    def _load_leaf_decay(self, data):
        for *cell, remaining in data.get("leaf_decay", []):
            if (_is_cell(cell) and self.get(*cell) == "leaf"
                    and isinstance(remaining, (int, float)) and math.isfinite(remaining)):
                self.leaf_decay[tuple(cell)] = clamp(remaining, 0.0, 120.0)
