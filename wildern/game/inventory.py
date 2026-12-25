"""The hotbar, crafting and the workbench."""

import math

import pygame

from wildern.blocks import ARMOR_PROTECTION, HANDCRAFT_OUTPUTS, ITEMS, ITEM_SLOT_LABELS, RECIPES
from wildern.settings import CRAFTING_ROW_HEIGHT, CRAFTING_VISIBLE_ROWS, TILE, WORLD_H
from wildern.utils import clamp


class InventoryMixin:
    def recipe_costs(self, costs):
        return " + ".join(f"{count} {item.replace('_', ' ')}" for item, count in costs.items())

    def visible_recipes(self):
        recipes = [
            (index, recipe)
            for index, recipe in enumerate(RECIPES)
            if self.workbench_open or recipe[1] in HANDCRAFT_OUTPUTS
        ]
        maximum_scroll = max(0, len(recipes) - CRAFTING_VISIBLE_ROWS)
        self.crafting_scroll = clamp(self.crafting_scroll, 0, maximum_scroll)
        return recipes[self.crafting_scroll:
                       self.crafting_scroll + CRAFTING_VISIBLE_ROWS]

    def craft(self, recipe_index):
        name, output, costs, amount = RECIPES[recipe_index]
        if output not in HANDCRAFT_OUTPUTS and not self.workbench_open:
            self.message = "Use a placed workbench to craft this"
            self.message_timer = 2
            return
        if not all(self.player.inventory[item] >= count for item, count in costs.items()):
            self.message = "Not enough materials"
            self.message_timer = 2
            return
        for item, count in costs.items():
            self.player.inventory[item] -= count
        self.player.inventory[output] += amount
        if output not in ARMOR_PROTECTION:
            self.assign_hotbar(output)
        self.message = f"Crafted {name}"
        self.inventory_message = self.message
        self.message_timer = 2

    def nearby_workbench(self):
        center_x = int(self.player.x // TILE)
        center_y = int((self.player.y + self.player.h / 2) // TILE)
        workbenches = []
        for tx in range(max(0, center_x - 3), min(self.world.width, center_x + 4)):
            for ty in range(max(0, center_y - 3), min(WORLD_H, center_y + 4)):
                if self.world.get(tx, ty) != "workbench":
                    continue
                distance = math.hypot(
                    tx * TILE + TILE / 2 - self.player.x,
                    ty * TILE + TILE / 2 - (self.player.y + self.player.h / 2),
                )
                if distance <= 3 * TILE and not self.blocking_tile_on_path(tx, ty):
                    workbenches.append((distance, tx, ty))
        return min(workbenches)[1:] if workbenches else None

    def interact_with_workbench(self):
        if self.workbench_open:
            self.workbench_open = False
            self.inventory_open = False
            self.crafting_scroll = 0
            return
        if not self.nearby_workbench():
            self.message = "Place a workbench nearby to craft advanced items"
            self.message_timer = 2
            return
        self.workbench_open = True
        self.inventory_open = True
        self.crafting_scroll = 0
        self.inventory_message = "Workbench open; press Enter to close"

    def assign_hotbar(self, item):
        if item not in self.player.hotbar:
            for index, existing in enumerate(self.player.hotbar):
                if not existing:
                    self.player.hotbar[index] = item
                    if index == self.player.selected_slot:
                        self.player.selected = item
                    break

    def refresh_hotbar(self):
        for index, item in enumerate(self.player.hotbar):
            if item and self.player.inventory.get(item, 0) <= 0:
                self.player.hotbar[index] = ""
        self.player.selected = self.player.hotbar[self.player.selected_slot] or None

    def handle_inventory_click(self, pos):
        slot_size, column_gap, row_gap, columns = 52, 8, 4, 6
        for index, item in enumerate(ITEMS):
            rect = pygame.Rect(100 + (index % columns) * (slot_size + column_gap),
                               145 + (index // columns) * (slot_size + row_gap),
                               slot_size, slot_size)
            if rect.collidepoint(pos):
                self.inventory_selected_item = item
                if self.player.inventory.get(item, 0) > 0:
                    if item in ARMOR_PROTECTION:
                        self.player.inventory[item] -= 1
                        if self.player.armor:
                            self.player.inventory[self.player.armor] += 1
                        self.player.armor = item
                        self.message = f"Equipped {ITEM_SLOT_LABELS[item]}"
                        self.inventory_message = self.message
                        self.message_timer = 1.5
                    else:
                        self.player.hotbar[self.player.selected_slot] = item
                        self.player.selected = item
                        self.inventory_message = f"Selected {ITEM_SLOT_LABELS[item]}"
                else:
                    self.message = f"{item.replace('_', ' ').title()} (0)"
                    self.inventory_message = self.message
                    self.message_timer = 1.5
                return
        for row, (index, _) in enumerate(self.visible_recipes()):
            rect = pygame.Rect(515, 145 + row * CRAFTING_ROW_HEIGHT, 340, 36)
            if rect.collidepoint(pos):
                self.craft(index)
                return
