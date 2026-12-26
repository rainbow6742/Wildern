"""The window, fullscreen and capturing the mouse."""

import pygame

from wildern.settings import HEIGHT, WIDTH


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
            self.notify("Fullscreen is not available")

    def update_mouse_capture(self):
        """Hide the mouse and let it turn the view while playing; free it for menus."""
        capture = self.state == "playing" and not self.inventory_open
        if capture == self.mouse_captured:
            return
        self.mouse_captured = capture
        pygame.mouse.set_visible(not capture)
        pygame.event.set_grab(capture)
        pygame.mouse.get_rel()  # drop the movement from before
