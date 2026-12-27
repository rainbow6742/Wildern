"""Mining and placing blocks."""

import math
import random

import pygame

from wildern.blocks import (
    COLORS, FLUID_TILES, MINED_BACKGROUNDS, MINING_REQUIREMENTS, PICKAXE_TIERS, SOLID_TILES,
)
from wildern.settings import TILE, WORLD_H
from wildern.utils import clamp


class MiningMixin:
    def mine_or_place(self, world_mouse, place):
        tx = int(world_mouse[0] // TILE)
        ty = int(world_mouse[1] // TILE)
        if not (0 <= tx < self.world.width and 0 <= ty < WORLD_H):
            return
        if not place:
            tile = self.world.get(tx, ty)
            if tile and tile != "bedrock" and tile not in FLUID_TILES:
                target = self.reachable_mining_block(tx, ty)
                if not target:
                    self.message = "A wall blocks your reach"
                    self.message_timer = 1.5
                    return
                tx, ty = target
        if not place and not self.within_mining_reach(tx, ty):
            self.message = "Too far away"
            self.message_timer = 1.5
            return
        if place and math.hypot(
                tx * TILE + TILE / 2 - self.player.x,
                ty * TILE + TILE / 2 - (self.player.y + self.player.h / 2),
        ) > 5 * TILE:
            self.message = "Too far away"
            self.message_timer = 1.5
            return
        if place:
            tile = self.player.selected
            placeable = {"dirt", "stone", "deepslate", "wood", "leaf", "sand", "snow", "ice",
                         "planks", "workbench", "torch", "bed"}
            destination = self.world.get(tx, ty)
            if (tile in placeable and self.player.inventory[tile] > 0
                    and (destination is None or destination in FLUID_TILES)):
                target = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
                if not target.colliderect(self.player.rect()):
                    self.world.set(tx, ty, tile)
                    self.player.inventory[tile] -= 1
        else:
            tile = self.world.get(tx, ty)
            if tile == "bedrock":
                self.message = "Bedrock blocks your reach"
                self.message_timer = 1.5
                return
            if tile and tile != "bedrock" and tile not in FLUID_TILES:
                required = MINING_REQUIREMENTS.get(tile)
                can_collect = (
                    not required
                    or PICKAXE_TIERS.get(self.player.selected, 0)
                    >= PICKAXE_TIERS[required]
                )
                self.spawn_mining_particles(tx, ty, tile)
                if tile == "bed" and self.world.spawn == [tx, ty]:
                    self.world.spawn = None
                self.world.set(tx, ty, None)
                background = MINED_BACKGROUNDS.get(tile)
                if background:
                    self.world.backgrounds[(tx, ty)] = background
                drop = "dirt" if tile == "grass" else tile
                if can_collect and drop in self.player.inventory:
                    self.player.inventory[drop] += 1
                    self.assign_hotbar(drop)
                    self.message = f"+1 {drop.replace('_', ' ')}"
                    self.message_timer = 1.2
                elif required:
                    self.message = (
                        f"Needs a {required.replace('_', ' ')} to collect "
                        f"{drop.replace('_', ' ')}"
                    )
                    self.message_timer = 2
                if tile == "leaf" and random.random() < 0.06:
                    self.player.inventory["apple"] += 1
                    self.assign_hotbar("apple")

    def within_mining_reach(self, tx, ty):
        center_x = tx * TILE + TILE / 2
        center_y = ty * TILE + TILE / 2
        player_center_y = self.player.y + self.player.h / 2
        return math.hypot(center_x - self.player.x,
                          center_y - player_center_y) <= 5 * TILE

    def mining_time(self, tile):
        hardness = {
            "grass": 0.32, "dirt": 0.32, "sand": 0.24, "leaf": 0,
            "snow": 0.24, "ice": 0.6,
            "wood": 1.0, "planks": 0.55, "workbench": 0.75, "bed": 0.45,
            "stone": 1.35, "deepslate": 2.2, "coal": 1.4, "copper": 1.75,
            "iron": 1.85, "diamond": 2.6, "torch": 0.1,
        }.get(tile, 0.5)
        tier = PICKAXE_TIERS.get(self.player.selected, 0)
        if tier:
            hardness *= max(0.45, 1 - tier * 0.16)
        return hardness

    def begin_mining(self, world_mouse):
        tx, ty = int(world_mouse[0] // TILE), int(world_mouse[1] // TILE)
        tile = self.world.get(tx, ty)
        if not tile or tile == "bedrock" or tile in FLUID_TILES:
            self.reset_mining()
            return
        target = self.reachable_mining_block(tx, ty)
        if target:
            tx, ty = target
            tile = self.world.get(tx, ty)
        else:
            self.message = "A wall blocks your reach"
            self.message_timer = 1.5
            self.mining_blocked_until_release = True
            self.reset_mining()
            return
        if tile == "bedrock":
            self.message = "Bedrock blocks your reach"
            self.message_timer = 1.5
            self.mining_blocked_until_release = True
            self.reset_mining()
            return
        if not self.within_mining_reach(tx, ty):
            self.message = "Too far away"
            self.message_timer = 1.5
            self.reset_mining()
            return
        if self.mining_target != (tx, ty) or self.mining_tool != self.player.selected:
            self.mining_target = (tx, ty)
            self.mining_elapsed = 0
            self.mining_duration = self.mining_time(tile)
            self.mining_tool = self.player.selected

    def blocking_tile_on_path(self, tx, ty):
        start_x = self.player.x
        start_y = self.player.y + self.player.h / 2
        end_x = tx * TILE + TILE / 2
        end_y = ty * TILE + TILE / 2
        distance = math.hypot(end_x - start_x, end_y - start_y)
        steps = max(1, math.ceil(distance / (TILE / 8)))
        for step in range(1, steps):
            fraction = step / steps
            x = int((start_x + (end_x - start_x) * fraction) // TILE)
            y = int((start_y + (end_y - start_y) * fraction) // TILE)
            if (x, y) != (tx, ty) and self.world.get(x, y) in SOLID_TILES:
                return x, y
        return None

    def reachable_mining_block(self, tx, ty):
        visited = set()
        while True:
            blocker = self.blocking_tile_on_path(tx, ty)
            if not blocker:
                return tx, ty
            if blocker in visited:
                return None
            visited.add(blocker)
            tx, ty = blocker

    def reset_mining(self):
        self.mining_target = None
        self.mining_elapsed = 0
        self.mining_duration = 0
        self.mining_tool = None

    def update_mining(self, dt):
        if (self.inventory_open or self.mining_blocked_until_release
                or not pygame.mouse.get_pressed()[0]):
            self.reset_mining()
            return
        mx, my = pygame.mouse.get_pos()
        world_mouse = (mx + self.camera_x, my + self.camera_y)
        self.begin_mining(world_mouse)
        if not self.mining_target:
            return
        if self.mining_duration <= 0:
            tx, ty = self.mining_target
            block_center = (tx * TILE + TILE / 2, ty * TILE + TILE / 2)
            self.mine_or_place(block_center, False)
            self.reset_mining()
            return
        self.mining_elapsed += dt
        if self.mining_elapsed >= self.mining_duration:
            tx, ty = self.mining_target
            block_center = (tx * TILE + TILE / 2, ty * TILE + TILE / 2)
            self.mine_or_place(block_center, False)
            self.reset_mining()

    def spawn_mining_particles(self, tx, ty, tile):
        base = COLORS.get(tile, (175, 175, 175))
        for _ in range(9):
            color = tuple(clamp(channel + random.randint(-24, 24), 0, 255)
                          for channel in base)
            self.mining_particles.append({
                "x": tx * TILE + random.uniform(7, TILE - 7),
                "y": ty * TILE + random.uniform(7, TILE - 7),
                "vx": random.uniform(-95, 95),
                "vy": random.uniform(-150, -35),
                "life": random.uniform(0.25, 0.55),
                "color": color,
            })

    def update_mining_particles(self, dt):
        for particle in self.mining_particles:
            particle["life"] -= dt
            particle["vy"] += 360 * dt
            particle["x"] += particle["vx"] * dt
            particle["y"] += particle["vy"] * dt
        self.mining_particles = [
            particle for particle in self.mining_particles if particle["life"] > 0
        ]
