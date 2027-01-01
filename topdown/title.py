"""The title screen: a new island drifts by behind the name of the game and the buttons."""
import math

import pygame

from topdown import map_generator
from topdown.catalog import TILE
from topdown.hud import CREAM, DARK, PANEL, WHITE, YELLOW
from topdown.view import SIZE, Camera

ROUND_SECONDS = 150.0  # For the camera to go around the island once
BUTTONS = ("Play", "Fullscreen", "Quit")
BUTTON_SIZE, BUTTON_TOP, BUTTON_STEP = (110, 22), 146, 28
BLOCK, LOGO_TOP = 5, 70
LETTERS = (
    "#...#..###..#......###....#####..####...#...#",
    "#...#...#...#......#..#...#......#...#..##..#",
    "#...#...#...#......#...#..#......#...#..##..#",
    "#...#...#...#......#...#..####...####...#.#.#",
    "#.#.#...#...#......#...#..#......#.#....#..##",
    "#.#.#...#...#......#..#...#......#..#...#..##",
    ".#.#...###..#####..###....#####..#...#..#...#",
)
GRASS, SUNLIT, SHADED = (125, 191, 84), (247, 222, 153), (209, 148, 82)


class Title:
    def __init__(self, seed):
        self.level = map_generator.island(seed)
        self.camera = Camera()
        self.time = 20.0  # Runs on, so that staying here long enough shows the night too
        self.chosen = 0  # Pointing and the keyboard move the same highlight
        self.update(0.0)

    def update(self, delta):
        self.time += delta
        angle = self.time * math.tau / ROUND_SECONDS
        width, height = (side * TILE for side in self.level.size)
        self.camera.follow(self.level, width / 2 + math.cos(angle) * width / 5,
                           height / 2 + math.sin(angle) * height / 5)

    def handle(self, event, mouse):
        """Returns the name of the button that was pressed, if any. The mouse position is in
        picture pixels."""
        pointed = next((i for i in range(len(BUTTONS)) if button_rect(i).collidepoint(mouse)),
                       None)
        if event.type == pygame.MOUSEMOTION and pointed is not None:
            self.chosen = pointed
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and pointed is not None:
            return BUTTONS[pointed]
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN, pygame.K_TAB):
                self.chosen = (self.chosen + 1) % len(BUTTONS)
            elif event.key == pygame.K_UP:
                self.chosen = (self.chosen - 1) % len(BUTTONS)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return BUTTONS[self.chosen]
        return None

    def draw(self, screen, hud):
        scale = hud.scale
        _draw_logo(screen, scale)
        hud.text(screen, "GATHER  -  BUILD  -  EXPLORE", (SIZE[0] / 2, LOGO_TOP + 42), 9,
                 CREAM, 0.5)
        for i, name in enumerate(BUTTONS):
            rect, chosen = button_rect(i), i == self.chosen
            outer = pygame.Rect([side * scale for side in rect])
            screen.fill(YELLOW if chosen else (102, 94, 117), outer)
            screen.fill(PANEL if chosen else DARK, outer.inflate(-scale * 2, -scale * 2))
            hud.text(screen, name, (SIZE[0] / 2, rect.y + 6), 10,
                     CREAM if chosen else WHITE, 0.5)


def button_rect(index):
    return pygame.Rect(((SIZE[0] - BUTTON_SIZE[0]) // 2, BUTTON_TOP + index * BUTTON_STEP),
                       BUTTON_SIZE)


def _draw_logo(screen, scale):
    """The name in blocks, with grass on top like the ground it is about."""
    left = (SIZE[0] - len(LETTERS[0]) * BLOCK) // 2
    blocks = [(left + column * BLOCK, row) for row, line in enumerate(LETTERS)
              for column, mark in enumerate(line) if mark == "#"]
    # All outlines first, so that they do not cover the neighbouring blocks.
    for x, row in blocks:
        screen.fill(DARK, [side * scale for side in
                           (x - 2, LOGO_TOP + row * BLOCK - 2, BLOCK + 4, BLOCK + 6)])
    for x, row in blocks:
        part = row / (len(LETTERS) - 1)
        color = [round(a + (b - a) * part) for a, b in zip(SUNLIT, SHADED)] if row else GRASS
        screen.fill(color, [side * scale for side in
                            (x, LOGO_TOP + row * BLOCK, BLOCK, BLOCK)])
