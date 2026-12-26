"""Blocks that change over time: leaf decay, falling sand and flowing fluids.

Only blocks that may have to move are looked at: `awake` holds sand and fluids whose
surroundings changed, and a block that stays put goes back to sleep.
"""

import numpy as np

from wildern.blocks import BLOCK_ID, FLUID_TILES, LAVA_TILES, WATER_TILES, block_ids
from wildern.settings import (
    LEAF_DECAY_SECONDS, LEAF_DECAY_STAGGER, LEAF_SUPPORT_RADIUS, MAX_LAVA_FALL, MAX_LAVA_SPREAD,
    MAX_WATER_FALL, MAX_WATER_SPREAD, WORLD_D, WORLD_H,
)

SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
NEIGHBOURS = ((0, 0, 0), (0, -1, 0), (0, 1, 0), *((dx, 0, dz) for dx, dz in SIDES))
MOVING_BLOCKS = {
    "sand": "sand",
    **dict.fromkeys(WATER_TILES, "water"),
    **dict.fromkeys(LAVA_TILES, "lava"),
}
SAND_FALLS_THROUGH = (None, "leaf", "torch")


class WorldSimulationMixin:
    def reset_simulation(self):
        """Wake every sand and fluid block with open space next to or below it."""
        self.awake = {kind: set() for kind in set(MOVING_BLOCKS.values())}
        if self.tiles is None:
            return
        air = self.tiles == BLOCK_ID[None]
        open_below = np.zeros_like(air)
        open_below[:, :-1] = air[:, 1:]
        open_beside = np.zeros_like(air)
        open_beside[1:] |= air[:-1]
        open_beside[:-1] |= air[1:]
        open_beside[:, :, 1:] |= air[:, :, :-1]
        open_beside[:, :, :-1] |= air[:, :, 1:]
        fluid = np.isin(self.tiles, block_ids(*FLUID_TILES))
        sand = self.tiles == BLOCK_ID["sand"]
        for cell in np.argwhere(((fluid | sand) & open_below) | (fluid & open_beside)):
            self._wake(*cell.tolist())

    def _wake(self, x, y, z):
        kind = MOVING_BLOCKS.get(self.get(x, y, z))
        if kind:
            self.awake[kind].add((x, y, z))

    def wake_around(self, x, y, z):
        for dx, dy, dz in NEIGHBOURS:
            self._wake(x + dx, y + dy, z + dz)

    def _take_awake(self, kind):
        """The awake cells of a kind, lowest first; they sleep unless something wakes them."""
        cells = sorted(self.awake[kind], key=lambda cell: cell[1], reverse=True)
        self.awake[kind] = set()
        return [cell for cell in cells if MOVING_BLOCKS.get(self.get(*cell)) == kind]

    def _around(self, x, y, z, radius):
        return tuple(slice(max(0, value - radius), value + radius + 1) for value in (x, y, z))

    def _has_leaf_support(self, x, y, z):
        nearby = self.tiles[self._around(x, y, z, LEAF_SUPPORT_RADIUS)]
        return bool((nearby == BLOCK_ID["wood"]).any())

    def _schedule_leaves_around(self, x, y, z):
        area = self._around(x, y, z, LEAF_SUPPORT_RADIUS + 1)
        corner = [part.start for part in area]
        leaves = [tuple(cell) for cell in
                  (np.argwhere(self.tiles[area] == BLOCK_ID["leaf"]) + corner).tolist()]
        unsupported = [leaf for leaf in leaves
                       if leaf not in self.leaf_decay and not self._has_leaf_support(*leaf)]
        unsupported.sort(key=lambda leaf: leaf[1])
        for index, leaf in enumerate(unsupported):
            self.leaf_decay[leaf] = LEAF_DECAY_SECONDS + index * LEAF_DECAY_STAGGER

    def schedule_unsupported_leaves(self):
        """Check every leaf of a loaded world."""
        leaves = [tuple(cell) for cell in np.argwhere(self.tiles == BLOCK_ID["leaf"]).tolist()]
        self.leaf_decay = {
            leaf: self.leaf_decay.get(leaf, LEAF_DECAY_SECONDS)
            for leaf in leaves if not self._has_leaf_support(*leaf)
        }

    def update_leaf_decay(self, dt):
        expired = []
        for cell, remaining in list(self.leaf_decay.items()):
            if self.get(*cell) != "leaf" or self._has_leaf_support(*cell):
                self.leaf_decay.pop(cell, None)
                continue
            remaining = max(0.0, remaining - dt)
            self.leaf_decay[cell] = remaining
            if remaining <= 0:
                expired.append(cell)
        if expired:
            self.set(*min(expired, key=lambda cell: cell[1]), None)

    def update_sand(self):
        for x, y, z in self._take_awake("sand"):
            if y + 1 < WORLD_H and self.get(x, y + 1, z) in SAND_FALLS_THROUGH:
                self.set(x, y, z, None)
                self.set(x, y + 1, z, "sand")

    def _update_fluid(self, source_tile, flowing_tile, flow_map, max_fall, max_spread):
        for x, y, z in self._take_awake(source_tile):
            is_source = self.get(x, y, z) == source_tile
            fall, spread = (0, 0) if is_source else flow_map.get((x, y, z), (0, 0))
            below = self.get(x, y + 1, z)
            if below is None and y + 1 < WORLD_H - 1:
                if fall < max_fall:
                    self.set(x, y + 1, z, flowing_tile)
                    flow_map[(x, y + 1, z)] = (fall + 1, spread)
                continue
            # A falling stream only spreads where it lands, not all the way down.
            if spread >= max_spread or (below in FLUID_TILES and not is_source):
                continue
            for dx, dz in SIDES:
                side = (x + dx, y, z + dz)
                if (0 <= side[0] < self.width and 0 <= side[2] < WORLD_D
                        and self.get(*side) is None):
                    self.set(*side, flowing_tile)
                    flow_map[side] = (fall, spread + 1)

    def update_water(self):
        self._update_fluid("water", "flowing_water", self.water_flow,
                           MAX_WATER_FALL, MAX_WATER_SPREAD)

    def update_lava(self):
        self._update_fluid("lava", "flowing_lava", self.lava_flow,
                           MAX_LAVA_FALL, MAX_LAVA_SPREAD)
