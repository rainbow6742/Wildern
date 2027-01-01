"""All levels of one world: the island is level 0, with caves below it without end."""
from topdown import map_generator
from topdown.catalog import OBJECTS
from topdown.map_data import cells_around


class World:
    def __init__(self, seed):
        self.seed = seed
        self.levels = [map_generator.island(seed)]
        self.mouth = next(cell for cell, name in self.levels[0].objects.items()
                          if name == "cave_mouth")

    def level(self, depth):
        """Caves are made when somebody first goes there."""
        while len(self.levels) <= depth:
            below = len(self.levels)
            self.levels.append(map_generator.cave(
                self.seed, below, self.mouth if below == 1 else None))
        return self.levels[depth]

    def land(self, depth, cell):
        """Makes room where someone falls in, with a ladder close by so they can get back."""
        level = self.level(depth)
        for near in cells_around(cell, 1):
            name = level.objects.get(near)
            if name != "bedrock" and "body" in OBJECTS.get(name, ()):
                del level.objects[near]
                level.above.pop(near, None)
        if level.portal_near(cell, 2) is None:
            # Preferably behind the player, where it does not hide them.
            for near in ((cell[0], cell[1] - 1), *cells_around(cell, 1)):
                if near != cell and near not in level.objects and (
                        near not in level.bridges and not level.is_hole(near)):
                    level.put(near, "ladder")
                    break
