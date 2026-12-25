"""Terrain generation: ground, water, caves, lava, ores, trees and biomes."""

import math
import random

from wildern.blocks import LAVA_TILES, SOLID_TILES, WATER_TILES
from wildern.settings import WORLD_H, WORLD_W
from wildern.utils import clamp


class WorldGenerationMixin:
    def _generate_biomes(self):
        """One snowy stretch per 300 columns, kept clear of the section edges so that
        the spawn point and the seams between sections are always plains."""
        self.biomes = ["plains"] * self.width
        for segment in range((self.width + 299) // 300):
            rng = random.Random(self.seed + 640007 + segment * 104729)
            length = rng.randint(70, 120)
            start = segment * 300 + rng.randint(40, 260 - length)
            for x in range(start, min(self.width, start + length)):
                self.biomes[x] = "snow"

    def _cover_with_snow(self):
        for x, column in enumerate(self.tiles):
            if not self.is_snowy(x):
                continue
            top = next((y for y, tile in enumerate(column)
                        if tile not in (None, "wood", "leaf")), None)
            if top is not None and column[top] in ("grass", "water"):
                column[top] = "snow" if column[top] == "grass" else "ice"

    def generate(self, width=None):
        self.width = width or self.width
        self.tiles = [[None for _ in range(WORLD_H)] for _ in range(self.width)]
        self.backgrounds = {}
        self.water_flow = {}
        self.lava_flow = {}
        self.leaf_decay = {}
        rng = random.Random(self.seed)
        surface = []
        h = 25
        for x in range(self.width):
            h += rng.choice([-1, 0, 0, 0, 1])
            h += round(math.sin(x / 19) * 0.28 + math.sin(x / 53) * 0.2)
            h = clamp(h, 18, 33)
            if surface:
                h = clamp(h, surface[-1] - 1, surface[-1] + 1)
            surface.append(h)

        for x, top in enumerate(surface):
            for y in range(WORLD_H):
                if y == top:
                    self.tiles[x][y] = "grass"
                elif y > top:
                    if y < top + 5:
                        self.tiles[x][y] = "dirt"
                    elif y >= 43:
                        self.tiles[x][y] = "deepslate"
                    else:
                        self.tiles[x][y] = "stone"

        terrain_surface = surface.copy()
        self.surface = surface
        shore_ground_surface = self._generate_water(surface)
        self._generate_caves(terrain_surface)
        self._generate_lava(terrain_surface, rng)
        self._generate_ores(terrain_surface, rng)
        self._generate_trees(terrain_surface, rng)
        self._flatten_water_shores(shore_ground_surface)
        for x in range(self.width):
            self.tiles[x][WORLD_H - 1] = "bedrock"
        self._generate_biomes()
        self._cover_with_snow()

    def _generate_water(self, surface):
        ground_surface = surface.copy()
        zones = []
        for segment in range((self.width + 299) // 300):
            for slot, offset in enumerate((50, 150, 250)):
                zone_rng = random.Random(self.seed + 730201 + segment * 3 + slot)
                center = segment * 300 + offset + zone_rng.randint(-18, 18)
                half_width = zone_rng.randint(5, 10)
                if center - half_width >= self.width - 1:
                    continue
                left = max(1, center - half_width)
                right = min(self.width - 1, center + half_width + 1)
                heights = sorted(surface[left:right])
                waterline = min(
                    WORLD_H - 8,
                    heights[int((len(heights) - 1) * 0.68)] + 2,
                )
                zones.append((center, half_width, left, right, waterline))

        for center, half_width, left, right, waterline in zones:
            for x in range(left, right):
                distance = abs(x - center) / max(1, half_width)
                depth = 4 + round((1 - distance) * 2)
                floor = max(surface[x] + 1, waterline + depth)
                carve_from = min(surface[x], waterline)
                for y in range(carve_from, floor):
                    self.tiles[x][y] = None
                for y in range(waterline, min(floor, WORLD_H - 1)):
                    self.tiles[x][y] = "water"
                if floor > waterline:
                    surface[x] = waterline - 1

        for segment in range((self.width + 599) // 600):
            river_rng = random.Random(self.seed + 880013 + segment * 104729)
            start = segment * 600 + 80 + river_rng.randint(0, 80)
            length = min(river_rng.randint(55, 90), self.width - start - 4)
            if length < 20:
                continue
            river_y = surface[start] + 1
            for x in range(start, start + length):
                river_y += clamp(surface[x] + 1 - river_y, -1, 1)
                river_y = clamp(river_y, 20, WORLD_H - 8)
                for offset in range(-1, 2):
                    tx = x + offset
                    if not 0 < tx < self.width:
                        continue
                    floor = max(surface[tx] + 1, river_y + 2)
                    for y in range(min(surface[tx], river_y), floor):
                        self.tiles[tx][y] = None
                    for y in range(river_y, min(floor, WORLD_H - 1)):
                        self.tiles[tx][y] = "water"
                    if floor > river_y:
                        surface[tx] = river_y - 1

        self._generate_sandy_banks(ground_surface)
        return ground_surface

    def _generate_sandy_banks(self, ground_surface):
        water_columns = {}
        for x, column in enumerate(self.tiles):
            water_top = next((y for y, tile in enumerate(column) if tile == "water"), None)
            if water_top is not None:
                water_columns[x] = water_top
                for tx, ty in ((x - 1, water_top), (x + 1, water_top)):
                    if (0 <= tx < self.width
                            and self.tiles[tx][ty] in ("grass", "dirt")):
                        self.tiles[tx][ty] = "sand"

        for x, water_top in water_columns.items():
            for direction in (-1, 1):
                for distance in range(1, 4):
                    bank_x = x + direction * distance
                    if not 0 <= bank_x < self.width:
                        break
                    if bank_x in water_columns:
                        continue
                    ground_y = ground_surface[bank_x]
                    if (abs(ground_y - water_top) <= 5
                            and self.tiles[bank_x][ground_y] in ("grass", "dirt")):
                        self.tiles[bank_x][ground_y] = "sand"
                        break

    def _flatten_water_shores(self, ground_surface):
        water_tops = {
            x: next((y for y, tile in enumerate(column) if tile in WATER_TILES), None)
            for x, column in enumerate(self.tiles)
        }
        bank_heights = {}
        for x, water_top in water_tops.items():
            if water_top is None:
                continue
            for bank_x in (x - 1, x + 1):
                if 0 <= bank_x < self.width and water_tops[bank_x] is None:
                    bank_heights[bank_x] = max(
                        bank_heights.get(bank_x, 0), water_top - 1)

        for x, target_y in bank_heights.items():
            ground_y = ground_surface[x]
            if not 0 <= ground_y < WORLD_H - 1 or target_y >= WORLD_H - 1:
                continue
            clear_start = max(0, min(ground_y, target_y) - 8)
            for y in range(clear_start, target_y):
                tile = self.get(x, y)
                if tile in SOLID_TILES or tile == "leaf":
                    if ground_y < target_y or tile in ("wood", "leaf"):
                        self.set(x, y, None)
            support_y = next(
                (y for y in range(target_y + 1, WORLD_H)
                 if self.get(x, y) in SOLID_TILES),
                WORLD_H - 1,
            )
            for y in range(target_y, support_y):
                self.set(x, y, "sand" if y == target_y else "dirt")
            self.set(x, target_y, "sand")
            self.surface[x] = target_y

    def _generate_caves(self, surface):
        for segment in range((self.width + 299) // 300):
            start = segment * 300
            end = min(self.width, start + 300)
            if end - start < 5:
                continue
            rng = random.Random(self.seed + 510019 + segment * 104729)
            for _ in range((end - start) // 6):
                x = rng.randrange(start + 2, end - 2)
                y = rng.randrange(30, WORLD_H - 7)
                steps = rng.randrange(12, 45)
                for _ in range(steps):
                    radius = rng.choice((1, 1, 2))
                    for ox in range(-radius, radius + 1):
                        for oy in range(-radius, radius + 1):
                            tx, ty = x + ox, y + oy
                            if (0 <= tx < self.width
                                    and surface[tx] + 6 < ty < WORLD_H - 2
                                    and ox * ox + oy * oy <= radius * radius + 1):
                                self.tiles[tx][ty] = None
                    x = max(1, x + rng.choice((-1, 0, 1)))
                    y = clamp(y + rng.choice((-1, 0, 1)), 29, WORLD_H - 3)

    def _generate_lava(self, surface, rng):
        for _ in range(max(4, self.width // 45)):
            center_x = rng.randrange(4, self.width - 4)
            center_y = rng.randrange(43, WORLD_H - 6)
            radius_x = rng.randrange(3, 7)
            radius_y = rng.randrange(2, 4)
            for x in range(center_x - radius_x, center_x + radius_x + 1):
                for y in range(center_y - radius_y, center_y + radius_y + 1):
                    if (0 <= x < self.width and surface[x] + 12 < y < WORLD_H - 1
                            and ((x - center_x) / radius_x) ** 2
                            + ((y - center_y) / radius_y) ** 2 <= 1):
                        if y >= center_y:
                            self.tiles[x][y] = "lava"
                        else:
                            self.tiles[x][y] = None
        self._place_lava_vent(surface)

    def _place_lava_vent(self, surface=None):
        surface = surface or self.surface
        center_x = self.width // 2
        center_y = min(WORLD_H - 8, max(36, surface[center_x] + 11))
        existing_lava = sum(
            self.get(x, y) in LAVA_TILES
            for x in range(max(0, center_x - 5), min(self.width, center_x + 6))
            for y in range(center_y - 3, center_y + 4)
        )
        if existing_lava >= 8:
            return
        for x in range(max(0, center_x - 5), min(self.width, center_x + 6)):
            for y in range(center_y - 3, center_y + 4):
                inside_pool = (
                    ((x - center_x) / 5) ** 2
                    + ((y - center_y) / 3) ** 2 <= 1
                )
                if (inside_pool and y > surface[x] + 8 and y < WORLD_H - 1):
                    self.tiles[x][y] = "lava" if y >= center_y else None

    def _migrate_lava(self):
        rng = random.Random(self.seed + 481516)
        candidates = [
            (x, y)
            for x in range(3, self.width - 3)
            for y in range(max(0, self.surface[x] + 13), WORLD_H - 4)
            if self.tiles[x][y] is None
        ]
        rng.shuffle(candidates)
        pools_added = 0
        target_pools = max(4, self.width // 45)
        for center_x, center_y in candidates:
            if pools_added >= target_pools:
                break
            if any(
                self.get(x, y) in LAVA_TILES
                for x in range(max(0, center_x - 8), min(self.width, center_x + 9))
                for y in range(max(0, center_y - 4), min(WORLD_H, center_y + 5))
            ):
                continue
            radius_x = rng.randrange(2, 5)
            radius_y = rng.randrange(1, 3)
            placed = 0
            for x in range(center_x - radius_x, center_x + radius_x + 1):
                for y in range(center_y, center_y + radius_y + 1):
                    if (0 <= x < self.width and y < WORLD_H - 1
                            and self.tiles[x][y] is None
                            and ((x - center_x) / radius_x) ** 2
                            + ((y - center_y) / radius_y) ** 2 <= 1):
                        self.tiles[x][y] = "lava"
                        placed += 1
            if placed:
                pools_added += 1

    def _generate_ores(self, surface, rng):
        for ore, count in (("coal", 500), ("iron", 330), ("copper", 330), ("diamond", 85)):
            for _ in range(count * self.width // WORLD_W):
                x = rng.randrange(self.width)
                min_y = max(48 if ore == "diamond" else 34, surface[x] + 8)
                y = rng.randrange(min_y, WORLD_H - 2)
                if self.tiles[x][y] in ("stone", "deepslate"):
                    self.tiles[x][y] = ore

    def _generate_trees(self, surface, rng):
        for x in range(4, self.width - 4, 5):
            if rng.random() >= 0.42:
                continue
            ground_y = surface[x]
            if self.tiles[x][ground_y] != "grass":
                continue
            trunk_top = ground_y - rng.randrange(4, 7)
            for y in range(trunk_top, ground_y):
                self.tiles[x][y] = "wood"
            for oy in range(-2, 3):
                for ox in range(-3, 4):
                    tx, ty = x + ox, trunk_top + oy
                    if (0 <= tx < self.width and 0 <= ty < WORLD_H - 1
                            and abs(ox) + abs(oy) < 5 and not self.tiles[tx][ty]):
                        self.tiles[tx][ty] = "leaf"

    def _blend_surface_seam(self, boundary, generated_left=False):
        blend = 20
        if generated_left:
            start = max(0, boundary - blend)
            end = boundary
            start_y = self.surface[start]
            end_y = self.surface[end]
            span = max(1, end - start)
            columns = range(start, end)
        else:
            start = boundary - 1
            end = min(self.width - 1, boundary + blend)
            start_y = self.surface[start]
            end_y = self.surface[end]
            span = max(1, end - start)
            columns = range(boundary, end + 1)

        for x in columns:
            fraction = (x - start) / span
            target_y = round(start_y + (end_y - start_y) * fraction)
            current_y = self.surface[x]
            if target_y < current_y:
                for y in range(target_y, current_y):
                    self.set(x, y, "grass" if y == target_y else "dirt")
            elif target_y > current_y:
                for y in range(max(0, current_y - 8), current_y):
                    if self.get(x, y) == "wood":
                        self.set(x, y, None)
                for y in range(current_y, target_y):
                    self.set(x, y, None)
                self.set(x, target_y, "grass")
            self.surface[x] = target_y
