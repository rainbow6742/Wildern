"""The player and the playable characters."""

import math

import pygame

from wildern.blocks import (
    ARMOR_PROTECTION, FLUID_TILES, ITEMS, LAVA_TILES, SOLID_TILES, WATER_TILES,
)
from wildern.entities.physics import Box, lift_out_of_blocks, move_axis, solid_cells, touches
from wildern.settings import (
    FOOD_REGEN_DURATION, HOTBAR_SIZE, ICE_ACCELERATION, SHORE_LAVA_JUMP_SPEED,
    SHORE_WATER_JUMP_SPEED, TILE, WORLD_D,
)
from wildern.utils import clamp

CHARACTERS = [
    {"name": "Ranger", "color": (70, 145, 220), "speed": 1.08},
    {"name": "Explorer", "color": (235, 176, 62), "speed": 1.12},
    {"name": "Gardener", "color": (83, 178, 99), "speed": 1.03},
]
FORWARD_KEYS = (pygame.K_w, pygame.K_UP)
BACK_KEYS = (pygame.K_s, pygame.K_DOWN)
LEFT_KEYS = (pygame.K_a, pygame.K_LEFT)
RIGHT_KEYS = (pygame.K_d, pygame.K_RIGHT)
DIVE_KEYS = (pygame.K_LSHIFT, pygame.K_RSHIFT)
WALK_SPEED = 210
EYE_DEPTH = 8  # from the top of the head down to the eyes
MAX_PITCH = math.radians(89)
SAVED_FIELDS = (
    "x", "y", "z", "yaw", "pitch", "health", "hunger", "regeneration_timer",
    "underwater_timer", "lava_timer", "armor", "inventory", "selected", "selected_slot",
    "hotbar",
)


