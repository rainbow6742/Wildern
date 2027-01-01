"""The rules of the game: turns input into mining, digging, placing and travelling. Draws
nothing and needs no window, so the tests can play it."""
import math
from dataclasses import dataclass

from topdown.catalog import ITEMS, OBJECTS, STARTER_ITEMS, TILE, is_tree
from topdown.player import Player
from topdown.world import World

REACH = 2.6 * TILE
DAY_SECONDS = 240.0
CYCLE_SECONDS = 480.0
FADE_OUT, FADE_IN = 0.2, 0.25
FLATTEN_SECONDS = 0.25


@dataclass
class Controls:
    """What the player holds down in one frame."""
    direction: tuple = (0, 0)
    mouse: tuple = (0.0, 0.0)  # In the level, in pixels
    mine: bool = False
    mine_started: bool = False  # Only in the frame in which the button goes down


@dataclass
class Burst:
    """Bits flying off something that was mined."""
    x: float
    y: float
    color: tuple
    age: float = 0.0


class Game:
    def __init__(self, seed):
        self.world = World(seed)
        self.depth = 0
        self.player = Player()
        self.inventory = {item: STARTER_ITEMS.get(item, 0) for item in ITEMS}
        self.selected = "planks"
        self.time = 20.0  # Seconds since the first sunrise
        # Digging turns the picture into a flat map, until the player gets to another level.
        self.flat = False
        self.flatness = 0.0  # Follows flat, from 0 to 1
        self.curtain = 0.0  # How dark the screen is while travelling, from 0 to 1
        self.message, self.message_left = "", 0.0
        self.bursts = []
        self.target = None  # Cell under the mouse, if something can be done there
        self._trip = None  # Called when the screen is dark
        self._mining_cell, self._mining_time = None, 0.0
        # Whether the mouse button went down on bare ground. Otherwise holding it a little
        # too long after felling a tree would dig up the ground below.
        self._digging = False
        self.player.stand_on(self.level.spawn)

    @property
    def level(self):
        return self.world.level(self.depth)

    @property
    def travelling(self):
        return self._trip is not None

    def update(self, delta, controls):
        self.time += delta
        self.message_left = max(0.0, self.message_left - delta)
        for burst in self.bursts:
            burst.age += delta
        self.bursts = [burst for burst in self.bursts if burst.age < 0.45]
        step = delta / FLATTEN_SECONDS
        self.flatness = min(1.0, self.flatness + step) if self.flat else max(
            0.0, self.flatness - step)
        if self.travelling:
            self.curtain += delta / FADE_OUT
            if self.curtain >= 1.0:
                self.curtain = 1.0
                trip, self._trip = self._trip, None
                trip()
            self.target = None
            return
        self.curtain = max(0.0, self.curtain - delta / FADE_IN)
        self.player.update(self.level, controls.direction, delta)
        self._update_mining(delta, controls)
        if self.level.is_hole(self.player.cell):
            self.fall()

    def say(self, message):
        self.message, self.message_left = message, 2.0

    # Travelling

    def portal(self):
        """The ladder or cave mouth within reach, or None."""
        player = self.player
        cell = self.level.portal_near(player.cell, 2)
        if cell and math.dist((player.x, player.y), center_of(cell)) < 1.9 * TILE:
            return cell
        return None

    def portal_label(self):
        cell = self.portal()
        if not cell:
            return ""
        down = OBJECTS[self.level.objects[cell]]["leads"] > 0
        return "enter the cave" if down else "climb up"

    def travel(self):
        """Goes through the cave mouth or up the ladder."""
        cell = self.portal()
        if cell and not self.travelling:
            depth = self.depth + OBJECTS[self.level.objects[cell]]["leads"]

            def arrive():
                self._arrive(depth, self.world.level(depth).free_cell_near(cell))

            self._leave(arrive)

    def fall(self):
        """Drops through the hole the player stands on, to the same cell one level down."""
        cell, depth = self.player.cell, self.depth + 1

        def arrive():
            self.world.land(depth, cell)
            self._arrive(depth, cell)
            self.say("You fell into a cave")

        self._leave(arrive)

    def _leave(self, arrive):
        self.stop_mining()
        self._trip = arrive

    def _arrive(self, depth, cell):
        self.depth = depth
        self.player.stand_on(cell)
        self.player.facing = (0, 1)
        self.bursts.clear()
        self.flat, self.flatness = False, 0.0

    # Mining, digging and placing

    def in_reach(self, cell):
        return math.dist((self.player.x, self.player.y), center_of(cell)) <= REACH

    def cell_for_mining(self, at):
        """The cell a click is meant for. Trees are taller than their cell, so the whole tree
        counts, except on the flat map."""
        cell = cell_at(at)
        if cell not in self.level.objects and not self.flat:
            for down in (1, 2):
                below = (cell[0], cell[1] + down)
                if is_tree(self.level.objects.get(below)):
                    return below
        return cell

    def mine(self, cell, delta):
        """Works on what stands on a cell, or on its ground if it is empty. Call it every
        frame while the player keeps going."""
        level = self.level
        work = level.work_at(cell)
        if not work or not self.in_reach(cell):
            self.stop_mining()
            return
        if cell != self._mining_cell:
            self._mining_cell, self._mining_time = cell, 0.0
        x, y = center_of(cell)
        self.player.using = True
        self.player.face_towards(x, y)
        self._mining_time += delta
        seconds, item, amount = work
        if self._mining_time < seconds:
            return
        if level.can_mine(cell):
            del level.objects[cell]
        else:
            level.dig(cell)
            self.flat = True
        self.inventory[item] += amount
        self.say(f"+{amount} {ITEMS[item]['label']}")
        self.bursts.append(Burst(x, y, ITEMS[item]["color"]))
        self.stop_mining()

    def stop_mining(self):
        self._mining_cell, self._mining_time = None, 0.0
        self.player.using = False

    def progress(self):
        """How far the work on the target is, from 0 to 1."""
        if self.target is None or self.target != self._mining_cell:
            return 0.0
        return self._mining_time / self.level.work_at(self.target)[0]

    def can_place(self, cell):
        name = ITEMS[self.selected].get("places")
        return bool(name and self.inventory[self.selected] and self.in_reach(cell)
                    and self.level.can_place(cell)
                    and not ("body" in OBJECTS[name] and self.player.covers(cell)))

    def place(self, cell):
        if self.travelling or not self.can_place(cell):
            return False
        if cell == self._mining_cell:
            self.stop_mining()  # Time spent on the ground does not count for the new block
        self.level.put(cell, ITEMS[self.selected]["places"])
        self.inventory[self.selected] -= 1
        return True

    def select(self, index):
        if 0 <= index < len(ITEMS):
            self.selected = list(ITEMS)[index]

    def select_next(self, step):
        self.select((list(ITEMS).index(self.selected) + step) % len(ITEMS))

    def _update_mining(self, delta, controls):
        level, cell = self.level, self.cell_for_mining(controls.mouse)
        if controls.mine_started:
            self._digging = level.can_dig(cell)
        if controls.mine and (self._digging or not level.can_dig(cell)):
            self.mine(cell, delta)
        elif self.player.using:
            self.stop_mining()
        if not level.can_mine(cell):
            cell = cell_at(controls.mouse)
            if not (level.can_dig(cell) and self.in_reach(cell) or self.can_place(cell)):
                cell = None
        self.target = cell


def cell_at(at):
    return int(at[0] // TILE), int(at[1] // TILE)


def center_of(cell):
    return (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE
