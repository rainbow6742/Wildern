"""Draws a level: at a tilt (2.5D), with things standing on the ground and hiding each other,
or as a flat map, seen straight from above."""
import math
import random

import pygame

from topdown import lights
from topdown.catalog import OBJECTS, TILE, is_tree
from topdown.game import center_of
from topdown.sprites import HOLE

# The size of the picture, before it is enlarged to the size of the window.
SIZE = (480, 270)
LIGHT_RADIUS, GLOW_RADIUS = 72, 64
# A faint glow, so that a cave is never completely black around the player.
GLOW = (92, 92, 115)
MAP_GROUND = {"grass": (106, 168, 76), "sand": (222, 201, 134), "water": (70, 142, 196),
              "cave": (88, 82, 88), "dirt": (132, 92, 58), "stone": (104, 104, 112),
              "hole": HOLE}


class Camera:
    """The top left of the picture in the level. Follows a point, and stays on the level."""

    def __init__(self):
        self.x = self.y = 0.0

    def follow(self, level, x, y, part=1.0):
        x = min(max(0, x - SIZE[0] / 2), level.size[0] * TILE - SIZE[0])
        y = min(max(0, y - SIZE[1] / 2), level.size[1] * TILE - SIZE[1])
        self.x += (x - self.x) * part
        self.y += (y - self.y) * part

    @property
    def corner(self):
        return round(self.x), round(self.y)


class View:
    def __init__(self, sprites):
        self.sprites = sprites
        self.canvas = pygame.Surface(SIZE).convert()
        self._map = pygame.Surface(SIZE).convert()

    def draw_game(self, game, camera):
        """The whole picture, except for the texts on top."""
        level, player = game.level, game.player
        tint = lights.sky_color(game.time) if level.has_sky else lights.CAVE_COLOR
        if game.flatness < 1:
            self._draw_tilted(self.canvas, level, camera, game.time, player)
        if game.flatness > 0:
            self._draw_flat(self._map, level, camera, player)
            self._map.set_alpha(round(255 * game.flatness))
            self.canvas.blit(self._map, (0, 0))
        self._draw_bursts(game.bursts, camera)
        self._draw_marker(game, camera)
        self._shine(level, camera, tint, player)
        return self.canvas

    def draw_level(self, level, camera, time):
        """Only the level, for behind the title."""
        self._draw_tilted(self.canvas, level, camera, time)
        self._shine(level, camera, lights.sky_color(time))
        return self.canvas

    def _draw_tilted(self, canvas, level, camera, time, player=None):
        sprites, objects = self.sprites, level.objects
        left, top = camera.corner
        for cell in visible(level, camera):
            at = cell[0] * TILE - left, cell[1] * TILE - top
            canvas.blit(sprites.ground(level, cell, time), at)
            if cell in level.decor:
                canvas.blit(sprites.decor[level.decor[cell]], at)
        waiting = player
        row = None
        # Row by row from the back; two more, because trees from below reach into view.
        for cell in visible(level, camera, 2):
            if cell[1] != row:
                row = cell[1]
                if waiting and waiting.y < (row + 0.5) * TILE:
                    self._draw_player(canvas, waiting, left, top)
                    waiting = None
            name = objects.get(cell)
            if not name:
                continue
            frames = sprites.objects[name]
            picture = frames[int(time * 8) % len(frames)]
            if player and is_tree(name) and _hides(cell, player):
                picture = sprites.faded[name]
            width, height = picture.get_size()
            canvas.blit(picture, (cell[0] * TILE + (TILE - width) // 2 - left,
                                  (cell[1] + 1) * TILE - height - top))
        if waiting:
            self._draw_player(canvas, waiting, left, top)

    def _draw_player(self, canvas, player, left, top):
        canvas.blit(self.sprites.player(player),
                    (round(player.x) - 16 - left, round(player.y) - 28 - top))

    def _draw_flat(self, canvas, level, camera, player):
        left, top = camera.corner
        for cell in visible(level, camera):
            x, y = cell[0] * TILE - left, cell[1] * TILE - top
            surface, dug = level.surface(cell), level.dug.get(cell, 0)
            # Like the lines on a map: the deeper, the darker and the smaller the square.
            color = MAP_GROUND[surface]
            pygame.draw.rect(canvas, _shade(color, -12), (x, y, TILE, TILE))
            pygame.draw.rect(canvas, color, (x, y, TILE - 1, TILE - 1))
            if dug and surface != "hole":
                for step in range(1, dug + 1):
                    pygame.draw.rect(canvas, _shade(color, -14 * step),
                                     (x + step, y + step, TILE - 1 - step * 2, TILE - 1 - step * 2))
            name = level.objects.get(cell)
            if name:
                _draw_symbol(canvas, name, x, y)
        # An arrow, as on a navigation map.
        x, y = round(player.x) - left, round(player.y) - 2 - top
        fx, fy = player.facing
        points = [(x + fx * a - fy * b, y + fy * a + fx * b)
                  for a, b in ((7, 0), (-5, 5), (-2, 0), (-5, -5))]
        pygame.draw.polygon(canvas, (70, 145, 220), points)
        pygame.draw.lines(canvas, (255, 255, 255), True, points)

    def _draw_bursts(self, bursts, camera):
        left, top = camera.corner
        for burst in bursts:
            rng = random.Random(f"{burst.x} {burst.y}")
            for _ in range(10):
                angle = math.radians(rng.uniform(-160, -20))
                speed, size = rng.uniform(30, 70), rng.choice((1, 2, 2))
                x = burst.x + math.cos(angle) * speed * burst.age
                y = burst.y + math.sin(angle) * speed * burst.age + 110 * burst.age ** 2
                self.canvas.fill(burst.color, (round(x) - left, round(y) - top, size, size))

    def _draw_marker(self, game, camera):
        """The frame around the cell under the mouse, with the progress below it."""
        if game.target is None:
            return
        x = game.target[0] * TILE - camera.corner[0]
        y = game.target[1] * TILE - camera.corner[1]
        color = (255, 255, 255) if game.in_reach(game.target) else (214, 84, 72)
        pygame.draw.rect(self.canvas, color, (x, y, TILE, TILE), 1)
        progress = min(1.0, game.progress())
        if progress:
            self.canvas.fill((26, 26, 36), (x, y + 18, TILE, 3))
            self.canvas.fill((255, 219, 102), (x + 1, y + 19, round(14 * progress), 1))

    def _shine(self, level, camera, tint, player=None):
        left, top = camera.corner
        shining = []
        for cell in visible(level, camera, 5):
            row = OBJECTS.get(level.objects.get(cell), {})
            if "light" in row:
                x, y = center_of(cell)
                shining.append((int(x) - left, int(y) - 6 - top, LIGHT_RADIUS, row["light"]))
        if player:
            shining.append((round(player.x) - left, round(player.y) - 8 - top,
                            GLOW_RADIUS, GLOW))
        lights.shine(self.canvas, tint, shining)


