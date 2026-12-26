"""Drawing the HUD, hotbar, inventory screen and item icons."""

import math

import pygame

from wildern.blocks import (
    ARMOR_PROTECTION, COLORS, HANDCRAFT_OUTPUTS, ITEMS, ITEM_DESCRIPTIONS, ITEM_SLOT_LABELS,
    ORE_TILES, PICKAXE_TIERS, RECIPES,
)
from wildern.settings import (
    CRAFTING_ROW_HEIGHT, CRAFTING_VISIBLE_ROWS, DROWNING_DAMAGE_RATE, DROWNING_GRACE_PERIOD,
    FOOD_REGEN_RATE, HEIGHT, HOTBAR_SIZE, LAVA_DAMAGE_RATE, WIDTH,
)
from wildern.utils import clamp


class HudMixin:
    def notify(self, text, seconds=2):
        """Show a message at the top of the screen for a while."""
        self.message = text
        self.message_timer = seconds

    def item_icon(self, item, rect, muted=False):
        if not item:
            return
        color = COLORS.get(item, (210, 210, 210))
        if muted:
            color = tuple(max(48, channel // 3) for channel in color)
        icon = pygame.Rect(rect.x + 13, rect.y + 10, 25, 25)
        pygame.draw.rect(self.screen, color, icon, border_radius=4)
        pygame.draw.rect(self.screen, tuple(max(0, c - 35) for c in color),
                         icon, 2, border_radius=4)
        detail = tuple(min(255, channel + 45) for channel in color)
        shadow = tuple(max(0, channel - 50) for channel in color)
        if item in PICKAXE_TIERS:
            pygame.draw.line(self.screen, (104, 73, 48),
                             (icon.left + 6, icon.bottom - 4),
                             (icon.right - 5, icon.top + 6), 4)
            pygame.draw.line(self.screen, detail,
                             (icon.left + 4, icon.top + 8),
                             (icon.right - 3, icon.top + 5), 5)
        elif item in ARMOR_PROTECTION:
            pygame.draw.polygon(self.screen, detail, (
                (icon.centerx, icon.top + 4), (icon.right - 4, icon.top + 8),
                (icon.right - 6, icon.bottom - 7), (icon.centerx, icon.bottom - 3),
                (icon.left + 6, icon.bottom - 7), (icon.left + 4, icon.top + 8),
            ))
            pygame.draw.line(self.screen, shadow,
                             (icon.centerx, icon.top + 7),
                             (icon.centerx, icon.bottom - 6), 2)
        elif item in ("fish", "squid", "larom"):
            pygame.draw.ellipse(self.screen, detail,
                                (icon.left + 4, icon.top + 7, 16, 11))
            pygame.draw.polygon(self.screen, shadow, (
                (icon.right - 6, icon.centery),
                (icon.right - 2, icon.top + 6),
                (icon.right - 2, icon.bottom - 6),
            ))
            pygame.draw.circle(self.screen, (245, 240, 218),
                               (icon.left + 9, icon.centery), 2)
        elif item == "apple":
            pygame.draw.circle(self.screen, detail, (icon.centerx, icon.centery + 2), 8)
            pygame.draw.line(self.screen, shadow, (icon.centerx, icon.top + 7),
                             (icon.centerx + 2, icon.top + 3), 2)
            pygame.draw.ellipse(self.screen, (113, 180, 83),
                                (icon.centerx + 1, icon.top + 3, 8, 4))
        elif item in ("wood", "planks", "workbench"):
            for offset in (7, 14, 21):
                pygame.draw.line(self.screen, shadow,
                                 (icon.left + 3, icon.top + offset),
                                 (icon.right - 3, icon.top + offset), 2)
        elif item == "leaf":
            for point in ((8, 8), (17, 7), (11, 16), (19, 17)):
                pygame.draw.circle(self.screen, detail,
                                   (icon.left + point[0], icon.top + point[1]), 3)
        elif item == "torch":
            pygame.draw.line(self.screen, shadow,
                             (icon.centerx, icon.bottom - 4),
                             (icon.centerx, icon.top + 9), 4)
            pygame.draw.polygon(self.screen, (255, 224, 112), (
                (icon.centerx, icon.top + 2), (icon.centerx + 5, icon.top + 10),
                (icon.centerx, icon.top + 13), (icon.centerx - 4, icon.top + 9),
            ))
        elif item == "stick":
            pygame.draw.line(self.screen, detail,
                             (icon.left + 6, icon.bottom - 5),
                             (icon.right - 5, icon.top + 5), 4)
        elif item in ORE_TILES or item == "coal":
            for ox, oy in ((8, 8), (17, 10), (12, 17), (19, 19)):
                pygame.draw.circle(self.screen, detail,
                                   (icon.left + ox, icon.top + oy), 2)
        elif item in ("stone", "deepslate", "dirt", "sand", "snow", "ice"):
            pygame.draw.line(self.screen, detail, (icon.left + 5, icon.top + 8),
                             (icon.right - 5, icon.top + 8), 2)
            pygame.draw.line(self.screen, shadow, (icon.left + 5, icon.bottom - 8),
                             (icon.right - 5, icon.bottom - 8), 2)
        elif item == "bed":
            pygame.draw.rect(self.screen, detail,
                             (icon.left + 4, icon.centery, 17, 6), border_radius=2)
            pygame.draw.rect(self.screen, (240, 220, 184),
                             (icon.left + 5, icon.centery - 4, 7, 5), border_radius=2)

    def draw_hotbar(self):
        slot_size, gap = 48, 6
        width = HOTBAR_SIZE * slot_size + (HOTBAR_SIZE - 1) * gap + 20
        x0 = (WIDTH - width) // 2 + 10
        y0 = HEIGHT - slot_size - 13
        pygame.draw.rect(self.screen, (27, 35, 40),
                         (x0 - 10, y0 - 7, width, slot_size + 14), border_radius=8)
        for index, item in enumerate(self.player.hotbar):
            rect = pygame.Rect(x0 + index * (slot_size + gap), y0, slot_size, slot_size)
            fill = (83, 123, 86) if index == self.player.selected_slot else (53, 61, 65)
            pygame.draw.rect(self.screen, fill, rect, border_radius=5)
            pygame.draw.rect(self.screen, (239, 226, 178) if index == self.player.selected_slot
                             else (116, 128, 124), rect, 2, border_radius=5)
            number = self.small.render(str(index + 1), True, (221, 226, 218))
            self.screen.blit(number, (rect.x + 3, rect.y + 2))
            self.item_icon(item, rect)
            if item and self.player.inventory.get(item, 0) > 1:
                count = self.small.render(str(self.player.inventory[item]), True, (255, 255, 255))
                self.screen.blit(count, (rect.right - count.get_width() - 3,
                                         rect.bottom - count.get_height() - 1))

    def draw_crosshair(self):
        if self.inventory_open:
            return
        for width, color in ((4, (30, 34, 36)), (2, (244, 247, 242))):
            for size in ((14 + width, width), (width, 14 + width)):
                bar = pygame.Rect((0, 0), size)
                bar.center = WIDTH // 2, HEIGHT // 2
                pygame.draw.rect(self.screen, color, bar)

    def draw_hud(self):
        if self.state != "playing":
            return
        panel = pygame.Rect(14, 14, 240, 66 if self.world.hunger else 48)
        pygame.draw.rect(self.screen, (30, 38, 44), panel, border_radius=8)
        pygame.draw.rect(self.screen, (225, 230, 224), panel, 2, border_radius=8)
        health = clamp(self.player.health / 100, 0, 1)
        pygame.draw.rect(self.screen, (70, 70, 70), (28, 27, 200, 12), border_radius=5)
        pygame.draw.rect(self.screen, (195, 70, 70), (28, 27, int(200 * health), 12), border_radius=5)
        self.screen.blit(self.small.render(f"Health {int(self.player.health)}", True,
                                           (245, 245, 245)), (28, 42))
        if self.world.hunger:
            hunger = clamp(self.player.hunger / 100, 0, 1)
            pygame.draw.rect(self.screen, (70, 70, 70), (28, 60, 200, 9), border_radius=5)
            pygame.draw.rect(self.screen, (220, 166, 62),
                             (28, 60, int(200 * hunger), 9), border_radius=5)
        if self.player.regeneration_timer > 0:
            effect = pygame.Rect(WIDTH - 222, 14, 208, 52)
            pygame.draw.rect(self.screen, (30, 48, 42), effect, border_radius=8)
            pygame.draw.rect(self.screen, (124, 191, 131), effect, 2, border_radius=8)
            level = self.small.render("1", True, (255, 255, 255))
            pygame.draw.circle(self.screen, (85, 151, 94), (effect.x + 24, effect.y + 26), 15)
            self.screen.blit(level, level.get_rect(center=(effect.x + 24, effect.y + 26)))
            name = self.small.render("Regeneration", True, (231, 245, 220))
            detail = self.small.render(
                f"+{int(FOOD_REGEN_RATE)} HP/s  "
                f"{math.ceil(self.player.regeneration_timer)}s",
                True, (190, 219, 190))
            self.screen.blit(name, (effect.x + 48, effect.y + 7))
            self.screen.blit(detail, (effect.x + 48, effect.y + 28))
        if self.player.underwater_timer > 0:
            effect = pygame.Rect(WIDTH - 222, 72, 208, 52)
            drowning = self.player.underwater_timer >= DROWNING_GRACE_PERIOD
            pygame.draw.rect(self.screen, (48, 39, 43) if drowning else (34, 48, 56),
                             effect, border_radius=8)
            pygame.draw.rect(self.screen, (199, 101, 100) if drowning else (111, 174, 202),
                             effect, 2, border_radius=8)
            if drowning:
                count = int(self.player.underwater_timer - DROWNING_GRACE_PERIOD) + 1
                name_text = "Drowning"
                detail_text = f"-{int(DROWNING_DAMAGE_RATE)} HP/s"
            else:
                count = math.ceil(DROWNING_GRACE_PERIOD - self.player.underwater_timer)
                name_text = "Underwater"
                detail_text = f"Drown in {count}s"
            badge = self.small.render(str(count), True, (255, 255, 255))
            badge_color = (164, 73, 77) if drowning else (69, 117, 139)
            pygame.draw.circle(self.screen, badge_color, (effect.x + 24, effect.y + 26), 15)
            self.screen.blit(badge, badge.get_rect(center=(effect.x + 24, effect.y + 26)))
            name = self.small.render(name_text, True, (245, 231, 228))
            detail = self.small.render(detail_text, True, (222, 200, 197))
            self.screen.blit(name, (effect.x + 48, effect.y + 7))
            self.screen.blit(detail, (effect.x + 48, effect.y + 28))
        if self.player.lava_timer > 0:
            effect = pygame.Rect(WIDTH - 222, 130, 208, 52)
            pygame.draw.rect(self.screen, (67, 37, 28), effect, border_radius=8)
            pygame.draw.rect(self.screen, (235, 119, 54), effect, 2, border_radius=8)
            count = int(self.player.lava_timer) + 1
            pygame.draw.circle(self.screen, (186, 72, 39),
                               (effect.x + 24, effect.y + 26), 15)
            badge = self.small.render(str(count), True, (255, 255, 255))
            self.screen.blit(badge, badge.get_rect(center=(effect.x + 24, effect.y + 26)))
            self.screen.blit(self.small.render("Lava", True, (255, 224, 207)),
                             (effect.x + 48, effect.y + 7))
            self.screen.blit(self.small.render(f"-{int(LAVA_DAMAGE_RATE)} HP/s",
                                               True, (246, 184, 145)),
                             (effect.x + 48, effect.y + 28))
        status = pygame.Rect(14, 89, 190, 30)
        pygame.draw.rect(self.screen, (30, 38, 44), status, border_radius=7)
        is_night = self.is_night()
        indicator = (232, 224, 167) if is_night else (255, 219, 102)
        pygame.draw.circle(self.screen, indicator, (29, 104), 7)
        if is_night:
            pygame.draw.circle(self.screen, (30, 38, 44), (33, 101), 6)
        status_text = "Night" if is_night else "Day"
        if self.player.armor:
            status_text += f"  â€¢  {self.player.armor.replace('_', ' ').title()}"
        self.screen.blit(self.small.render(status_text, True, (242, 240, 218)),
                         (43, 95))
        self.draw_hotbar()
        self.draw_crosshair()
        selected_name = self.player.selected.replace("_", " ").title() if self.player.selected else "Empty slot"
        selected_label = self.small.render(selected_name, True, (248, 241, 216))
        self.screen.blit(selected_label, selected_label.get_rect(
            center=(WIDTH // 2, HEIGHT - 78)))
        if self.message_timer > 0:
            label = self.font.render(self.message, True, (245, 247, 238))
            box = label.get_rect(center=(WIDTH // 2, 42))
            pygame.draw.rect(self.screen, (30, 38, 44), box.inflate(24, 14), border_radius=8)
            self.screen.blit(label, box)

    def draw_inventory(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((7, 12, 15, 205))
        self.screen.blit(shade, (0, 0))
        panel = pygame.Rect(74, 33, 812, 466)
        pygame.draw.rect(self.screen, (42, 52, 54), panel, border_radius=14)
        pygame.draw.rect(self.screen, (185, 183, 142), panel, 3, border_radius=14)
        title = self.font.render("YOUR PACK", True, (241, 220, 164))
        self.screen.blit(title, (100, 55))
        hint = self.small.render(
            "Fixed item slots â€¢ hover for names â€¢ Enter near a workbench to craft",
                                 True, (210, 218, 207))
        self.screen.blit(hint, (100, 83))

        self.screen.blit(self.small.render("ITEM SLOTS", True, (219, 228, 213)), (100, 119))
        slot_size, column_gap, row_gap, columns = 52, 8, 4, 6
        mouse_pos = pygame.mouse.get_pos()
        hovered_item = None
        for index, item in enumerate(ITEMS):
            x = 100 + (index % columns) * (slot_size + column_gap)
            y = 145 + (index // columns) * (slot_size + row_gap)
            rect = pygame.Rect(x, y, slot_size, slot_size)
            pygame.draw.rect(self.screen, (57, 68, 68), rect, border_radius=5)
            pygame.draw.rect(self.screen, (123, 137, 125), rect, 2, border_radius=5)
            count = self.player.inventory.get(item, 0)
            self.item_icon(item, rect, muted=not count)
            if count:
                count_label = self.small.render(str(count), True, (255, 255, 255))
                count_rect = count_label.get_rect(topright=(rect.right - 3, rect.top + 2))
                pygame.draw.rect(self.screen, (30, 37, 37), count_rect.inflate(4, 2),
                                 border_radius=4)
                self.screen.blit(count_label, count_rect)
            if rect.collidepoint(mouse_pos):
                hovered_item = item

        details_panel = pygame.Rect(100, 422, 352, 72)
        pygame.draw.rect(self.screen, (34, 43, 44), details_panel)
        pygame.draw.rect(self.screen, (123, 137, 125), details_panel, 1)
        details_item = hovered_item or self.inventory_selected_item
        self.screen.blit(self.tiny.render("ITEM DETAILS", True, (219, 228, 213)),
                         (108, 426))
        if details_item:
            item_name = ITEM_SLOT_LABELS.get(details_item, details_item.title())
            count = self.player.inventory.get(details_item, 0)
            self.screen.blit(self.small.render(
                f"{item_name} â€¢ {count} IN PACK", True, (248, 241, 216)),
                (108, 438))
            description = ITEM_DESCRIPTIONS.get(
                details_item, "A useful item for survival and crafting.")
            self.screen.blit(self.tiny.render(description, True, (210, 218, 207)),
                             (108, 456))
        else:
            self.screen.blit(self.tiny.render(
                "HOVER OVER OR SELECT AN ITEM", True, (176, 190, 178)),
                (108, 450))
        if self.inventory_message:
            self.screen.blit(self.tiny.render(
                self.inventory_message, True, (242, 235, 205)), (108, 477))
        pygame.draw.line(self.screen, (112, 124, 112), (490, 116), (490, 475), 2)
        crafting_title = "WORKBENCH" if self.workbench_open else "HAND CRAFTING"
        self.screen.blit(self.small.render(crafting_title, True, (219, 228, 213)),
                         (515, 119))
        for row, (index, (name, output, costs, amount)) in enumerate(
                self.visible_recipes()):
            rect = pygame.Rect(515, 145 + row * CRAFTING_ROW_HEIGHT, 340, 36)
            can_make = all(self.player.inventory[item] >= count for item, count in costs.items())
            color = (72, 111, 77) if can_make else (54, 61, 61)
            pygame.draw.rect(self.screen, color, rect, border_radius=6)
            pygame.draw.rect(self.screen, (121, 139, 119), rect, 1, border_radius=6)
            self.item_icon(output, pygame.Rect(rect.x + 2, rect.y + 1, 34, 34))
            text = self.small.render(f"{name}  ({self.recipe_costs(costs)})",
                                      True, (244, 241, 221) if can_make else (154, 163, 153))
            self.screen.blit(text, (rect.x + 44, rect.y + 11))
        recipe_count = len(RECIPES) if self.workbench_open else len(HANDCRAFT_OUTPUTS)
        if recipe_count > CRAFTING_VISIBLE_ROWS:
            first = self.crafting_scroll + 1
            last = min(recipe_count, first + CRAFTING_VISIBLE_ROWS - 1)
            self.screen.blit(self.tiny.render(
                f"WHEEL TO SCROLL {first}-{last}/{recipe_count}", True,
                (183, 197, 182)), (515, 466))
        if not self.workbench_open:
            note = self.small.render("Place a workbench, then press Enter.",
                                     True, (224, 206, 145))
            self.screen.blit(note, (515, 481))

    def draw_tooltip(self, text, pos):
        label = self.small.render(text, True, (255, 250, 225))
        rect = label.get_rect(topleft=(min(pos[0] + 12, WIDTH - label.get_width() - 16),
                                       min(pos[1] + 12, HEIGHT - label.get_height() - 14)))
        pygame.draw.rect(self.screen, (24, 29, 30), rect.inflate(12, 8), border_radius=4)
        pygame.draw.rect(self.screen, (207, 198, 155), rect.inflate(12, 8), 1, border_radius=4)
        self.screen.blit(label, rect)
