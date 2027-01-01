"""Draws a level: at a tilt (2.5D), with things standing on the ground and hiding each other,
or the same from straight above, flat like a map."""
import math
import random

import pygame

from topdown import lights
from topdown.catalog import BLOCK_HEIGHT, OBJECTS, TILE, is_block, is_tree
from topdown.game import center_of
from topdown.map_data import MAX_HEIGHT, SIDES

# The size of the picture, before it is enlarged to the size of the window.
SIZE = (480, 270)
LIGHT_RADIUS, GLOW_RADIUS = 72, 64
# A faint glow, so that a cave is never completely black around the player.
GLOW = (92, 92, 115)
YELLOW = (255, 219, 102)  # Around the place for a new piece of bridge
WALL, RIM = (48, 34, 30), (150, 112, 76)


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
        self._shade = pygame.Surface((TILE, TILE), pygame.SRCALPHA)  # Below a bridge
        self._shade.fill((0, 0, 0, 70))

    def draw_game(self, game, camera):
        """The whole picture, except for the texts on top."""
        level, player = game.level, game.player
        mobs = game.mobs if game.depth == 0 else None
        tint = lights.sky_color(game.time) if level.has_sky else lights.CAVE_COLOR
        if game.flatness < 1:
            self._draw_tilted(self.canvas, level, camera, game.time, player, mobs)
        if game.flatness > 0:
            self._draw_flat(self._map, level, camera, game.time, player, mobs)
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

    def _draw_tilted(self, canvas, level, camera, time, player=None, mobs=None):
        sprites, objects = self.sprites, level.objects
        left, top = camera.corner
        for cell in visible(level, camera):
            at = cell[0] * TILE - left, cell[1] * TILE - top
            canvas.blit(sprites.ground(level, cell, time), at)
            if cell in level.decor:
                canvas.blit(sprites.decor[level.decor[cell]], at)
            _draw_walls(canvas, level, cell, *at)
            if cell in level.bridges and level.height(cell) not in level.bridges[cell]:
                canvas.blit(self._shade, at)
        # From the back to the front; also some rows more, because high things from below reach
        # into view. Everything gets the height on the map that decides about that.
        drawings = []
        if player:
            front = _depth(level, player)
            drawings.append((front, self._draw_body, (canvas, player, left, top)))
        for mob in mobs.all if mobs else ():
            drawings.append((_depth(level, mob), self._draw_body, (canvas, mob, left, top)))
        for arrow in mobs.arrows if mobs else ():
            drawings.append((arrow.y + 8, _draw_arrow,
                             (canvas, arrow, left, top + round(arrow.z * BLOCK_HEIGHT))))
        for cell in visible(level, camera, MAX_HEIGHT + 1):
            middle = (cell[1] + 0.5) * TILE
            if cell in objects:
                drawings.append((middle, self._draw_things,
                                 (canvas, level, cell, time, player, left, top)))
            for bottom in sorted(level.bridges.get(cell, ())):
                depth = middle + 0.01 * (bottom + 1)
                if player and cell[1] == player.cell[1] and bottom >= player.z + 1:
                    depth = max(depth, front + 0.01 * (bottom + 1))  # Over their head
                drawings.append((depth, self._draw_bridge,
                                 (canvas, level, cell, bottom, time, player, left, top)))
        drawings.sort(key=lambda drawing: drawing[0])
        for _, draw, values in drawings:
            draw(*values)

    def _draw_bridge(self, canvas, level, cell, bottom, time, player, left, top):
        name = level.bridges[cell][bottom]
        frames = self.sprites.objects[name]
        picture = frames[int(time * 8) % len(frames)]
        x = cell[0] * TILE - left
        y = (cell[1] + 1) * TILE - picture.get_height() - bottom * BLOCK_HEIGHT - top
        if player and bottom >= player.z + 1:
            feet = round(player.y - max(0, player.z) * BLOCK_HEIGHT) - top
            if (cell[1] >= player.cell[1] and abs(x + TILE / 2 + left - player.x) < 15
                    and y < feet and y + picture.get_height() > feet - 24):
                picture = self.sprites.faded[name]
        canvas.blit(picture, (x, y))

    def _draw_things(self, canvas, level, cell, time, player, left, top):
        """What stands on a cell, one on top of the other."""
        things, sprites = level.things(cell), self.sprites
        faded = player and _hides(level, cell, player)
        height = -level.dug.get(cell, 0)
        for name in things:
            x, y = cell[0] * TILE - left, cell[1] * TILE - top
            if height < 0 and is_block(name):
                # Down in a hole, where only the top can be seen.
                canvas.blit(sprites.block_top(name, -height - 1), (x, y))
                height += 1
                continue
            picture = sprites.faded[name] if faded else _frame(
                sprites.objects[name], name, level, cell, time)
            canvas.blit(picture, (x + (TILE - picture.get_width()) // 2,
                                  y + TILE - picture.get_height() - max(0, height) * BLOCK_HEIGHT))
            height += is_block(name)

    def _draw_body(self, canvas, body, left, top):
        """The player or a mob, standing, in the air or in the water."""
        x, y = round(body.x) - left, round(body.y) - top
        if body.airborne:
            _draw_shadow(canvas, x, y - round(max(0, body.ground) * BLOCK_HEIGHT))
        picture = _reddened(self.sprites.body(body), body)
        width, height = picture.get_size()
        feet = height - 4 if height > 16 else height - 1  # Below them is empty space
        y -= round(max(0, body.z) * BLOCK_HEIGHT)
        if body.swimming:
            picture = _in_water(picture, feet, round((0.7 - body.z) * BLOCK_HEIGHT))
        canvas.blit(picture, (x - width // 2, y - feet))
        _draw_health(canvas, body, x, y - feet - 2)

    def _draw_flat(self, canvas, level, camera, time, player, mobs):
        sprites = self.sprites
        left, top = camera.corner
        for cell in visible(level, camera):
            at = cell[0] * TILE - left, cell[1] * TILE - top
            canvas.blit(sprites.ground(level, cell, time, True), at)
            if cell in level.decor:
                canvas.blit(sprites.decor[level.decor[cell]], at)
            _draw_walls(canvas, level, cell, *at)
        # Of a stack only the top can be seen, and what stands on it.
        things = [(cell, name) for cell in visible(level, camera, 2)
                  for name in level.things(cell)[-2:]]
        # Trees are higher than the player, everything else can be walked past or over.
        for crowns in (False, True):
            for cell, name in things:
                if is_tree(name) != crowns:
                    continue
                x, y = center_of(cell)
                height = level.height(cell)
                if is_block(name) and height <= 0:
                    canvas.blit(sprites.block_top(name, -height),
                                (cell[0] * TILE - left, cell[1] * TILE - top))
                    _draw_walls(canvas, level, cell, cell[0] * TILE - left, cell[1] * TILE - top)
                    continue
                picture = _frame(sprites.tops[name], name, level, cell, time)
                if crowns and math.dist((x, y), (player.x, player.y)) < 20:
                    picture = sprites.faded_tops[name]
                width, height = picture.get_size()
                if name == "cave_mouth":
                    y -= (height - TILE) // 2  # The way in is at the bottom of the mound
                canvas.blit(picture, (int(x) - width // 2 - left, int(y) - height // 2 - top))
                if is_block(name):
                    _draw_steps(canvas, level.height(cell), cell, left, top)
            if not crowns:
                self._draw_bridges_flat(canvas, level, camera, time, player, False)
                for body in (*mobs.all, player) if mobs else (player,):
                    self._draw_body_flat(canvas, body, left, top)
                for arrow in mobs.arrows if mobs else ():
                    _draw_arrow(canvas, arrow, left, top)
                self._draw_bridges_flat(canvas, level, camera, time, player, True)

    def _draw_body_flat(self, canvas, body, left, top):
        x, y = round(body.x) - left, round(body.y) - 2 - top
        picture = _reddened(self.sprites.body(body, True), body)
        if body.airborne:
            # Closer to the eye, so bigger.
            _draw_shadow(canvas, x + 2, y + 3)
            size = 1 + max(0, body.z - body.ground) / 8
            picture = pygame.transform.scale_by(picture, size)
        elif body.under_water:
            picture = picture.copy()
            picture.set_alpha(110)
        canvas.blit(picture, picture.get_rect(center=(x, y)))
        _draw_health(canvas, body, x, y - 14)

    def _draw_bridges_flat(self, canvas, level, camera, time, player, over_player):
        left, top = camera.corner
        for cell in visible(level, camera):
            for bottom, name in sorted(level.bridges.get(cell, {}).items()):
                if (bottom >= player.z + 1) != over_player:
                    continue
                frames = self.sprites.tops[name]
                picture = frames[int(time * 8) % len(frames)]
                if over_player and math.dist(center_of(cell), (player.x, player.y)) < 18:
                    picture = self.sprites.faded[name].subsurface(0, 0, TILE, TILE)
                canvas.blit(picture, (cell[0] * TILE - left, cell[1] * TILE - top))
                if is_block(name):
                    _draw_steps(canvas, bottom + 1, cell, left, top)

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
        cell, bridge = game.target
        x = cell[0] * TILE - camera.corner[0]
        y = cell[1] * TILE - camera.corner[1]
        height = game.level.height(cell) if bridge is None else bridge + 1
        if not game.flat and 0 < height < math.inf:
            y -= height * BLOCK_HEIGHT  # Around the top of the block
        color = (214, 84, 72) if not game.in_reach(cell) else (
            YELLOW if game.target_is_new else (255, 255, 255))
        pygame.draw.rect(self.canvas, color, (x, y, TILE, TILE), 1)
        progress = min(1.0, game.progress())
        if progress:
            self.canvas.fill((26, 26, 36), (x, y + 18, TILE, 3))
            self.canvas.fill((255, 219, 102), (x + 1, y + 19, round(14 * progress), 1))

    def _shine(self, level, camera, tint, player=None):
        left, top = camera.corner
        shining = []
        for cell in visible(level, camera, 5):
            x, y = center_of(cell)
            things = {level.height(cell): level.top(cell), **level.bridges.get(cell, {})}
            for height, name in things.items():
                row = OBJECTS.get(name, {})
                if "light" in row:
                    lift = max(0, height) * BLOCK_HEIGHT
                    shining.append((int(x) - left, int(y) - 6 - lift - top,
                                    LIGHT_RADIUS, row["light"]))
        if player:
            lift = round(max(0, player.z) * BLOCK_HEIGHT)
            shining.append((round(player.x) - left, round(player.y) - 8 - lift - top,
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


def _draw_walls(canvas, level, cell, x, y):
    """The sides of a hole, along the edges where the ground next to it is higher."""
    if cell not in level.dug or level.height(cell) >= 0:
        return
    for dx, dy in SIDES:
        side = (cell[0] + dx, cell[1] + dy)
        higher = (0 if level.is_water(side) else min(0, level.height(side))) - level.height(cell)
        if higher <= 0:
            continue
        # A light rim on top, and the wall below it: the higher, the wider.
        for start, width, color in ((1, higher + 1, WALL), (0, 1, RIM)):
            if dx:
                left = x + start if dx < 0 else x + TILE - start - width
                canvas.fill(color, (left, y, width, TILE))
            else:
                top = y + start if dy < 0 else y + TILE - start - width
                canvas.fill(color, (x, top, TILE, width))


def _frame(frames, name, level, cell, time):
    """Plants show how far they have grown, other things just move."""
    if "ripe" in OBJECTS[name]:
        return frames[int(level.ripeness(cell) * (len(frames) - 1))]
    return frames[int(time * 8) % len(frames)]


def _in_water(picture, feet, deep):
    """Lowers someone into the water: what is below the surface can only just be seen."""
    width, height = picture.get_size()
    wet = pygame.Surface((width, height + deep), pygame.SRCALPHA)
    wet.blit(picture, (0, deep))
    below = wet.subsurface((0, feet, width, height + deep - feet)).copy()
    below.fill((120, 170, 230, 90), special_flags=pygame.BLEND_RGBA_MULT)
    wet.fill((0, 0, 0, 0), (0, feet, width, height + deep - feet))
    wet.blit(below, (0, feet))
    return wet


def _draw_arrow(canvas, arrow, left, top):
    x, y = arrow.x - left, arrow.y - top
    tail = x - arrow.dx * 8, y - arrow.dy * 8
    pygame.draw.line(canvas, (150, 110, 70), tail, (x, y))
    canvas.fill((225, 225, 230), (round(x) - 1, round(y) - 1, 2, 2))


def _draw_health(canvas, body, x, y):
    """A bar over mobs that were hurt; the player has one on the screen."""
    full = getattr(body, "max_health", 0)
    if body.health < full:
        canvas.fill((33, 31, 43), (x - 8, y, 16, 3))
        canvas.fill((214, 68, 62), (x - 7, y + 1, round(14 * body.health / full), 1))


def _depth(level, body):
    """The height on the map that decides what a body is in front of."""
    row = body.cell[1]
    return max([body.y] + [(near + 0.5) * TILE + 0.1 for near in (row, row + 1)
                           if _is_above(level, near, body)])


def _reddened(picture, player):
    """Flashes when the player is hurt."""
    if int(player.hurt_left * 10) % 2 == 0:
        return picture
    picture = picture.copy()
    picture.fill((255, 90, 80), special_flags=pygame.BLEND_RGB_MULT)
    return picture


def _draw_shadow(canvas, x, y):
    shadow = pygame.Surface((14, 8), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
    canvas.blit(shadow, (x - 7, y - 5))


def _draw_steps(canvas, blocks, cell, left, top):
    """A frame for each block under the top one; from above, all stacks look alike otherwise."""
    for step in range(1, blocks):
        pygame.draw.rect(canvas, (245, 236, 210), (
            cell[0] * TILE - left + step, cell[1] * TILE - top + step,
            TILE - step * 2, TILE - step * 2), 1)


def _is_above(level, row, player):
    """Whether the player is higher than the blocks in a row that they stand on or next to, so
    that those cannot hide them."""
    column, own_row = player.cell
    return player.z > 0 and row <= own_row + 1 and any(
        0 < level.floor((x, row), player.z) <= player.z for x in range(column - 1, column + 2))


def _hides(level, cell, player):
    """Whether a tree or a stack of blocks on the cell would hide the player."""
    x, y = center_of(cell)
    if is_tree(level.objects[cell]):
        return 0 < y - player.y < 40 and abs(x - player.x) < 18
    height = level.height(cell)
    return (1 < height < math.inf and height > player.z
            and 0 < y - player.y < height * BLOCK_HEIGHT + 12 and abs(x - player.x) < 15)