def visible(level, camera, margin=0):
    """The cells in the picture, row by row from the top, and a margin around them."""
    left, top = camera.corner
    for y in range(max(0, top // TILE - margin),
                   min(level.size[1], (top + SIZE[1] - 1) // TILE + 1 + margin)):
        for x in range(max(0, left // TILE - margin),
                       min(level.size[0], (left + SIZE[0] - 1) // TILE + 1 + margin)):
            yield x, y


def _hides(cell, player):
    """Whether a tree on the cell would hide the player."""
    x, y = center_of(cell)
    return 0 < y - player.y < 40 and abs(x - player.x) < 18


def _draw_symbol(canvas, name, x, y):
    row, middle = OBJECTS[name], (x + TILE // 2, y + TILE // 2)
    color = row["color"]
    if is_tree(name):
        pygame.draw.circle(canvas, _shade(color, -40), middle, 7)
        pygame.draw.circle(canvas, color, middle, 6)
    elif "light" in row:
        pygame.draw.circle(canvas, _shade(color, -90), middle, 4)
        pygame.draw.circle(canvas, color, middle, 3)
    elif name == "ladder":
        for step in (3, 7, 11):
            canvas.fill(color, (x + 4, y + step, 8, 2))
        for side in (3, 11):
            canvas.fill(color, (x + side, y + 1, 2, 14))
    elif "leads" in row:
        pygame.draw.rect(canvas, (126, 130, 137), (x - TILE, y, TILE * 3, TILE))
        pygame.draw.rect(canvas, color, (x + 1, y + 1, TILE - 2, TILE - 1))
    else:
        pygame.draw.rect(canvas, _shade(color, -36), (x, y, TILE, TILE))
        pygame.draw.rect(canvas, color, (x + 1, y + 1, TILE - 2, TILE - 2))


def _shade(color, amount):
    return tuple(max(0, min(255, c + amount)) for c in color)
