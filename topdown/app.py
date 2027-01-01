"""The window and the main loop. Passes input to the title screen or the game."""
import argparse
import math
import random
from pathlib import Path

import pygame

from topdown.game import Controls, Game
from topdown.hud import Hud
from topdown.sprites import Sprites
from topdown.title import Title
from topdown.view import SIZE, Camera, View

FPS = 60
# By place on the keyboard, so that they are also together where WASD are not.
MOVES = {pygame.KSCAN_W: (0, -1), pygame.KSCAN_UP: (0, -1), pygame.KSCAN_S: (0, 1),
         pygame.KSCAN_DOWN: (0, 1), pygame.KSCAN_A: (-1, 0), pygame.KSCAN_LEFT: (-1, 0),
         pygame.KSCAN_D: (1, 0), pygame.KSCAN_RIGHT: (1, 0)}


class App:
    def __init__(self, seed=None):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_caption("Wildern")
        pygame.display.set_icon(
            pygame.image.load(Path(__file__).resolve().parent / "icon.png"))
        desktop = pygame.display.get_desktop_sizes()[0]
        self.scale = 3 if desktop[0] > SIZE[0] * 3 and desktop[1] > SIZE[1] * 3 else 2
        self.screen = self._open_window()
        self.seed = seed
        sprites = Sprites()
        self.view, self.hud = View(sprites), Hud(sprites, self.scale)
        self.camera = Camera()
        self.title = Title(random.randint(1, 999999))
        self.game = None  # None while the title screen is shown
        self.running = True
        self._keys = set()  # Scancodes that are held down
        self._mining = self._mining_started = False

    def _open_window(self):
        size = SIZE[0] * self.scale, SIZE[1] * self.scale
        try:
            # SCALED enlarges the picture to any window, and lets F4 keep the same window.
            return pygame.display.set_mode(size, pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:
            # Without a renderer, as in tests: a plain window, and no fullscreen.
            pygame.display.quit()
            pygame.display.init()
            return pygame.display.set_mode(size)

    def toggle_fullscreen(self):
        if self.screen.get_flags() & pygame.SCALED:
            pygame.display.toggle_fullscreen()
            self.screen = pygame.display.get_surface()

    def play(self):
        self.game = Game(self.seed or random.randint(1, 999999))
        self._mining = False  # The click on Play is not meant for the game
        self._follow_player(1.0)

    def run(self, frames=None):
        """Until the window is closed, or for a number of frames."""
        clock = pygame.time.Clock()
        while self.running and frames != 0:
            # Slow frames slow the game down, so that nobody is moved through a wall.
            self.frame(min(clock.tick(FPS) / 1000, 0.05))
            if frames is not None:
                frames -= 1

    def frame(self, delta):
        for event in pygame.event.get():
            self.handle(event)
        if self.game:
            self._update_game(delta)
            picture = self.view.draw_game(self.game, self.camera)
        else:
            self.title.update(delta)
            picture = self.view.draw_level(self.title.level, self.title.camera,
                                           self.title.time)
        pygame.transform.scale(picture, self.screen.get_size(), self.screen)
        if self.game:
            if self.game.curtain:
                dark = 1 - self.game.curtain
                self.screen.fill([round(255 * dark)] * 3, special_flags=pygame.BLEND_RGB_MULT)
            self.hud.draw(self.screen, self.game)
        else:
            self.title.draw(self.screen, self.hud)
        pygame.display.flip()

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.WINDOWFOCUSLOST:
            # Keys let go in another window are not reported here.
            self._keys.clear()
            self._mining = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F4:
            self.toggle_fullscreen()
        elif self.game:
            self._handle_in_game(event)
        else:
            button = self.title.handle(event, self._mouse())
            if button == "Play":
                self.play()
            elif button == "Fullscreen":
                self.toggle_fullscreen()
            elif button == "Quit":
                self.running = False

    def _handle_in_game(self, event):
        game = self.game
        if event.type == pygame.KEYDOWN:
            self._keys.add(event.scancode)
            if event.scancode == pygame.KSCAN_E:
                game.travel()
            elif event.scancode == pygame.KSCAN_R:
                game.eat()
            elif pygame.KSCAN_1 <= event.scancode <= pygame.KSCAN_0:  # 0 comes after 9
                game.select(event.scancode - pygame.KSCAN_1)
        elif event.type == pygame.KEYUP:
            self._keys.discard(event.scancode)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._mining = self._mining_started = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._mining = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            game.place(*game.spot_for_placing(self._mouse_in_level()))
        elif event.type == pygame.MOUSEWHEEL and event.y:
            game.select_next(-1 if event.y > 0 else 1)

    def _update_game(self, delta):
        held = {MOVES[key] for key in self._keys if key in MOVES}
        direction = sum(x for x, _ in held), sum(y for _, y in held)
        arrivals = self.game.arrivals
        self.game.update(delta, Controls(direction, self._mouse_in_level(),
                                         pygame.KSCAN_SPACE in self._keys,
                                         pygame.KSCAN_F in self._keys, self._mining,
                                         self._mining_started))
        self._mining_started = False
        # Glides after the player, but is there at once after travelling.
        self._follow_player(1 - math.exp(-8 * delta) if arrivals == self.game.arrivals else 1.0)

    def _follow_player(self, part):
        player = self.game.player
        self.camera.follow(self.game.level, player.x, player.y - 10, part)

    def _mouse(self):
        """In picture pixels."""
        x, y = pygame.mouse.get_pos()
        return x / self.scale, y / self.scale

    def _mouse_in_level(self):
        x, y = self._mouse()
        return x + self.camera.corner[0], y + self.camera.corner[1]


def main():
    parser = argparse.ArgumentParser(prog="Wildern")
    parser.add_argument("--seed", type=int, help="play the same world every time")
    parser.add_argument("--play", action="store_true", help="skip the title screen")
    parser.add_argument("--frames", type=int, help="stop after this many frames")
    parser.add_argument("--screenshot", metavar="PNG", help="save the last frame")
    options = parser.parse_args()
    app = App(options.seed)
    if options.play:
        app.play()
    app.run(options.frames)
    if options.screenshot:
        pygame.image.save(app.screen, options.screenshot)
    pygame.quit()
