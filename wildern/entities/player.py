"""The player and the playable characters."""

import pygame

from wildern.blocks import (
    ARMOR_PROTECTION, FLUID_TILES, ITEMS, LAVA_TILES, SOLID_TILES, WATER_TILES,
)
from wildern.settings import (
    HOTBAR_SIZE, ICE_ACCELERATION, SHORE_LAVA_JUMP_SPEED, SHORE_WATER_JUMP_SPEED, TILE, WORLD_H,
)
from wildern.utils import clamp

CHARACTERS = [
    {"name": "Ranger", "color": (70, 145, 220), "speed": 1.08},
    {"name": "Explorer", "color": (235, 176, 62), "speed": 1.12},
    {"name": "Gardener", "color": (83, 178, 99), "speed": 1.03},
]


class Player:
    def __init__(self, world, character):
        self.character = character
        center = world.width // 2
        spawn_x = next(
            (x for radius in range(world.width)
             for x in (center - radius, center + radius)
             if 0 <= x < world.width and any(world.get(x, y) == "grass"
                                         for y in range(WORLD_H // 2))),
            center,
        )
        ground_y = next((y for y in range(WORLD_H // 2)
                         if world.get(spawn_x, y) == "grass"), 24)
        self.x = spawn_x * TILE + TILE // 2
        self.y = max(40, ground_y * TILE - 48)
        self.w, self.h = 24, 48
        self.vx = 0
        self.vy = 0
        self.on_ground = False
        self.on_ice = False
        self.facing = 1
        self.health = 100
        self.hunger = 100
        self.fall_speed = 0
        self.fall_distance = 0
        self.regeneration_timer = 0
        self.underwater_timer = 0
        self.lava_timer = 0
        self.armor = None
        self.inventory = {item: 0 for item in ITEMS}
        self.hotbar = [""] * HOTBAR_SIZE
        self.selected_slot = 0
        self.selected = None
        self.attack_cooldown = 0
        self.attack_animation_timer = 0
        self.attack_animation_duration = 0.24
        self.attack_direction = 1
        self.walk_time = 0.0

    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y), self.w, self.h)

    def collides(self, world):
        rect = self.rect()
        for ty in range(max(0, rect.top // TILE), min(WORLD_H, (rect.bottom - 1) // TILE + 1)):
            for tx in range(max(0, rect.left // TILE), min(world.width, (rect.right - 1) // TILE + 1)):
                if world.get(tx, ty) in SOLID_TILES:
                    if rect.colliderect(pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)):
                        return True
        return False

    def in_water(self, world):
        rect = self.rect()
        for ty in range(max(0, rect.top // TILE), min(WORLD_H, rect.bottom // TILE + 1)):
            for tx in range(max(0, rect.left // TILE), min(world.width, rect.right // TILE + 1)):
                if world.get(tx, ty) in WATER_TILES:
                    return True
        return False

    def in_lava(self, world):
        rect = self.rect()
        for ty in range(max(0, rect.top // TILE), min(WORLD_H, rect.bottom // TILE + 1)):
            for tx in range(max(0, rect.left // TILE), min(world.width, rect.right // TILE + 1)):
                if world.get(tx, ty) in LAVA_TILES:
                    return True
        return False

    def take_damage(self, amount):
        protection = ARMOR_PROTECTION.get(self.armor, 0)
        self.health = max(0, self.health - amount * (1 - protection))

    def update_attack_animation(self, dt):
        self.attack_animation_timer = max(0, self.attack_animation_timer - dt)

    def is_underwater(self, world):
        head_x = int(self.x // TILE)
        head_y = int((self.y + 10) // TILE)
        return world.get(head_x, head_y) in WATER_TILES

    def standing_on_ice(self, world):
        """Call while the feet are pressed into the ground; any other block gives grip."""
        rect = self.rect()
        ty = (rect.bottom - 1) // TILE
        ground = {world.get(tx, ty) for tx in range(max(0, rect.left // TILE),
                                                    (rect.right - 1) // TILE + 1)}
        return ground & SOLID_TILES == {"ice"}

    def fluid_in_fall_path(self, world, next_y):
        rect = self.rect()
        left = max(0, rect.left // TILE)
        right = min(world.width, (rect.right - 1) // TILE + 1)
        top = max(0, int(self.y // TILE))
        bottom = min(WORLD_H, int((next_y + self.h - 1) // TILE) + 1)
        return any(
            world.get(tx, ty) in FLUID_TILES
            for tx in range(left, right)
            for ty in range(top, bottom)
        )

    def near_fluid_shore(self, world):
        rect = self.rect()
        start_x = max(0, (rect.left - TILE) // TILE)
        end_x = min(world.width, (rect.right + TILE) // TILE + 1)
        start_y = max(0, (rect.bottom - int(1.5 * TILE)) // TILE)
        end_y = min(WORLD_H, (rect.bottom + TILE) // TILE + 1)
        for tx in range(start_x, end_x):
            block_left = tx * TILE
            horizontal_gap = max(block_left - rect.right,
                                 rect.left - (block_left + TILE), 0)
            if horizontal_gap > TILE:
                continue
            for ty in range(start_y, end_y):
                if world.get(tx, ty) not in SOLID_TILES:
                    continue
                vertical_gap = ty * TILE - rect.bottom
                if -1.5 * TILE <= vertical_gap <= TILE:
                    return True
        return False

    def update(self, world, keys, dt, world_name):
        left = keys[pygame.K_a] or keys[pygame.K_LEFT]
        right = keys[pygame.K_d] or keys[pygame.K_RIGHT]
        down = keys[pygame.K_s] or keys[pygame.K_DOWN]
        move = (1 if right else 0) - (1 if left else 0)
        if move:
            self.facing = move
            self.walk_time += dt * 9
        swimming = self.in_water(world) or self.in_lava(world)
        target_vx = move * 210 * self.character["speed"]
        if self.on_ice and not swimming:
            # Sliding carries on through a jump, until the player lands on something else.
            change = ICE_ACCELERATION * dt
            self.vx += clamp(target_vx - self.vx, -change, change)
        else:
            self.vx = target_vx
        in_lava = self.in_lava(world)
        diving = swimming and down
        shore_jump = swimming and self.near_fluid_shore(world)
        if ((keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE])
                and (self.on_ground or swimming)):
            self.vy = (
                    -SHORE_LAVA_JUMP_SPEED if in_lava else -SHORE_WATER_JUMP_SPEED
            ) if shore_jump else (-240 if in_lava else -430)

        self.x += self.vx * dt
        if self.collides(world):
            self.x -= self.vx * dt
            self.vx = 0

        gravity = (650 if in_lava else 700) if diving else (
            180 if in_lava else 350 if swimming else 1100)
        self.vy = min(700, self.vy + gravity * dt)
        if swimming:
            swim_rise_limit = (
                (-SHORE_LAVA_JUMP_SPEED if in_lava else -SHORE_WATER_JUMP_SPEED)
                if shore_jump
                else (-65 if in_lava else -150)
            )
            self.vy = max(self.vy, swim_rise_limit)
            self.vy = min(
                self.vy,
                (320 if not in_lava else 300) if diving
                else (115 if not in_lava else 165),
            )
        next_y = self.y + self.vy * dt
        fell_into_fluid = self.in_water(world) or self.in_lava(world) or (
            self.vy > 0 and self.fluid_in_fall_path(world, next_y)
        )
        if self.vy > 0 and not fell_into_fluid:
            self.fall_distance += self.vy * dt
        self.y = next_y
        if self.collides(world):
            if self.vy > 0:
                self.on_ice = self.standing_on_ice(world)
            self.y -= self.vy * dt
            if self.vy > 0:
                self.on_ground = True
                if self.fall_distance >= 12 * TILE and not fell_into_fluid:
                    blocks_fallen = self.fall_distance / TILE
                    damage = min(75, max(5, int((blocks_fallen - 11) * 5)))
                    self.take_damage(damage)
                    self.fall_speed = self.vy
                self.fall_distance = 0
            self.vy = 0
        else:
            self.on_ground = False
        if fell_into_fluid:
            self.fall_distance = 0

        self.x = clamp(self.x, self.w / 2, world.width * TILE - self.w / 2)
