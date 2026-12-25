"""Keyboard and mouse input while playing, and keys that work everywhere."""

import math

import pygame

from wildern.blocks import HANDCRAFT_OUTPUTS, RECIPES
from wildern.settings import (
    CRAFTING_VISIBLE_ROWS, DAY_CYCLE_LENGTH, HEIGHT, HOTBAR_SIZE, NIGHT_START, TILE, WIDTH,
)
from wildern.utils import clamp


class ControlsMixin:
    def handle_global_key(self, event):
        # F4 (Fn+F4 on most laptops) toggles fullscreen; Alt+F4 still closes the window.
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_F4
                and not event.mod & pygame.KMOD_ALT):
            self.toggle_fullscreen()
            return True
        return False

    def handle_playing_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.inventory_open = False
                self.workbench_open = False
                self.reset_mining()
                self.state = "paused"
                self.setup_buttons()
            elif event.key == pygame.K_i:
                self.inventory_open = not self.inventory_open
                if not self.inventory_open:
                    self.workbench_open = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.nearby_workbench():
                    self.interact_with_workbench()
                else:
                    self.eat_apple()
            elif self.inventory_open:
                return
            elif event.key == pygame.K_q:
                self.look_offset = -300
                self.view_mode = "left"
                if event.mod & pygame.KMOD_SHIFT:
                    self.look_offset = 0
                    self.view_mode = "normal"
            elif event.key == pygame.K_e:
                self.look_offset = 300
                self.view_mode = "right"
                if event.mod & pygame.KMOD_SHIFT:
                    self.look_offset = 0
                    self.view_mode = "normal"
            elif event.key == pygame.K_F5:
                self.world.save(self.player)
                self.message = "World saved"
                self.message_timer = 2
            elif event.key == pygame.K_f:
                self.attack()
            elif event.key == pygame.K_r:
                self.eat_apple()
            elif pygame.K_1 <= event.key <= pygame.K_9:
                self.player.selected_slot = event.key - pygame.K_1
                self.player.selected = self.player.hotbar[self.player.selected_slot] or None
        elif event.type == pygame.MOUSEWHEEL and self.inventory_open:
            pointer = self.screen_to_canvas(
                getattr(event, "pos", pygame.mouse.get_pos()))
            recipe_area = pygame.Rect(510, 145, 355, 322)
            if recipe_area.collidepoint(pointer):
                recipe_count = len(RECIPES) if self.workbench_open else len(HANDCRAFT_OUTPUTS)
                self.crafting_scroll = clamp(
                    self.crafting_scroll - event.y,
                    0,
                    max(0, recipe_count - CRAFTING_VISIBLE_ROWS),
                )
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = map(int, self.screen_to_canvas(event.pos))
            if self.inventory_open:
                self.mining_blocked_until_release = event.button == 1
                self.handle_inventory_click((mx, my))
            else:
                slot_size, gap = 48, 6
                x0 = (WIDTH - (HOTBAR_SIZE * slot_size + (HOTBAR_SIZE - 1) * gap + 20)) // 2 + 10
                y0 = HEIGHT - slot_size - 13
                for index in range(HOTBAR_SIZE):
                    rect = pygame.Rect(x0 + index * (slot_size + gap), y0, slot_size, slot_size)
                    if rect.collidepoint((mx, my)):
                        self.mining_blocked_until_release = event.button == 1
                        self.player.selected_slot = index
                        self.player.selected = self.player.hotbar[index] or None
                        return
                world_mouse = (mx + self.camera_x, my + self.camera_y)
                tx, ty = int(world_mouse[0] // TILE), int(world_mouse[1] // TILE)
                bed_distance = math.hypot(tx * TILE + 16 - self.player.x,
                                          ty * TILE + 16 - self.player.y)
                if event.button == 1 and self.world.get(tx, ty) == "bed" and bed_distance <= 160:
                    self.mining_blocked_until_release = True
                    self.world.spawn = [tx, ty]
                    self.reset_mining()
                    if NIGHT_START <= self.world_tick % DAY_CYCLE_LENGTH:
                        self.world_tick = DAY_CYCLE_LENGTH - 8
                        self.world.day_time = self.world_tick
                        self.message = "You sleep until sunrise"
                    else:
                        self.message = "Spawn point set at this bed"
                    self.message_timer = 2
                elif event.button == 1 and any(
                    mob.rect().inflate(34, 30).collidepoint(world_mouse)
                    for group in self.mobs() for mob in group
                ):
                    self.mining_blocked_until_release = True
                    self.reset_mining()
                    self.attack(world_mouse)
                elif event.button == 1:
                    self.mining_blocked_until_release = False
                    self.begin_mining(world_mouse)
                elif event.button == 3:
                    self.reset_mining()
                    self.mine_or_place(world_mouse, event.button == 3)
