"""One level of the world as plain data, without pygame, so it can be generated, tested and
(later) saved on its own."""
from topdown.catalog import DIG_SECONDS, LAYERS, OBJECTS

# Clockwise from the top; edge_mask() counts on this order.
SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))


class MapData:
    def __init__(self, size):
        self.size = size
        self.ground = {}   # "grass", "sand", "water" or "cave" per cell, as generated
        self.dug = {}      # number of layers dug away per cell; untouched cells are left out
        self.objects = {}  # name in OBJECTS per cell; empty cells are left out
        self.decor = {}    # flowers and such per cell, as a column in decor.png
        self.spawn = (0, 0)
        # Levels with a sky follow the time of day; the others are always dark.
        self.has_sky = True

    def is_inside(self, cell):
        return 0 <= cell[0] < self.size[0] and 0 <= cell[1] < self.size[1]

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
        return (cell in self.dug and cell not in self.objects
                and self.surface(cell) == "hole")

    def is_solid(self, cell):
        """Whether the cell stops someone for now. Water does; outside the map is a wall."""
        return (not self.is_inside(cell) or self.ground[cell] == "water"
                or "body" in OBJECTS.get(self.objects.get(cell), ()))

    def can_mine(self, cell):
        return cell in self.objects and "seconds" in OBJECTS[self.objects[cell]]

    def can_dig(self, cell):
        """Whether the ground itself can be dug. What stands on it has to go first."""
        return (self.is_inside(cell) and cell not in self.objects
                and self.ground[cell] in LAYERS and self.surface(cell) != "hole")

    def can_place(self, cell):
        """Whether something can be put here. The ways in and out always stay free."""
        return (self.is_inside(cell) and self.ground[cell] != "water"
                and cell not in self.objects and self.portal_near(cell, 1) is None)

    def work_at(self, cell):
        """(seconds, item, amount) for mining or digging a cell, or None."""
        if self.can_mine(cell):
            row = OBJECTS[self.objects[cell]]
            return row["seconds"], row["drop"], row["amount"]
        if self.can_dig(cell):
            item = LAYERS[self.ground[cell]][self.dug.get(cell, 0)]
            return DIG_SECONDS[item], item, 1
        return None

    def put(self, cell, name):
        self.objects[cell] = name
        self.decor.pop(cell, None)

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
        """The closest cell to stand on, if possible just below the given one."""
        for near in cells_around(cell, max(self.size)):
            if near != cell and near not in self.objects and not (
                    self.is_solid(near) or self.is_hole(near)):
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
