"""Blocks that change over time: leaf decay, falling sand and flowing fluids."""

from wildern.settings import (
    LEAF_DECAY_SECONDS, LEAF_DECAY_STAGGER, LEAF_SUPPORT_RADIUS, MAX_LAVA_FALL, MAX_LAVA_SPREAD,
    MAX_WATER_FALL, MAX_WATER_SPREAD, WORLD_H,
)


class WorldSimulationMixin:
    def _has_leaf_support(self, tx, ty):
        for x in range(max(0, tx - LEAF_SUPPORT_RADIUS),
                       min(self.width, tx + LEAF_SUPPORT_RADIUS + 1)):
            for y in range(max(0, ty - LEAF_SUPPORT_RADIUS),
                           min(WORLD_H, ty + LEAF_SUPPORT_RADIUS + 1)):
                if self.get(x, y) == "wood":
                    return True
        return False

    def _schedule_unsupported_leaves(self, tx, ty):
        candidates = []
        radius = LEAF_SUPPORT_RADIUS + 1
        for x in range(max(0, tx - radius), min(self.width, tx + radius + 1)):
            for y in range(max(0, ty - radius), min(WORLD_H, ty + radius + 1)):
                if (self.get(x, y) == "leaf" and (x, y) not in self.leaf_decay
                        and not self._has_leaf_support(x, y)):
                    candidates.append((y, x))
        for index, (y, x) in enumerate(sorted(candidates)):
            self.leaf_decay[(x, y)] = LEAF_DECAY_SECONDS + index * LEAF_DECAY_STAGGER

    def schedule_unsupported_leaves(self):
        for (x, y) in list(self.leaf_decay):
            if self.get(x, y) != "leaf" or self._has_leaf_support(x, y):
                self.leaf_decay.pop((x, y), None)
        for x, column in enumerate(self.tiles):
            for y, tile in enumerate(column):
                if tile == "leaf" and not self._has_leaf_support(x, y):
                    self.leaf_decay.setdefault((x, y), LEAF_DECAY_SECONDS)

    def update_leaf_decay(self, dt):
        expired = []
        for (x, y), remaining in list(self.leaf_decay.items()):
            if self.get(x, y) != "leaf" or self._has_leaf_support(x, y):
                self.leaf_decay.pop((x, y), None)
                continue
            remaining = max(0.0, remaining - dt)
            self.leaf_decay[(x, y)] = remaining
            if remaining <= 0:
                expired.append((remaining, y, x))
        if expired:
            _, y, x = min(expired)
            self.set(x, y, None)

    def update_sand(self):
        sand_cells = [
            (x, y)
            for x in range(self.width)
            for y in range(WORLD_H - 1)
            if self.get(x, y) == "sand"
        ]
        for x, y in sorted(sand_cells, key=lambda cell: cell[1], reverse=True):
            below = self.get(x, y + 1)
            if below is None or below in ("leaf", "torch"):
                self.set(x, y, None)
                self.set(x, y + 1, "sand")

    def _update_fluid(self, source_tile, flowing_tile, flow_map,
                      max_fall, max_spread):
        fluid_cells = [
            (x, y)
            for x in range(self.width)
            for y in range(WORLD_H - 1)
            if self.tiles[x][y] in (source_tile, flowing_tile)
        ]
        for x, y in sorted(fluid_cells, key=lambda cell: cell[1], reverse=True):
            tile = self.tiles[x][y]
            fall, spread = flow_map.get((x, y), (0, 0))
            if tile == source_tile:
                fall, spread = 0, 0

            if (fall < max_fall and self.get(x, y + 1) is None
                    and y + 1 < WORLD_H - 1):
                self.set(x, y + 1, flowing_tile)
                flow_map[(x, y + 1)] = (fall + 1, spread)
                continue

            if spread < max_spread:
                for next_x in (x - 1, x + 1):
                    if (0 <= next_x < self.width and self.get(next_x, y) is None):
                        self.set(next_x, y, flowing_tile)
                        flow_map[(next_x, y)] = (fall, spread + 1)

    def update_water(self):
        self._update_fluid("water", "flowing_water", self.water_flow,
                           MAX_WATER_FALL, MAX_WATER_SPREAD)

    def update_lava(self):
        self._update_fluid("lava", "flowing_lava", self.lava_flow,
                           MAX_LAVA_FALL, MAX_LAVA_SPREAD)
