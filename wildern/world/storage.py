"""Saving worlds to JSON and loading them, including older saves."""

import json
import math

from wildern import paths
from wildern.blocks import LAVA_TILES, SOLID_TILES, WATER_TILES
from wildern.settings import (
    BIOMES, LAVA_GENERATION_VERSION, MAX_LAVA_FALL, MAX_LAVA_SPREAD, MAX_WATER_FALL,
    MAX_WATER_SPREAD, WORLD_H, WORLD_W,
)
from wildern.utils import clamp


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
            "tiles": self.tiles,
            "surface": self.surface,
            "biomes": self.biomes,
            "backgrounds": [
                [x, y, background]
                for (x, y), background in self.backgrounds.items()
            ],
            "water_flow": [
                [x, y, fall, spread]
                for (x, y), (fall, spread) in self.water_flow.items()
            ],
            "lava_flow": [
                [x, y, fall, spread]
                for (x, y), (fall, spread) in self.lava_flow.items()
            ],
            "leaf_decay": [
                [x, y, remaining]
                for (x, y), remaining in self.leaf_decay.items()
            ],
            "lava_generation_version": LAVA_GENERATION_VERSION,
            "day_time": self.day_time,
            "weather": self.weather,
            "spawn": self.spawn,
            "default_spawn": self.default_spawn,
        }
        if player is not None:
            data["player"] = {
                "character": player.character["name"],
                "x": player.x,
                "y": player.y,
                "health": player.health,
                "hunger": player.hunger,
                "regeneration_timer": player.regeneration_timer,
                "underwater_timer": player.underwater_timer,
                "lava_timer": player.lava_timer,
                "armor": player.armor,
                "inventory": player.inventory,
                "selected": player.selected,
                "selected_slot": player.selected_slot,
                "hotbar": player.hotbar,
            }
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path):
        data = json.loads(path.read_text(encoding="utf-8"))
        world = cls(data["name"], data["difficulty"], data["hunger"], data["seed"],
                    data.get("keep_inventory", False))
        saved_tiles = data["tiles"]
        if len(saved_tiles) > WORLD_W:
            world.generate(len(saved_tiles))
        if (len(saved_tiles) == world.width
                and all(len(column) == WORLD_H for column in saved_tiles)):
            world.tiles = saved_tiles
            saved_surface = data.get("surface")
            if saved_surface and len(saved_surface) == world.width:
                world.surface = saved_surface
            else:
                world.surface = [
                    next((y for y, tile in enumerate(column)
                          if tile in SOLID_TILES), WORLD_H - 1)
                    for column in saved_tiles
                ]
            for x, column in enumerate(saved_tiles):
                water_top = next((y for y, tile in enumerate(column)
                                  if tile in WATER_TILES), None)
                if water_top is not None:
                    world.surface[x] = water_top - 1
        else:
            for x, column in enumerate(saved_tiles[:world.width]):
                for y, tile in enumerate(column[:WORLD_H - 1]):
                    world.tiles[x][y] = tile
            for x in range(world.width):
                world.tiles[x][WORLD_H - 1] = "bedrock"
        saved_biomes = data.get("biomes")
        if (isinstance(saved_biomes, list) and len(saved_biomes) == world.width
                and all(biome in BIOMES for biome in saved_biomes)):
            world.biomes = saved_biomes
        else:
            # Saves from before biomes: explored terrain stays plains.
            explored = min(len(saved_tiles), world.width)
            world.biomes[:explored] = ["plains"] * explored
        world.backgrounds = {}
        for entry in data.get("backgrounds", []):
            if (isinstance(entry, list) and len(entry) == 3
                    and isinstance(entry[0], int) and isinstance(entry[1], int)
                    and entry[2] in ("dirt", "cave")
                    and 0 <= entry[0] < world.width
                    and 0 <= entry[1] < WORLD_H):
                world.backgrounds[(entry[0], entry[1])] = entry[2]
        if data.get("lava_generation_version", 0) < LAVA_GENERATION_VERSION:
            if not any(tile in LAVA_TILES for col in world.tiles for tile in col):
                world._migrate_lava()
            world._place_lava_vent()
        world.water_flow = {}
        world.lava_flow = {}
        for entry, tile, flow_map, max_fall, max_spread in (
            (data.get("water_flow", []), "flowing_water", world.water_flow,
             MAX_WATER_FALL, MAX_WATER_SPREAD),
            (data.get("lava_flow", []), "flowing_lava", world.lava_flow,
             MAX_LAVA_FALL, MAX_LAVA_SPREAD),
        ):
            for values in entry:
                if (isinstance(values, list) and len(values) == 4
                        and all(isinstance(value, int) for value in values)):
                    x, y, fall, spread = values
                    if (0 <= x < world.width and 0 <= y < WORLD_H - 1
                            and world.get(x, y) == tile):
                        flow_map[(x, y)] = (
                            clamp(fall, 0, max_fall),
                            clamp(spread, 0, max_spread),
                        )
        world.leaf_decay = {}
        for values in data.get("leaf_decay", []):
            if (isinstance(values, list) and len(values) == 3
                    and isinstance(values[0], int) and isinstance(values[1], int)
                    and isinstance(values[2], (int, float))
                    and not isinstance(values[2], bool)
                    and math.isfinite(values[2])):
                x, y, remaining = values
                if (0 <= x < world.width and 0 <= y < WORLD_H
                        and world.get(x, y) == "leaf"):
                    world.leaf_decay[(x, y)] = max(0.0, min(120.0, remaining))
        world.schedule_unsupported_leaves()
        world.day_time = max(0.0, data.get("day_time", 0.0))
        weather = data.get("weather", "clear")
        world.weather = weather if weather in ("clear", "rain", "thunderstorm") else "clear"
        world.spawn = data.get("spawn")
        world.default_spawn = data.get("default_spawn")
        world.player_data = data.get("player")
        return world
