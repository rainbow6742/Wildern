"""The window, fullscreen, and conversion between screen and world positions."""

import pygame

from wildern.settings import HEIGHT, TILE, WIDTH


class WindowMixin:
    def open_window(self):
        # SCALED keeps the game 960x540 inside, RESIZABLE turns on the maximize button,
        # and one window is kept for fullscreen too, so F4 never closes and reopens it.
        try:
            self.scaled = True
            return pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:
            # No renderer (headless test runs): a plain fixed window, no fullscreen.
            self.scaled = False
            pygame.display.quit()
            pygame.display.init()
            pygame.display.set_caption("Wildern")
            return pygame.display.set_mode((WIDTH, HEIGHT))

    def toggle_fullscreen(self):
        if self.scaled:
            # Same window, just switched; set_mode here would close and reopen it.
            pygame.display.toggle_fullscreen()
            self.screen = pygame.display.get_surface()
            self.fullscreen = bool(self.screen.get_flags() & pygame.FULLSCREEN)
        else:
            self.message = "Fullscreen is not available"
            self.message_timer = 2

    def world_to_screen(self, tx, ty):
        return int(tx * TILE - self.camera_x), int(ty * TILE - self.camera_y)

    def screen_to_canvas(self, pos):
        zoom = self.zoom_levels[self.zoom_index]
        offset_x = (WIDTH - WIDTH * zoom) / 2
        offset_y = (HEIGHT - HEIGHT * zoom) / 2
        return ((pos[0] - offset_x) / zoom, (pos[1] - offset_y) / zoom)
