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
# The part of a picture that is seen from straight above: the crown of a tree, or the 16x16
# top of a block. What is not listed is as high as a block.
CROWN = (0, 0, 32, 35)
TOPS = {"torch": (0, 6, 16, 12), "cave_mouth": (0, 0, 48, 40), "ladder": (0, 0, 16, 16),
        "lettuce_crop": (0, 12, 16, 16), "tomato_crop": (0, 10, 16, 16)}
# Quarter turns from facing down, counterclockwise.
TURNS = {(0, 1): 0, (1, 0): 1, (0, -1): 2, (-1, 0): 3}


def sheet(name):
    return pygame.image.load(ASSETS / f"{name}.png").convert_alpha()


class Sprites:
    """All pictures. Needs an open window, because they are converted to its format."""

    def __init__(self):
        sheets = {name: sheet(name) for name in
                  ("ground", "sand", "water", "decor", "items")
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
        # The same things from straight above.
        self.tops = {name: [frame.subsurface(CROWN if is_tree(name) else
                                             TOPS.get(name, (0, 0, TILE, TILE)))
                            for frame in frames] for name, frames in self.objects.items()}
        self.faded = {name: _fade(frames[0]) for name, frames in self.objects.items()}
        self.faded_tops = {name: _fade(self.tops[name][0]) for name in filter(is_tree, OBJECTS)}
        self._people = {kind: _people(sheet(kind), sheet(f"{kind}_above"))
                        for kind in ("player", "zombie", "skeleton")}
        slime = sheet("slime")
        self._slime = [_cut(slime, i * 16, 0) for i in range(2)]
        self._tiles = {}

    def ground(self, level, cell, time, from_above=False):
        """The ground tile of a cell, as it looks now. From above, holes show no wall."""
        surface = level.surface(cell)
        if surface == "hole":
            above = (cell[0], cell[1] - 1)
            return self._tile("hole", from_above or (
                above in level.dug and level.surface(above) == "hole"), 0)
        if surface == "water":
            return self._tile(surface, level.edge_mask(cell), int(time * 3) % WATER_FRAMES)
        if surface == "sand":
            return self._tile(surface, level.edge_mask(cell), level.dug.get(cell, 0))
        # Mostly the first column, which is plain, so the detailed ones stand out.
        columns = PLAIN_GROUND[surface][1]
        detail = max(0, (cell[0] * 7919 ^ cell[1] * 104729) % 10 - (10 - columns))
        return self._tile(surface, detail, level.dug.get(cell, 0))

    def block_top(self, name, depth):
        """The top of a block that is that many layers below the ground around it."""
        key = name, depth, None
        if key not in self._tiles:
            tile = self.tops[name][0].convert()
            tile.fill([255 - 22 * depth] * 3, special_flags=pygame.BLEND_RGB_MULT)
            self._tiles[key] = tile
        return self._tiles[key]

    def body(self, body, from_above=False):
        """The player or a mob, as they are now."""
        kind = getattr(body, "kind", "player")
        if kind == "slime":
            return self._slime[body.airborne]
        people, (x, y) = self._people[kind], body.facing
        if from_above:
            frames = people[body.motion, body.facing]
        else:
            view = "side" if x else "up" if y < 0 else "down"
            frames = people[body.motion, view, x < 0]
        return frames[int(body.clock * MOTIONS[body.motion][2]) % len(frames)]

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


def _people(tilted, above):
    """Pictures of someone: by motion, view and mirrored, and by motion and facing from above."""
    people = {}
    for motion, (first, count, _) in MOTIONS.items():
        for row, view in enumerate(VIEWS):
            frames = [_cut(tilted, (first + i) * 32, row * 32, 32, 32) for i in range(count)]
            people[motion, view, False] = frames
            people[motion, view, True] = [
                pygame.transform.flip(frame, True, False) for frame in frames]
        for facing, turns in TURNS.items():
            people[motion, facing] = [pygame.transform.rotate(
                _cut(above, (first + i) * 32, 0, 32, 32), turns * 90) for i in range(count)]
    return people


def _fade(picture):
    picture = picture.copy()
    picture.set_alpha(102)
    return picture


def _cut(source, x, y, width=TILE, height=TILE):
    return source.subsurface((x, y, width, height)).copy()
