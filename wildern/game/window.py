"""The window, fullscreen and capturing the mouse."""

import os

import pygame

from wildern.settings import HEIGHT, WIDTH
from wildern.utils import clamp

# Linux programs shown on a Windows desktop by WSL cannot lock the Windows cursor.
CAN_LOCK_MOUSE = "WSL_DISTRO_NAME" not in os.environ
# Without a lock, the view keeps turning while the cursor is this close to the window's edge.
EDGE_WIDTH = 70  # pixels
EDGE_SPEED = 900  # pixels per second of mouse movement, right at the edge


def edge_push(position, size):
    """-1 to 1: how far a cursor is into the zone at the low or high edge, 0 in between."""
    return (clamp((position - (size - 1 - EDGE_WIDTH)) / EDGE_WIDTH, 0, 1)
            - clamp((EDGE_WIDTH - position) / EDGE_WIDTH, 0, 1))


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
        if CAN_LOCK_MOUSE:
            pygame.event.set_grab(capture)
        self.last_mouse_position = None
        pygame.mouse.get_rel()  # drop the movement from before

    def mouse_movement(self, dt):
        """How far the captured mouse moved since the last frame, in pixels."""
        if CAN_LOCK_MOUSE:
            return pygame.mouse.get_rel()
        if not pygame.mouse.get_focused():  # the cursor left the window
            self.last_mouse_position = None
            return 0, 0
        position = pygame.mouse.get_pos()
        previous = self.last_mouse_position or position
        self.last_mouse_position = position
        return tuple(now - before + edge_push(now, size) * EDGE_SPEED * dt
                     for now, before, size in zip(position, previous, (WIDTH, HEIGHT)))
