"""The player walks in eight directions. The position is at the feet, which decides whether
they are drawn in front of or behind things."""
import math

from topdown.catalog import OBJECTS, TILE

SPEED = 84.0
FEET_RADIUS = 5.0
FEET_UP = 2.0  # The feet are a circle, this far above the position


class Player:
    def __init__(self):
        self.x = self.y = 0.0
        self.facing = (0, 1)
        self.using = False  # Set while working on a block: stands still and swings the tool
        self.moving = False
        self.clock = 0.0  # Seconds in the current animation

    def stand_on(self, cell):
        self.x, self.y = (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE
        self.moving = False

    @property
    def cell(self):
        return int(self.x // TILE), int((self.y - FEET_UP) // TILE)

    def update(self, level, direction, delta):
        motion = self.motion
        x, y = (0, 0) if self.using else direction
        before = self.x, self.y
        length = math.hypot(x, y)
        if length:
            # Diagonals must not be faster.
            self.x += x / length * SPEED * delta
            self.y += y / length * SPEED * delta
            self._face_along(x / length, y / length)
            self._push_out(level)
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

    def _push_out(self, level):
        """Moves the feet out of solid things, which also slides them around corners."""
        column, row = self.cell
        # Two cells away, because the cave mouth is three wide.
        near = [body for y in range(row - 1, row + 2) for x in range(column - 2, column + 3)
                if (body := solid_rect(level, (x, y)))]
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


def solid_rect(level, cell):
    """(left, top, right, bottom) of the solid part of a cell, or None."""
    if not level.is_solid(cell):
        return None
    width, height = OBJECTS.get(level.objects.get(cell), {}).get("body", (TILE, TILE))
    x, y = (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE
    return x - width / 2, y - height / 2, x + width / 2, y + height / 2
