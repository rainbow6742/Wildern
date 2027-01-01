"""Slimes by day, zombies and skeletons by night. They live on the island, come out of sight of
the player and go when their time is over."""
import math
from dataclasses import dataclass

from topdown.catalog import TILE
from topdown.player import FALL_DAMAGE, SAFE_FALL, Body

#   at          time of day when they are about
#   most, every  how many there can be, and the seconds until the next one comes
#   sees        how close the player has to be, in cells
#   far         skeletons stop at this distance and shoot, in cells
MOBS = {
    "slime": {"at": "day", "most": 7, "every": 6.0, "health": 3, "damage": 8, "speed": 46.0,
              "sees": 8},
    "zombie": {"at": "night", "most": 8, "every": 7.0, "health": 5, "damage": 10,
               "speed": 42.0, "sees": 14},
    "skeleton": {"at": "night", "most": 4, "every": 10.0, "health": 4, "damage": 8,
                 "speed": 48.0, "sees": 13, "far": 6},
}
NEAREST, FURTHEST = 17, 24  # Cells from the player where they come; just out of sight
GONE = 40  # Cells from the player where they are forgotten
TOUCH = 12.0  # Pixels
HIT_SECONDS, SHOT_SECONDS = 1.0, 2.2
ARROW_SPEED, ARROW_SECONDS = 130.0, 1.6
MOB_HEALTH = 20.0  # Fall damage of the player is out of 100, mobs have about 5


@dataclass
class Arrow:
    x: float
    y: float
    z: float
    dx: float  # Direction, one long
    dy: float
    damage: float
    age: float = 0.0

    def update(self, level, delta):
        """Returns whether it still flies."""
        self.age += delta
        self.x += self.dx * ARROW_SPEED * delta
        self.y += self.dy * ARROW_SPEED * delta
        cell = int(self.x // TILE), int(self.y // TILE)
        bottom = math.floor(self.z)
        return (self.age < ARROW_SECONDS and level.is_inside(cell)
                and level.height(cell) <= self.z and not level.has_block(cell, bottom))


class Mob(Body):
    def __init__(self, kind, rng):
        super().__init__()
        self.kind = kind
        self.speed = MOBS[kind]["speed"]
        self.health = self.max_health = MOBS[kind]["health"]
        self.wait = rng.random()  # Seconds until the next hit or shot
        self._rng = rng
        self._way = (0, 0)  # Where it strolls or steps aside to
        self._way_left = 0.0
        self._rest = rng.random()  # Slimes sit between their hops

    def act(self, level, player, delta):
        """Moves, and returns an Arrow if it shoots one."""
        self.wait = max(0.0, self.wait - delta)
        x, y = player.x - self.x, player.y - self.y
        away = math.hypot(x, y) or 1.0
        row, shot = MOBS[self.kind], None
        sees = away < row["sees"] * TILE
        direction = x / away, y / away
        self._way_left -= delta
        if self._way_left > 0:
            direction = self._way
        elif not sees:
            angle = self._rng.random() * math.tau
            self._way = self._rng.choice([(0, 0), (math.cos(angle), math.sin(angle))])
            self._way_left = self._rng.uniform(1, 3)
            direction = self._way
        elif "far" in row and away < row["far"] * TILE:
            # Keeps its distance, and shoots from there.
            direction = (-x / away, -y / away) if away < row["far"] * TILE / 2 else (0, 0)
            if not self.wait:
                self.wait = SHOT_SECONDS
                shot = Arrow(self.x, self.y - 2, self.z + 1, x / away, y / away, row["damage"])
        if self.kind == "slime":
            direction = self._hop(level, direction, delta)
        self.update(level, direction, delta, floating=True)
        if direction != (0, 0) and not self.moving and not self.airborne:
            # Something is in the way: over it, and if that does not help, around it.
            self.jump(level)
            if self._way_left <= 0 and self._rng.random() < 0.2:
                side = self._rng.choice((1, -1))
                self._way, self._way_left = (-direction[1] * side, direction[0] * side), 0.7
        if sees and direction == (0, 0):
            self.face_towards(player.x, player.y)
        return shot

    def touches(self, player):
        return (math.dist((self.x, self.y), (player.x, player.y)) < TOUCH
                and abs(self.z - player.z) < 1.5)

    def _hop(self, level, direction, delta):
        if self.airborne or self.swimming:
            return direction
        self._rest -= delta
        if self._rest <= 0 and direction != (0, 0):
            self._rest = self._rng.uniform(0.3, 0.8)
            self.jump(level)
            return direction
        return 0, 0


def fall_damage(mob):
    return max(0.0, mob.fallen - SAFE_FALL) * FALL_DAMAGE / MOB_HEALTH


class Mobs:
    """All mobs of the island, and their arrows."""

    def __init__(self, rng):
        self.all, self.arrows = [], []
        self._rng = rng
        self._next = {kind: row["every"] / 2 for kind, row in MOBS.items()}

    def update(self, level, player, night, delta):
        """Returns the damage to the player, as a list of (damage, x, y of where it is from),
        and the mobs that went away by themselves."""
        hits, gone = [], []
        for mob in self.all:
            arrow = mob.act(level, player, delta)
            if arrow:
                self.arrows.append(arrow)
            if mob.fallen:
                mob.hurt(fall_damage(mob))
                mob.fallen = 0.0
            far = math.dist((mob.x, mob.y), (player.x, player.y)) > GONE * TILE
            if (far or not mob.health or MOBS[mob.kind]["at"] != ("night" if night else "day")
                    or level.is_hole(mob.cell) and mob.z <= level.height(mob.cell)):
                gone.append(mob)
            elif not mob.wait and "far" not in MOBS[mob.kind] and mob.touches(player):
                mob.wait = HIT_SECONDS
                hits.append((MOBS[mob.kind]["damage"], mob.x, mob.y))
        self.all = [mob for mob in self.all if mob not in gone]
        flying = []
        for arrow in self.arrows:
            if not arrow.update(level, delta):
                continue
            if (math.dist((arrow.x, arrow.y), (player.x, player.y - 2)) < 8
                    and -0.2 < arrow.z - player.z < 2):
                hits.append((arrow.damage, arrow.x - arrow.dx * 9, arrow.y - arrow.dy * 9))
            else:
                flying.append(arrow)
        self.arrows = flying
        for kind, row in MOBS.items():
            if row["at"] == ("night" if night else "day"):
                self._next[kind] -= delta
                if self._next[kind] <= 0:
                    self._next[kind] = row["every"]
                    if sum(mob.kind == kind for mob in self.all) < row["most"]:
                        self._come(level, player, kind)
        return hits, gone

    def add(self, level, kind, cell):
        mob = Mob(kind, self._rng)
        mob.stand_on(level, cell)
        self.all.append(mob)
        return mob

    def _come(self, level, player, kind):
        for _ in range(20):
            angle = self._rng.random() * math.tau
            away = self._rng.uniform(NEAREST, FURTHEST)
            cell = (player.cell[0] + round(math.cos(angle) * away),
                    player.cell[1] + round(math.sin(angle) * away))
            if level.is_inside(cell) and not (
                    level.is_solid(cell) or cell in level.objects or cell in level.dug
                    or cell in level.bridges):
                self.add(level, kind, cell)
                return
