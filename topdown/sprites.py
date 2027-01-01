"""Cuts the sheets in assets/ into pictures."""
from pathlib import Path

import pygame

from topdown.catalog import ITEMS, OBJECTS, TILE, is_tree

ASSETS = Path(__file__).resolve().parent / "assets"
WATER_FRAMES = 4
# First column in ground.png and number of columns, for ground without shore tiles.
PLAIN_GROUND = {"grass": (0, 4), "cave": (4, 3), "dirt": (7, 2), "stone": (9, 2)}
# Rows of player.png, and its columns: first, number of frames, frames per second.
VIEWS = ("down", "up", "side")
MOTIONS = {"idle": (0, 2, 1.6), "walk": (2, 4, 8.0), "use": (6, 3, 9.0)}
HOLE = (14, 12, 20)


def sheet(name):
    return pygame.image.load(ASSETS / f"{name}.png").convert_alpha()


class Sprites:
    """All pictures. Needs an open window, because they are converted to its format."""

    def __init__(self):
        sheets = {name: sheet(name) for name in
                  ("ground", "sand", "water", "decor", "items", "player")
                  + tuple({row["sheet"] for row in OBJECTS.values()})}
        self._ground, self._sand, self._water = (
            sheets[name] for name in ("ground", "sand", "water"))
        self.decor = [_cut(sheets["decor"], i * TILE, 0) for i in range(4)]
        self.items = {item: _cut(sheets["items"], i * 16, 0) for i, item in enumerate(ITEMS)}
        self.objects = {}
        for name, row in OBJECTS.items():
            x, y, width, height = row["region"]
            self.objects[name] = [_cut(sheets[row["sheet"]], x + i * width, y, width, height)
                                  for i in range(row.get("frames", 1))]
        self.faded = {}
        for name in filter(is_tree, OBJECTS):
            self.faded[name] = self.objects[name][0].copy()
            self.faded[name].set_alpha(102)
        self._player = {}
        for motion, (first, count, _) in MOTIONS.items():
            for row, view in enumerate(VIEWS):
                frames = [_cut(sheets["player"], (first + i) * 32, row * 32, 32, 32)
                          for i in range(count)]
                self._player[motion, view, False] = frames
                self._player[motion, view, True] = [
                    pygame.transform.flip(frame, True, False) for frame in frames]
        self._tiles = {}

    def ground(self, level, cell, time):
        """The ground tile of a cell, as it looks now."""
        surface = level.surface(cell)
        if surface == "hole":
            above = (cell[0], cell[1] - 1)
            return self._tile("hole", above in level.dug and level.surface(above) == "hole", 0)
        if surface == "water":
            return self._tile(surface, level.edge_mask(cell), int(time * 3) % WATER_FRAMES)
        if surface == "sand":
            return self._tile(surface, level.edge_mask(cell), level.dug.get(cell, 0))
        # Mostly the first column, which is plain, so the detailed ones stand out.
        columns = PLAIN_GROUND[surface][1]
        detail = max(0, (cell[0] * 7919 ^ cell[1] * 104729) % 10 - (10 - columns))
        return self._tile(surface, detail, level.dug.get(cell, 0))

    def player(self, player):
        x, y = player.facing
        frames = self._player[player.motion, "side" if x else "up" if y < 0 else "down", x < 0]
        return frames[int(player.clock * MOTIONS[player.motion][2]) % len(frames)]

    def _tile(self, surface, column, row):
        key = surface, column, row
        if key not in self._tiles:
            self._tiles[key] = self._make_tile(surface, column, row)
        return self._tiles[key]

    def _make_tile(self, surface, column, row):
        if surface == "hole":
            tile = pygame.Surface((TILE, TILE))
            tile.fill(HOLE)
            if not column:
                # The far wall of the hole, where it is not part of a bigger one.
                tile.fill((62, 46, 40), (0, 0, TILE, 4))
                tile.fill((36, 28, 32), (0, 4, TILE, 3))
            return tile
        if surface == "water":
            return _cut(self._water, column * TILE, row * TILE).convert()
        if surface == "sand":
            tile = _cut(self._sand, column * TILE, 0).convert()
        else:
            tile = _cut(self._ground, (PLAIN_GROUND[surface][0] + column) * TILE, 0).convert()
        if row:
            # The deeper, the darker.
            tile.fill([255 - 22 * row] * 3, special_flags=pygame.BLEND_RGB_MULT)
        return tile


def _cut(source, x, y, width=TILE, height=TILE):
    return source.subsurface((x, y, width, height)).copy()
