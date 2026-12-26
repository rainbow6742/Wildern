"""Keyboard and mouse input while playing, and keys that work everywhere."""

import pygame

from wildern.blocks import HANDCRAFT_OUTPUTS, RECIPES
from wildern.settings import CRAFTING_VISIBLE_ROWS, KEY_TURN_SPEED, MOUSE_SENSITIVITY
from wildern.utils import clamp

RECIPE_AREA = pygame.Rect(510, 145, 355, 322)
# Shown in Settings
CONTROLS_HELP = (
    ("W A S D / Arrows", "Move"),
    ("Mouse, or Q and E", "Look around"),
    ("Space", "Jump and swim up"),
    ("Shift", "Swim down"),
    ("Left mouse", "Mine (hold) and hit"),
    ("Right mouse", "Place, or use a bed"),
    ("F", "Attack"),
    ("1-9 / Wheel", "Choose a hotbar slot"),
    ("I", "Inventory and crafting"),
    ("Enter", "Workbench, or eat an apple"),
    ("F4 / F5", "Fullscreen / Save"),
)


class ControlsMixin:
    def handle_global_key(self, event):
        # F4 (Fn+F4 on most laptops) toggles fullscreen; Alt+F4 still closes the window.
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_F4
                and not event.mod & pygame.KMOD_ALT):
            self.toggle_fullscreen()
            return True
        return False

    def update_look(self, keys, dt):
        """Turn the view with the captured mouse, or with Q and E."""
        if not self.mouse_captured:
            return
        dx, dy = self.mouse_movement(dt)
        turn = (bool(keys[pygame.K_e]) - bool(keys[pygame.K_q])) * KEY_TURN_SPEED * dt
        self.player.turn(dx * MOUSE_SENSITIVITY + turn, -dy * MOUSE_SENSITIVITY)

    def handle_playing_event(self, event):
        if event.type == pygame.KEYDOWN:
            self.handle_playing_key(event.key)
        elif event.type == pygame.MOUSEWHEEL:
            if not self.inventory_open:
                self.select_slot(self.player.selected_slot - event.y)
            elif RECIPE_AREA.collidepoint(pygame.mouse.get_pos()):
                self.scroll_recipes(-event.y)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.inventory_open:
                if event.button in (1, 3):
                    self.mining_blocked_until_release = event.button == 1
                    self.handle_inventory_click(event.pos)
            elif event.button == 1:
                # Hitting a mob must not also dig into the block behind it.
                self.mining_blocked_until_release = self.targeted_mob() is not None
                if self.mining_blocked_until_release:
                    self.attack()
            elif event.button == 3:
                self.reset_mining()
                self.use_targeted_block()

    def handle_playing_key(self, key):
        if key == pygame.K_ESCAPE:
            self.inventory_open = False
            self.workbench_open = False
            self.reset_mining()
            self.state = "paused"
            self.setup_buttons()
        elif key == pygame.K_i:
            self.inventory_open = not self.inventory_open
            if not self.inventory_open:
                self.workbench_open = False
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.workbench_open or self.nearby_workbench():
                self.interact_with_workbench()
            else:
                self.eat_apple()
        elif self.inventory_open:
            return
        elif key == pygame.K_F5:
            self.world.save(self.player)
            self.notify("World saved")
        elif key == pygame.K_f:
            self.attack()
        elif key == pygame.K_r:
            self.eat_apple()
        elif pygame.K_1 <= key <= pygame.K_9:
            self.select_slot(key - pygame.K_1)

    def scroll_recipes(self, rows):
        recipe_count = len(RECIPES) if self.workbench_open else len(HANDCRAFT_OUTPUTS)
        self.crafting_scroll = clamp(self.crafting_scroll + rows, 0,
                                     max(0, recipe_count - CRAFTING_VISIBLE_ROWS))
