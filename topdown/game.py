"""The rules of the game: turns input into mining, digging, placing and travelling. Draws
nothing and needs no window, so the tests can play it."""
import math
import random
from dataclasses import dataclass

from topdown.catalog import BLOCK_HEIGHT, ITEMS, OBJECTS, STARTER_ITEMS, TILE, is_tree
from topdown.map_data import BODY_HEIGHT, MAX_HEIGHT, cells_around
from topdown.mobs import Mobs
from topdown.player import BREATH_SECONDS, FALL_DAMAGE, MAX_HEALTH, SAFE_FALL, Player
from topdown.world import World

REACH = 2.6 * TILE
DAY_SECONDS = 240.0
CYCLE_SECONDS = 480.0
FADE_OUT, FADE_IN = 0.2, 0.25
FLATTEN_SECONDS = 0.25
ATTACK_SECONDS = 0.35
KNOCK = 150.0  # Pixels per second
RESPAWN_HEALTH = 60.0


@dataclass
class Controls:
    """What the player holds down in one frame."""
    direction: tuple = (0, 0)
    mouse: tuple = (0.0, 0.0)  # In the level, in pixels
    jump: bool = False  # Or swim up
    attack: bool = False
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
        # Digging shows the level from straight above, see _update_angle().
        self.flat = False
        self._was_down = False  # Whether the player last stood in a hole
        self.flatness = 0.0  # Follows flat, from 0 to 1
        self.curtain = 0.0  # How dark the screen is while travelling, from 0 to 1
        self.message, self.message_left = "", 0.0
        self.bursts = []
        self.arrivals = 0  # Goes up whenever the player is suddenly somewhere else
        # (cell, height of a bridge or None) under the mouse, if something can be done there
        self.target = None
        self.target_is_new = False  # Whether the target is a bridge that is still to be built
        self._trip = None  # Called when the screen is dark
        self._mining_spot, self._mining_time = None, 0.0
        # Whether the mouse button went down on bare ground. Otherwise holding it a little
        # too long after felling a tree would dig up the ground below.
        self._digging = False
        self._deeper = None  # Cell to dig deeper than the player stands, see _may_dig()
        # Not the same numbers as for the maps.
        self.mobs = Mobs(random.Random(seed + 500))
        self.peaceful = False
        self._attack_wait = 0.0
        self._fighting = False  # Whether the mouse button went down on a mob
        self.player.stand_on(self.level, self.level.spawn)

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
        if controls.jump:
            self.player.jump(self.level)
        self.player.update(self.level, controls.direction, delta, controls.jump)
        self.player.breathe(delta)
        self.world.level(0).grow(delta)
        self._update_attack(delta, controls)
        self._update_mining(delta, controls)
        self._update_angle()
        if not self.player.airborne and self._over_hole():
            self.fall()
        elif self.player.fallen:
            self._land_hard()
        if self.depth == 0 and not self.peaceful and not self.travelling:
            self._update_mobs(delta)
        if not self.player.health and not self.travelling:
            self.die()

    @property
    def is_night(self):
        """From when it is rather dark until it is rather light."""
        return DAY_SECONDS + 12 < self.time % CYCLE_SECONDS < CYCLE_SECONDS - 12

    def _update_mobs(self, delta):
        player = self.player
        hits, gone = self.mobs.update(self.level, player, self.is_night, delta)
        for mob in gone:
            self.bursts.append(Burst(mob.x, mob.y, (200, 200, 200)))
        for damage, x, y in hits:
            if player.hurt_left:
                continue  # A moment to get away
            player.hurt(damage)
            _knock(player, x, y)
            self.say(f"Ouch! -{damage} health")

    def _update_attack(self, delta, controls):
        """F hits the closest mob, a click the one below the mouse."""
        self._attack_wait = max(0.0, self._attack_wait - delta)
        near = self._mobs_in_reach()
        if controls.mine_started:
            self._fighting = self.mob_at(controls.mouse) in near
        if not controls.mine:
            self._fighting = False
        if near and not self._attack_wait and (controls.attack or self._fighting):
            self.attack(min(near, key=lambda mob: math.dist(
                (mob.x, mob.y), (self.player.x, self.player.y))))

    def _mobs_in_reach(self):
        player = self.player
        return [mob for mob in self.mobs.all if self.depth == 0 and abs(mob.z - player.z) < 2.5
                and math.dist((mob.x, mob.y), (player.x, player.y)) < REACH]

    def mob_at(self, at):
        """The mob whose picture is at a position, or None."""
        for mob in self.mobs.all if self.depth == 0 else ():
            high = 10 if mob.kind == "slime" else 24
            x, y = at[0] - mob.x, mob.y - at[1]
            if not self.flat:
                y -= max(0, mob.z) * BLOCK_HEIGHT
            if abs(x) < 9 and (-9 < y < 12 if self.flat else -4 < y < high):
                return mob
        return None

    def attack(self, mob):
        self._attack_wait = ATTACK_SECONDS
        self.player.face_towards(mob.x, mob.y)
        mob.hurt(1)
        _knock(mob, self.player.x, self.player.y)
        if not mob.health:
            self.mobs.all.remove(mob)
            self.bursts.append(Burst(mob.x, mob.y, (190, 60, 60)))

    def eat(self):
        """Eats the selected vegetable, or else any."""
        food = [item for item in (self.selected, *ITEMS)
                if "heals" in ITEMS[item] and self.inventory[item]]
        if not food or self.travelling:
            return False
        if self.player.health >= MAX_HEALTH:
            self.say("You are not hurt")
            return False
        self.inventory[food[0]] -= 1
        healed = ITEMS[food[0]]["heals"]
        self.player.health = min(MAX_HEALTH, self.player.health + healed)
        self.say(f"+{healed} health")
        return True

    def _land_hard(self):
        """Falling too far hurts, and can be the end."""
        damage = max(0.0, self.player.fallen - SAFE_FALL) * FALL_DAMAGE
        self.player.fallen = 0.0
        if not damage:
            return
        self.player.hurt(damage)
        self.say(f"Ouch! -{round(damage)} health")

    def die(self):
        """Back to the start, without the things that were carried."""
        def arrive():
            self.inventory = dict.fromkeys(self.inventory, 0)
            island = self.world.level(0)
            cell = island.spawn
            if cell in island.objects or cell in island.dug or cell in island.bridges:
                cell = island.free_cell_near(cell)
            self._arrive(0, cell)
            self.player.health = RESPAWN_HEALTH
            self.player.hurt_left = 0.0
            self.player.breath = BREATH_SECONDS
            self.mobs.all.clear()
            self.mobs.arrows.clear()
            self.say("You died and lost your items")

        self._leave(arrive)

    def _over_hole(self):
        """Whether the player is at the bottom of a hole, and not on a bridge over it."""
        cell = self.player.cell
        return self.level.is_hole(cell) and self.player.z <= self.level.height(cell)

    def _update_angle(self):
        """The view from straight above belongs to the hole: it ends when the player gets out,
        or walks away after digging from the edge."""
        if self.player.airborne:
            return  # Jumping in a hole is not getting out yet
        down = self.player.layer > 0
        if down:
            self.flat = True
        elif self._was_down or not any(near in self.level.dug
                                       for near in cells_around(self.player.cell, 2)):
            self.flat = False
        self._was_down = down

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
        fallen = self.player.fallen

        def arrive():
            self.world.land(depth, cell)
            self._arrive(depth, cell)
            # From the ceiling to the floor of the cave is one more block. Digging through from
            # the last layer stays safe, but falling in from the top of the hole does not.
            self.player.fallen = fallen + 1 + self.player.layer
            self.say("You fell into a cave")

        self._leave(arrive)

    def _leave(self, arrive):
        self.stop_mining()
        self._trip = arrive

    def _arrive(self, depth, cell):
        self.depth = depth
        self.arrivals += 1
        self.player.stand_on(self.level, cell)
        self.player.facing = (0, 1)
        self.bursts.clear()
        # Whoever lands in an old hole is still between its walls.
        self.flat = self.player.layer > 0
        self.flatness = float(self.flat)

    # Mining, digging and placing

    def in_reach(self, cell):
        return math.dist((self.player.x, self.player.y), center_of(cell)) <= REACH

    def cell_under(self, at):
        """The cell whose picture is at a position. Blocks and trees are taller than their cell
        and hide what is behind them, except from straight above."""
        column, row = cell_at(at)
        if self.flat:
            return column, row
        for down in range(MAX_HEIGHT, -1, -1):
            cell = column, row + down
            name = self.level.objects.get(cell)
            if is_tree(name):
                if down <= 2:
                    return cell
            elif name and at[1] >= cell[1] * TILE - self.level.height(cell) * BLOCK_HEIGHT:
                return cell
        return column, row

    def spot_at(self, at):
        """(cell, height) of what is at a position; the height only for a bridge, or None."""
        column, row = cell_at(at)
        for down in range(0 if self.flat else MAX_HEIGHT, -1, -1):
            cell = column, row + down
            for bottom in sorted(self.level.bridges.get(cell, ()), reverse=True):
                y = (cell[1] + 1) * TILE - at[1] - bottom * BLOCK_HEIGHT
                if self.flat or 0 <= y <= TILE + BLOCK_HEIGHT:
                    return cell, bottom
            if down and self.cell_under(at) == cell:
                return cell, None  # Hides what is further back
        return (column, row), None

    def spot_for_placing(self, at):
        """(cell, height) for what is placed with a click. Someone standing on blocks first of
        all builds on at the same height, next to a block: a bridge."""
        bottom = self.player.ground - 1
        if bottom >= 0:
            y = at[1] if self.flat else at[1] + self.player.ground * BLOCK_HEIGHT
            cell = cell_at((at[0], y))
            if self.can_place(cell, bottom):
                return cell, bottom
        cell, bridge = self.spot_at(at)
        return cell, None if bridge is None else bridge + 1

    def mine(self, cell, delta, bridge=None):
        """Works on what stands on a cell, or on its ground if it is empty, or on the bridge at
        a height. Call it every frame while the player keeps going."""
        level = self.level
        # What stands on a bridge goes first, or it would hang in the air.
        while bridge is not None and level.can_mine(cell, bridge + 1):
            bridge += 1
        work = level.work_at(cell, bridge)
        if not work or not self.in_reach(cell) or self.player.airborne:
            self.stop_mining()
            return
        if (cell, bridge) != self._mining_spot:
            self._mining_spot, self._mining_time = (cell, bridge), 0.0
        x, y = center_of(cell)
        self.player.using = True
        self.player.face_towards(x, y)
        self._mining_time += delta
        seconds, items = work
        if self._mining_time < seconds:
            return
        if level.can_mine(cell, bridge):
            level.take(cell, bridge)
        else:
            level.dig(cell)
            self.flat = True
        for item, amount in items.items():
            self.inventory[item] += amount
        self.say("  ".join(f"+{n} {ITEMS[item]['label']}" for item, n in items.items()))
        self.bursts.append(Burst(x, y, ITEMS[next(iter(items))]["color"]))
        self.stop_mining()

    def stop_mining(self):
        self._mining_spot, self._mining_time = None, 0.0
        self.player.using = False

    def progress(self):
        """How far the work on the target is, from 0 to 1."""
        if self.target is None or self.target != self._mining_spot:
            return 0.0
        return self._mining_time / self.level.work_at(*self.target)[0]

    def can_place(self, cell, bridge=None):
        """Whether the selected item can go on the ground of a cell, or at a height."""
        name = ITEMS[self.selected].get("places")
        if not name or not self.inventory[self.selected] or not self.in_reach(cell):
            return False
        if "ripe" in OBJECTS[name] and not (bridge is None and self.level.can_plant(cell)):
            return False
        solid, level = "body" in OBJECTS[name], self.level
        if bridge is None:
            if not level.can_place(cell) or not solid and level.is_hole(cell):
                return False
            bottom = level.height(cell)
        else:
            # On top of a bridge anything goes; next to one only a block holds.
            if not (cell in level.bridges and level.can_place_on_bridge(cell, bridge)
                    or solid and level.can_bridge(cell, bridge)):
                return False
            bottom = bridge
        return not (solid and self.player.covers(cell)
                    and bottom - BODY_HEIGHT < self.player.z < bottom + 1)

    def place(self, cell, bridge=None):
        if self.travelling or not self.can_place(cell, bridge):
            return False
        if self._mining_spot and cell == self._mining_spot[0]:
            self.stop_mining()  # Time spent on the ground does not count for the new block
        self.level.put(cell, ITEMS[self.selected]["places"], bridge)
        self.inventory[self.selected] -= 1
        return True

    def select(self, index):
        if 0 <= index < len(ITEMS):
            self.selected = list(ITEMS)[index]

    def select_next(self, step):
        self.select((list(ITEMS).index(self.selected) + step) % len(ITEMS))

    def _may_dig(self, cell):
        """Whether holding the button digs here. The side of a hole is only taken away down to
        where the player stands, so that it can be walked on; going deeper takes a new click."""
        layer = self.player.layer
        return self._digging and (
            not layer or cell in (self.player.cell, self._deeper)
            or self.level.dug.get(cell, 0) < layer)

    def _update_mining(self, delta, controls):
        level = self.level
        cell, bridge = self.spot_at(controls.mouse)
        on_ground = bridge is None and level.can_dig(cell)
        if controls.mine_started:
            self._digging = on_ground
            self._deeper = cell
            if level.dug.get(cell, 0) < self.player.layer:
                self._deeper = None
        if controls.mine and not self._fighting and (not on_ground or self._may_dig(cell)):
            self.mine(cell, delta, bridge)
        elif self.player.using:
            self.stop_mining()

        self.target, self.target_is_new = None, False
        spot = self.spot_for_placing(controls.mouse)
        if not controls.mine and spot[1] is not None and self.can_place(*spot) and (
                spot != (cell, None if bridge is None else bridge + 1)):
            self.target, self.target_is_new = spot, True
        elif level.can_mine(cell, bridge) or (
                level.can_dig(cell) and self.in_reach(cell) or self.can_place(cell)):
            self.target = cell, bridge


def _knock(body, x, y):
    """Pushes someone away from a position."""
    away = math.dist((body.x, body.y), (x, y)) or 1.0
    body.push = (body.x - x) / away * KNOCK, (body.y - y) / away * KNOCK


def cell_at(at):
    return int(at[0] // TILE), int(at[1] // TILE)


def center_of(cell):
    return (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE
