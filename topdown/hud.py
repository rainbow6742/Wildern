"""Hotbar, clock, messages and the hint above the hotbar. Positions are in picture pixels and
drawn enlarged, so that texts are sharp."""
import math
from functools import lru_cache

import pygame

from topdown.catalog import ITEMS
from topdown.game import CYCLE_SECONDS
from topdown.player import BREATH_SECONDS, MAX_HEALTH
from topdown.view import SIZE

SLOT = 20
HEALTH_WIDTH = 50
RED, DARK_RED = (214, 68, 62), (88, 36, 42)
BLUE, DARK_BLUE = (92, 168, 232), (34, 58, 92)
DARK, PANEL = (33, 31, 43), (69, 64, 82)
YELLOW, CREAM, WHITE = (255, 219, 102), (255, 237, 178), (255, 255, 255)


class Hud:
    def __init__(self, sprites, scale):
        self.scale = scale
        self._icons = {item: pygame.transform.scale_by(icon, scale)
                       for item, icon in sprites.items.items()}
        self._faint = {item: icon.copy() for item, icon in self._icons.items()}
        for icon in self._faint.values():
            icon.set_alpha(64)

    def draw(self, screen, game):
        left, top = (SIZE[0] - len(ITEMS) * SLOT) // 2, SIZE[1] - SLOT - 6
        self._box(screen, DARK, (left - 2, top - 2, len(ITEMS) * SLOT + 4, SLOT + 4))
        for i, item in enumerate(ITEMS):
            x, count = left + i * SLOT, game.inventory[item]
            self._box(screen, YELLOW if item == game.selected else DARK,
                      (x + 0.5, top + 0.5, SLOT - 1, SLOT - 1))
            self._box(screen, PANEL, (x + 1.5, top + 1.5, SLOT - 3, SLOT - 3))
            screen.blit((self._icons if count else self._faint)[item],
                        ((x + 2) * self.scale, (top + 1) * self.scale))
            if i < 10:
                self.text(screen, str((i + 1) % 10), (x + 2, top + 1), 6, (190, 188, 196))
            if count:
                self.text(screen, str(count), (x + SLOT - 2, top + SLOT - 9), 8, align=1)
        health = game.player.health
        self._box(screen, DARK, (left - 2, top - 11, HEALTH_WIDTH + 2, 8))
        self._box(screen, DARK_RED, (left - 1, top - 10, HEALTH_WIDTH, 6))
        self._box(screen, RED, (left - 1, top - 10, HEALTH_WIDTH * health / MAX_HEALTH, 6))
        self.text(screen, str(math.ceil(health)), (left + HEALTH_WIDTH / 2 - 1, top - 11), 6,
                  align=0.5)
        breath = game.player.breath / BREATH_SECONDS
        if breath < 1:
            self._box(screen, DARK, (left - 2, top - 17, HEALTH_WIDTH + 2, 6))
            self._box(screen, DARK_BLUE, (left - 1, top - 16, HEALTH_WIDTH, 4))
            self._box(screen, BLUE, (left - 1, top - 16, HEALTH_WIDTH * breath, 4))
        hint = game.portal_label()
        self.text(screen, f"E: {hint}" if hint else self._label(game),
                  (SIZE[0] / 2, top - 15), 9, CREAM, 0.5)
        if game.message_left:
            self.text(screen, game.message, (SIZE[0] / 2, top - 28), 9, WHITE, 0.5,
                      min(1.0, game.message_left * 2))
        # Sunrise is at 6:00, and day and night are equally long.
        minutes = int((game.time / CYCLE_SECONDS + 0.25) % 1 * 1440)
        self.text(screen, f"{minutes // 60:02}:{minutes % 60 // 10 * 10:02}",
                  (SIZE[0] - 6, 5), 9, align=1)
        if game.depth:
            self.text(screen, f"Cave {game.depth}", (SIZE[0] - 6, 17), 9, CREAM, 1)
        self.text(screen, "WASD move   Space: jump, swim up   Left: mine, hit   Right: place   "
                  "R: eat   F4: fullscreen", (6, 5), 8, (205, 205, 205))

    @staticmethod
    def _label(game):
        item = ITEMS[game.selected]
        return item["label"] + ("   R: eat" if "heals" in item else "")

    def text(self, screen, text, at, size, color=WHITE, align=0.0, alpha=1.0):
        """Align is the part of the width to the left of the position."""
        picture = _text(text, round(size * self.scale), color, max(1, self.scale // 2))
        picture.set_alpha(round(255 * alpha))
        screen.blit(picture, (round(at[0] * self.scale - picture.get_width() * align),
                              round(at[1] * self.scale)))

    def _box(self, screen, color, rect):
        screen.fill(color, [round(side * self.scale) for side in rect])


@lru_cache(maxsize=256)
def _text(text, size, color, outline):
    font = _font(size)
    front, back = font.render(text, True, color), font.render(text, True, (20, 18, 28))
    picture = pygame.Surface((front.get_width() + outline * 2, front.get_height() + outline * 2),
                             pygame.SRCALPHA)
    for x in (0, outline, outline * 2):
        for y in (0, outline, outline * 2):
            picture.blit(back, (x, y))
    picture.blit(front, (outline, outline))
    return picture


@lru_cache(maxsize=16)
def _font(size):
    return pygame.font.Font(None, round(size * 1.35))  # The built-in font draws small
