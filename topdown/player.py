"""The player walks in eight directions. The position is at the feet, which decides whether
they are drawn in front of or behind things. Heights are in blocks, see MapData.height()."""
import math

from topdown.catalog import OBJECTS, TILE
from topdown.map_data import BODY_HEIGHT

SPEED = 84.0
FEET_RADIUS = 5.0
GRAVITY = 48.0  # Blocks per second, per second
JUMP_HEIGHT = 1.5
JUMP_SPEED = math.sqrt(2 * GRAVITY * JUMP_HEIGHT)
MAX_HEALTH = 100.0
HEALING = 1.0  # Health per second
SAFE_FALL = 3.0  # Blocks; a jump from a stack of one is still safe
FALL_DAMAGE = 25.0  # Health per block after that
HURT_SECONDS = 0.5
FEET_UP = 2.0  # The feet are a circle, this far above the position


class Player:
    def __init__(self):
        self.x = self.y = 0.0
        self.facing = (0, 1)
        self.z = 0.0  # Height of the feet; everything higher is a wall
        self.ground = 0  # Height of what is below the feet
        self.rise = 0.0  # Speed upwards
        self.peak = 0.0  # Highest point since the feet left the ground
        self.fallen = 0.0  # Blocks fallen to where the feet just landed; the game resets it
        self.health = MAX_HEALTH
        self.hurt_left = 0.0  # Seconds that the player still shows being hurt
        self.using = False  # Set while working on a block: stands still and swings the tool
        self.moving = False
        self.clock = 0.0  # Seconds in the current animation

    def stand_on(self, level, cell):
        self.x, self.y = (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE
        self.z = self.ground = level.floor(cell, math.inf)
        self.rise = self.fallen = 0.0
        self.peak = self.z
        self.moving = False

    def hurt(self, damage):
        self.health = max(0.0, self.health - damage)
        self.hurt_left = HURT_SECONDS

    def jump(self, level):
        self.ground = level.floor(self.cell, self.z)  # It may have been dug away only just now
        if not (self.airborne or self.using):
            self.rise = JUMP_SPEED

    @property
    def airborne(self):
        return self.z > self.ground or self.rise > 0

    @property
    def layer(self):
        """How many layers down in a hole the ground below the feet is."""
        return max(0, -self.ground)

    @property
    def cell(self):
        return int(self.x // TILE), int((self.y - FEET_UP) // TILE)

    def update(self, level, direction, delta):
        motion = self.motion
        self.health = min(MAX_HEALTH, self.health + HEALING * delta)
        self.hurt_left = max(0.0, self.hurt_left - delta)
        self._rise_or_fall(level, delta)
        self._push_out(level)
        x, y = (0, 0) if self.using else direction
        before = self.x, self.y
        length = math.hypot(x, y)
        if length:
            # Diagonals must not be faster.
            self.x += x / length * SPEED * delta
            self.y += y / length * SPEED * delta
            self._face_along(x / length, y / length)
            self._push_out(level)
            if level.stops(self.cell, self.z):  # Nobody is ever moved into a wall
                self.x, self.y = before
            self.ground = level.floor(self.cell, self.z)
        # Walking against a wall should not look like walking.
        self.moving = math.dist(before, (self.x, self.y)) > 8 * delta
        self.clock = self.clock + delta if self.motion == motion else 0.0

    @property
    def motion(self):
        return "use" if self.using else "walk" if self.moving else "idle"

    def face_towards(self, x, y):
        x, y = x - self.x, y - self.y
        if abs(x) > abs(y):
            self.facing = (1 if x > 0 else -1, 0)
        elif y:
            self.facing = (0, 1 if y > 0 else -1)

    def covers(self, cell):
        """Whether the feet are partly on the cell; nothing solid can be placed there."""
        left, top, y = cell[0] * TILE, cell[1] * TILE, self.y - FEET_UP
        return (left - FEET_RADIUS < self.x < left + TILE + FEET_RADIUS
                and top - FEET_RADIUS < y < top + TILE + FEET_RADIUS)

    def _face_along(self, x, y):
        # On a diagonal, keep facing the same way while that is still part of the movement.
        if self.facing[0] * x + self.facing[1] * y > 0.3:
            return
        self.facing = ((1 if x > 0 else -1, 0) if abs(x) >= abs(y)
                       else (0, 1 if y > 0 else -1))

    def _rise_or_fall(self, level, delta):
        self.ground = level.floor(self.cell, self.z)
        if not self.airborne:
            self.peak = self.z
            return
        highest = max(self.z, level.ceiling(self.cell, self.z) - BODY_HEIGHT)
        self.z += self.rise * delta - GRAVITY / 2 * delta ** 2
        self.rise -= GRAVITY * delta
        if self.z > highest:  # The head bumps into a bridge
            self.z, self.rise = highest, 0.0
        self.peak = max(self.peak, self.z)
        if self.z <= self.ground:
            self.z, self.rise = self.ground, 0.0
            self.fallen = self.peak - self.z

    def _push_out(self, level):
        """Moves the feet out of solid things, which also slides them around corners."""
        column, row = self.cell
        # Two cells away, because the cave mouth is three wide.
        near = [body for y in range(row - 1, row + 2) for x in range(column - 2, column + 3)
                if (body := solid_rect(level, (x, y), self.z))]
        for _ in range(2):
            for left, top, right, bottom in near:
                y = self.y - FEET_UP
                away_x = self.x - min(max(self.x, left), right)
                away_y = y - min(max(y, top), bottom)
                away = math.hypot(away_x, away_y)
                if 0 < away < FEET_RADIUS:
                    push = FEET_RADIUS / away - 1
                    self.x += away_x * push
                    self.y += away_y * push


def solid_rect(level, cell, z):
    """(left, top, right, bottom) of the part of a cell that stops someone at a height, or
    None."""
    if not level.stops(cell, z):
        return None
    width, height = TILE, TILE
    if -level.dug.get(cell, 0) <= z and level.floor(cell, z) > z:
        # Not the ground itself, but what stands on it, which can be smaller
        width, height = OBJECTS.get(level.objects.get(cell), {}).get("body", (TILE, TILE))
    x, y = (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE
    return x - width / 2, y - height / 2, x + width / 2, y + height / 2