class Player:
    def __init__(self, world, character):
        self.character = character
        self.width, self.height = 24, 48
        self.stand_on(*world.find_spawn())
        self.yaw = 0.0  # 0 looks along +x, and a quarter turn right along +z
        self.pitch = 0.0  # up is positive
        self.vx = self.vy = self.vz = 0
        self.on_ground = False
        self.on_ice = False
        self.health = 100
        self.hunger = 100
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
        self.walk_time = 0.0

    def to_save(self):
        return {"character": self.character["name"],
                **{field: getattr(self, field) for field in SAVED_FIELDS}}

    def restore(self, saved, world):
        """Continue from what to_save returned; older saves may lack some of it."""
        self.x = clamp(saved.get("x", self.x), self.width / 2,
                       world.width * TILE - self.width / 2)
        self.y = saved.get("y", self.y)
        self.z = clamp(saved.get("z", (WORLD_D // 2 + 0.5) * TILE), self.width / 2,
                       WORLD_D * TILE - self.width / 2)
        self.yaw = saved.get("yaw", 0.0)
        self.pitch = saved.get("pitch", 0.0)
        self.health = saved.get("health", 100)
        self.hunger = saved.get("hunger", 100)
        self.regeneration_timer = clamp(saved.get("regeneration_timer", 0),
                                        0, FOOD_REGEN_DURATION)
        self.underwater_timer = max(0, saved.get("underwater_timer", 0))
        self.lava_timer = max(0, saved.get("lava_timer", 0))
        if saved.get("armor") in ARMOR_PROTECTION:
            self.armor = saved["armor"]
        self.inventory.update(saved.get("inventory", {}))
        self.hotbar = saved.get("hotbar", [""] * HOTBAR_SIZE)
        self.selected_slot = saved.get("selected_slot", 0)
        self.selected = saved.get("selected")
        if self.selected not in self.inventory:
            self.selected = self.hotbar[self.selected_slot]
        if self.selected and not any(self.hotbar):
            self.hotbar[0] = self.selected

    def stand_on(self, tx, ty, tz):
        self.x = (tx + 0.5) * TILE
        self.y = float(ty * TILE - self.height)
        self.z = (tz + 0.5) * TILE

    def box(self):
        return Box.around(self.x, self.y, self.z, self.width, self.height)

    def cell(self):
        """The block the player's head is in."""
        return tuple(int(value // TILE) for value in self.eye())

    def center(self):
        return self.x, self.y + self.height / 2, self.z

    def eye(self):
        return self.x, self.y + EYE_DEPTH, self.z

    def look_direction(self):
        flat = math.cos(self.pitch)
        return (flat * math.cos(self.yaw), -math.sin(self.pitch), flat * math.sin(self.yaw))

    def turn(self, right, up):
        self.yaw = (self.yaw + right) % math.tau
        self.pitch = clamp(self.pitch + up, -MAX_PITCH, MAX_PITCH)

    def in_water(self, world):
        return touches(self.box(), world, WATER_TILES)

    def in_lava(self, world):
        return touches(self.box(), world, LAVA_TILES)

    def is_underwater(self, world):
        return world.get(*self.cell()) in WATER_TILES

    def take_damage(self, amount):
        protection = ARMOR_PROTECTION.get(self.armor, 0)
        self.health = max(0, self.health - amount * (1 - protection))

    def update_attack_animation(self, dt):
        self.attack_animation_timer = max(0, self.attack_animation_timer - dt)

    def attack_progress(self):
        """0 when an attack starts, 1 when it is over."""
        return 1 - self.attack_animation_timer / self.attack_animation_duration

    def standing_on_ice(self, world):
        """Any other block underfoot gives grip."""
        x, _, z = self.center()
        feet = Box.around(x, self.y + self.height, z, self.width, 1)
        return {world.get(*cell) for cell in solid_cells(feet, world)} == {"ice"}

    def near_fluid_shore(self, world):
        """Whether there is a block to climb onto, up to one and a half blocks up."""
        half, feet = self.width / 2 + TILE, self.y + self.height
        shore = Box((self.x - half, feet - 1.5 * TILE, self.z - half),
                    (self.x + half, feet + TILE, self.z + half))
        return touches(shore, world, SOLID_TILES)

    def update(self, world, keys, dt):
        lift_out_of_blocks(self, world)
        in_lava = self.in_lava(world)
        swimming = in_lava or self.in_water(world)
        self.walk(keys, dt, swimming)
        for axis, speed in (("x", "vx"), ("z", "vz")):
            if move_axis(self, world, axis, getattr(self, speed) * dt):
                setattr(self, speed, 0)

        diving = swimming and any(keys[key] for key in DIVE_KEYS)
        shore_jump = swimming and self.near_fluid_shore(world)
        if keys[pygame.K_SPACE] and (self.on_ground or swimming):
            if shore_jump:
                self.vy = -SHORE_LAVA_JUMP_SPEED if in_lava else -SHORE_WATER_JUMP_SPEED
            else:
                self.vy = -240 if in_lava else -430
        if swimming:
            self.sink(dt, in_lava, diving, shore_jump)
        else:
            self.vy = min(700, self.vy + 1100 * dt)
        self.fall(world, dt, swimming)

        self.x = clamp(self.x, self.width / 2, world.width * TILE - self.width / 2)
        self.z = clamp(self.z, self.width / 2, WORLD_D * TILE - self.width / 2)

    def walk(self, keys, dt, swimming):
        """Set the sideways speed from the movement keys, relative to where the player looks."""
        def pressed(options):
            return any(keys[key] for key in options)

        forward = pressed(FORWARD_KEYS) - pressed(BACK_KEYS)
        right = pressed(RIGHT_KEYS) - pressed(LEFT_KEYS)
        target_x = target_z = 0.0
        if forward or right:
            yaw = self.yaw + math.atan2(right, forward)
            speed = WALK_SPEED * self.character["speed"]
            target_x, target_z = math.cos(yaw) * speed, math.sin(yaw) * speed
            self.walk_time += dt * 9
        if self.on_ice and not swimming:
            # Sliding carries on through a jump, until the player lands on something else.
            change_x, change_z = target_x - self.vx, target_z - self.vz
            change = math.hypot(change_x, change_z)
            share = min(1, ICE_ACCELERATION * dt / change) if change else 0
            self.vx += change_x * share
            self.vz += change_z * share
        else:
            self.vx, self.vz = target_x, target_z

    def sink(self, dt, in_lava, diving, shore_jump):
        if diving:
            gravity, sink_limit = (650, 300) if in_lava else (700, 320)
        else:
            gravity, sink_limit = (180, 165) if in_lava else (350, 115)
        if shore_jump:
            rise_limit = SHORE_LAVA_JUMP_SPEED if in_lava else SHORE_WATER_JUMP_SPEED
        else:
            rise_limit = 65 if in_lava else 150
        self.vy = clamp(self.vy + gravity * dt, -rise_limit, sink_limit)

    def fall(self, world, dt, swimming):
        """Move up or down, and take damage from landing after a long fall."""
        distance = self.vy * dt
        landed = move_axis(self, world, "y", distance)
        if swimming or touches(self.box(), world, FLUID_TILES):
            self.fall_distance = 0
        elif distance > 0:
            self.fall_distance += distance
        self.on_ground = landed and distance > 0
        if self.on_ground:
            self.on_ice = self.standing_on_ice(world)
            blocks_fallen = self.fall_distance / TILE
            if blocks_fallen >= 12:
                self.take_damage(min(75, max(5, int((blocks_fallen - 11) * 5))))
            self.fall_distance = 0
        if landed:
            self.vy = 0
