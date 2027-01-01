"""One level of the world as plain data, without pygame, so it can be generated, tested and
(later) saved on its own."""
import math

from topdown.catalog import (
    DIG_SECONDS, GROW_SECONDS, LAYERS, OBJECTS, RIPE_AMOUNT, WILD_SEEDS, is_block)

MAX_HEIGHT = 6  # Blocks above the ground that can be stacked
WATER_DEPTH = 3
BODY_HEIGHT = 1.7  # Blocks; the room that the player needs under a bridge
# Clockwise from the top; edge_mask() counts on this order.
SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))


class MapData:
    def __init__(self, size):
        self.size = size
        self.ground = {}   # "grass", "sand", "water" or "cave" per cell, as generated
        self.dug = {}      # number of layers dug away per cell; untouched cells are left out
        self.objects = {}  # name in OBJECTS per cell; empty cells are left out
        self.above = {}    # list of names stacked on the object, from the bottom up
        # Blocks with room below them, and what stands on those: {height of the bottom: name}
        self.bridges = {}
        self.crops = {}    # seconds that the plant on a cell has grown
        self.decor = {}    # flowers and such per cell, as a column in decor.png
        self.spawn = (0, 0)
        # Levels with a sky follow the time of day; the others are always dark.
        self.has_sky = True

    def is_inside(self, cell):
        return 0 <= cell[0] < self.size[0] and 0 <= cell[1] < self.size[1]

    def is_water(self, cell):
        return self.ground.get(cell) == "water"

    def surface(self, cell):
        """What the ground looks like now: as generated, or "dirt", "sand" or "stone" where a
        layer was dug away, or "hole" where the level below can be reached."""
        ground, dug = self.ground[cell], self.dug.get(cell, 0)
        if not dug:
            return ground
        layers = LAYERS[ground]
        return layers[dug] if dug < len(layers) else "hole"

    def is_hole(self, cell):
        """Whether someone on the cell falls through. A block on top closes the hole."""
        return (cell in self.dug and self.surface(cell) == "hole"
                and "body" not in OBJECTS.get(self.objects.get(cell), ()))

    def things(self, cell):
        """Everything that stands on the cell, from the bottom up."""
        if cell not in self.objects:
            return []
        return [self.objects[cell], *self.above.get(cell, ())]

    def top(self, cell):
        """Name of the highest thing on the cell, or None."""
        above = self.above.get(cell)
        return above[-1] if above else self.objects.get(cell)

    def height(self, cell):
        """Height of the stack on the ground of a cell, in blocks above the untouched ground;
        below zero in a hole or in water. Infinite for what nobody can get onto. Leaves out
        bridges."""
        if not self.is_inside(cell):
            return math.inf
        if self.ground[cell] == "water":
            return -WATER_DEPTH
        things = self.things(cell)
        if things and "body" in OBJECTS[things[0]] and not is_block(things[0]):
            return math.inf
        return sum(map(is_block, things)) - self.dug.get(cell, 0)

    def floor(self, cell, z):
        """What someone at a height stands on or falls to: a bridge, or the ground."""
        height = self.height(cell)
        return max((bottom + 1 for bottom, name in self.bridges.get(cell, {}).items()
                    if bottom + 1 <= z and is_block(name)),
                   default=height) if cell in self.bridges else height

    def ceiling(self, cell, z):
        """The lowest bridge above a height, or infinite."""
        return min((bottom for bottom, name in self.bridges.get(cell, {}).items()
                    if bottom >= z and is_block(name)), default=math.inf)

    def stops(self, cell, z):
        """Whether the cell has no room for someone with their feet at a height."""
        return self.floor(cell, z) > z or any(
            z - 1 < bottom < z + BODY_HEIGHT and is_block(name)
            for bottom, name in self.bridges.get(cell, {}).items())

    def is_solid(self, cell):
        """Whether nobody can stand on the cell for now."""
        return (not self.is_inside(cell) or self.ground[cell] == "water"
                or "body" in OBJECTS.get(self.objects.get(cell), ()))

    def can_mine(self, cell, bridge=None):
        """Whether the highest thing on the ground can be mined, or the bridge at a height."""
        if bridge is not None:
            return bridge in self.bridges.get(cell, ())
        return cell in self.objects and "seconds" in OBJECTS[self.top(cell)]

    def can_dig(self, cell):
        """Whether the ground itself can be dug. What stands on it has to go first."""
        return (self.is_inside(cell) and cell not in self.objects
                and self.ground[cell] in LAYERS and self.surface(cell) != "hole")

    def can_place(self, cell):
        """Whether something can be put here, on the ground or on a block. The ways in and out
        always stay free."""
        return (self.is_inside(cell) and self.ground[cell] != "water"
                and (cell not in self.objects or is_block(self.top(cell))
                     and self.height(cell) < MAX_HEIGHT)
                and self.height(cell) < self.ceiling(cell, -math.inf)
                and self.portal_near(cell, 1) is None)

    def can_bridge(self, cell, bottom):
        """Whether a block can float here, against the side of another one. Also over water."""
        if not self.is_inside(cell) or not 0 <= bottom < MAX_HEIGHT:
            return False
        name = self.objects.get(cell)
        if self.ground[cell] != "water" and (
                self.height(cell) > bottom
                or self.height(cell) == bottom and name and not is_block(self.top(cell))):
            return False
        return (bottom not in self.bridges.get(cell, ()) and self.portal_near(cell, 1) is None
                and any(self.has_block((cell[0] + x, cell[1] + y), bottom) for x, y in SIDES))

    def can_place_on_bridge(self, cell, bottom):
        return (bottom < MAX_HEIGHT and bottom not in self.bridges[cell]
                and is_block(self.bridges[cell].get(bottom - 1)))

    def has_block(self, cell, bottom):
        """Whether there is a block with its bottom at a height."""
        if is_block(self.bridges.get(cell, {}).get(bottom)):
            return True
        return is_block(self.objects.get(cell)) and (
            -self.dug.get(cell, 0) <= bottom < self.height(cell))

    def work_at(self, cell, bridge=None):
        """(seconds, {item: amount}) for mining or digging a cell, or None."""
        if self.can_mine(cell, bridge):
            row = OBJECTS[self.top(cell) if bridge is None else self.bridges[cell][bridge]]
            if "ripe" in row and self.ripeness(cell) == 1:
                return row["seconds"], {row["ripe"]: RIPE_AMOUNT, row["drop"]: RIPE_AMOUNT}
            return row["seconds"], {row["drop"]: row["amount"]}
        if bridge is None and self.can_dig(cell):
            item = LAYERS[self.ground[cell]][self.dug.get(cell, 0)]
            items = {item: 1}
            if self.decor.get(cell) in WILD_SEEDS:
                items[WILD_SEEDS[self.decor[cell]]] = 1
            return DIG_SECONDS[item], items
        return None

    def can_plant(self, cell):
        """Plants need grass or dirt, and the sky."""
        return (self.has_sky and self.is_inside(cell) and cell not in self.objects
                and self.surface(cell) in ("grass", "dirt"))

    def ripeness(self, cell):
        """How far a plant has grown, from 0 to 1."""
        return min(1.0, self.crops.get(cell, 0.0) / GROW_SECONDS)

    def grow(self, delta):
        for cell in self.crops:
            self.crops[cell] += delta

    def put(self, cell, name, bridge=None):
        """Puts something on the ground of a cell, on top of what is there already, or with its
        bottom at the height of a bridge."""
        if bridge is not None and bridge != self.height(cell):
            self.bridges.setdefault(cell, {})[bridge] = name
            return
        if cell in self.objects:
            self.above.setdefault(cell, []).append(name)
        else:
            self.objects[cell] = name
            if "ripe" in OBJECTS[name]:
                self.crops[cell] = 0.0
        self.decor.pop(cell, None)

    def take(self, cell, bridge=None):
        """Takes away the highest thing on the ground, or the bridge at a height."""
        if bridge is not None:
            del self.bridges[cell][bridge]
            if not self.bridges[cell]:
                del self.bridges[cell]
            return
        above = self.above.get(cell)
        if not above:
            del self.objects[cell]
            self.crops.pop(cell, None)
            return
        above.pop()
        if not above:
            del self.above[cell]

    def dig(self, cell):
        self.dug[cell] = self.dug.get(cell, 0) + 1
        self.decor.pop(cell, None)

    def portal_near(self, cell, distance):
        """The closest ladder or cave mouth at most this many cells away, or None."""
        for near in cells_around(cell, distance):
            if "leads" in OBJECTS.get(self.objects.get(near), ()):
                return near
        return None

    def free_cell_near(self, cell):
        """The closest cell to stand on, if possible just below the given one. Not one that
        was dug: its sides would keep the player in."""
        for near in cells_around(cell, max(self.size)):
            if (near != cell and near not in self.objects and near not in self.dug
                    and near not in self.bridges
                    and not self.is_solid(near)):
                return near
        return cell

    def is_passable(self, cell):
        """Whether the player can ever get onto the cell, mining it free if needed."""
        return (self.is_inside(cell) and self.ground[cell] != "water"
                and (not self.is_solid(cell) or self.can_mine(cell)))

    def edge_mask(self, cell):
        """Which sides (N1 E2 S4 W8) have other ground than this cell; picks the shore tile."""
        own, mask = self.surface(cell), 0
        for i, (x, y) in enumerate(SIDES):
            side = (cell[0] + x, cell[1] + y)
            near = self.surface(side) if side in self.ground else own
            # Sand only gives way to grass: the water tile draws the shore between the two,
            # and dug ground has a straight edge.
            if near != own and not (own == "sand" and near != "grass"):
                mask |= 1 << i
        return mask


def cells_around(cell, distance):
    """The cell and those around it, ring by ring; below comes first within a ring."""
    yield cell
    for ring in range(1, distance + 1):
        cells = [(x, y) for y in range(-ring, ring + 1) for x in range(-ring, ring + 1)
                 if max(abs(x), abs(y)) == ring]
        cells.sort(key=lambda c: (c[0] ** 2 + c[1] ** 2, -c[1], c[0]))
        for x, y in cells:
            yield cell[0] + x, cell[1] + y
