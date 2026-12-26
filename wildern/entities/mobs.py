"""Hostile and passive mobs."""

import math
import random

from wildern.blocks import LAVA_TILES, WATER_TILES
from wildern.entities.physics import Box, lift_out_of_blocks, move_axis
from wildern.settings import TILE, WORLD_D
from wildern.utils import clamp


class Mob:
    """What all mobs share. `y` is the top of the body and `yaw` the way it faces."""
    kind = ""
    loot = None
    health_range = (1, 1)
    width, height = 24, 24

    def __init__(self, x, y, z):
        self.x, self.y, self.z = float(x), float(y), float(z)
        self.vx = self.vy = self.vz = 0.0
        self.yaw = random.uniform(-math.pi, math.pi)
        self.walk_time = 0.0
        self.max_health = random.randint(*self.health_range)
        self.health = self.max_health
        self.attack_timer = 0

    @classmethod
    def on_block(cls, tx, ty, tz):
        """A mob standing on top of a block."""
        return cls((tx + 0.5) * TILE, ty * TILE - cls.height, (tz + 0.5) * TILE)

    def box(self):
        return Box.around(self.x, self.y, self.z, self.width, self.height)

    def center(self):
        return self.x, self.y + self.height / 2, self.z

    def touches_player(self, player, margin):
        return self.box().grown(margin).overlaps(player.box())

    def attack(self, player, damage, pause, dt, margin=6):
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.attack_timer == 0 and self.touches_player(player, margin):
            player.take_damage(damage)
            self.attack_timer = pause


class GroundMob(Mob):
    """Walks and jumps. Subclasses say how fast it chases the player and how hard it hits."""
    walk_speed = 0
    jump_speed = 300
    jump_pause = (0.8, 1.8)
    damage = 10
    attack_pause = 1.1

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.jump_timer = random.uniform(*self.jump_pause)
        self.on_ground = False

    def head_for(self, yaw, speed):
        self.yaw = yaw
        self.vx, self.vz = math.cos(yaw) * speed, math.sin(yaw) * speed

    def jump(self):
        self.vy = -self.jump_speed
        self.jump_timer = random.uniform(*self.jump_pause)
        self.on_ground = False

    def ready_to_jump(self, dt):
        if not self.on_ground:
            return False
        self.jump_timer -= dt
        return self.jump_timer <= 0

    def chase(self, player, dt):
        dx, dz = player.x - self.x, player.z - self.z
        distance = math.hypot(dx, dz)
        # Stop in front of the player instead of walking into the view.
        speed = 0 if self.touches_player(player, 3) else min(distance, self.walk_speed)
        self.head_for(math.atan2(dz, dx), speed)
        if distance > 40 and self.ready_to_jump(dt):
            self.jump()

    def wander(self, dt):
        """Hop around without a player to chase, as on the main menu."""
        if self.ready_to_jump(dt):
            self.head_for(random.uniform(-math.pi, math.pi), self.walk_speed)
            self.jump()

    def move(self, world, dt, gravity=950):
        lift_out_of_blocks(self, world)
        hit_x = move_axis(self, world, "x", self.vx * dt)
        hit_z = move_axis(self, world, "z", self.vz * dt)
        if (hit_x or hit_z) and self.on_ground:
            self.vy = -320
        self.vy = min(650, self.vy + gravity * dt)
        falling = self.vy > 0
        landed = move_axis(self, world, "y", self.vy * dt)
        if landed:
            self.vy = 0
        self.on_ground = landed and falling
        self.x = clamp(self.x, self.width / 2, world.width * TILE - self.width / 2)
        self.z = clamp(self.z, self.width / 2, WORLD_D * TILE - self.width / 2)
        self.walk_time += math.hypot(self.vx, self.vz) * dt / 12

    def update(self, world, player, dt):
        self.chase(player, dt)
        self.move(world, dt)
        self.attack(player, self.damage, self.attack_pause, dt)


class Slime(GroundMob):
    kind = loot = "slime"
    health_range = (3, 4)
    width, height = 26, 22
    walk_speed = 90
    jump_speed = 340
    jump_pause = (0.7, 1.4)
    damage = 8
    attack_pause = 1.0

    def chase(self, player, dt):
        """Slimes only change direction when they hop."""
        if self.ready_to_jump(dt):
            self.head_for(math.atan2(player.z - self.z, player.x - self.x), self.walk_speed)
            self.jump()
        elif self.on_ground or self.touches_player(player, 3):
            self.vx = self.vz = 0


class Zombie(GroundMob):
    kind = "zombie"
    loot = "rotten_flesh"
    health_range = (4, 5)
    width, height = 24, 46
    walk_speed = 58


class Spider(GroundMob):
    kind = "spider"
    health_range = (5, 5)
    width, height = 30, 20
    walk_speed = 76
    jump_speed = 340
    jump_pause = (0.7, 1.5)


class FluidMob(Mob):
    """Swims around in water or lava."""
    fluid = WATER_TILES
    health_range = (2, 2)
    speed = 24

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.turn_timer = random.uniform(1, 3)
        self.swim_time = random.uniform(0, 10)

    @classmethod
    def in_block(cls, tx, ty, tz):
        """A mob in the middle of a fluid block."""
        return cls((tx + 0.5) * TILE, (ty + 0.5) * TILE - cls.height / 2, (tz + 0.5) * TILE)

    def in_fluid(self, world, x=None, y=None, z=None):
        cx, cy, cz = self.center()
        position = (cx if x is None else x, cy if y is None else y, cz if z is None else z)
        return world.get(*(int(value // TILE) for value in position)) in self.fluid

    def update(self, world, player, dt):
        self.turn_timer -= dt
        if self.turn_timer <= 0:
            self.turn()
        self.swim(world, dt)

    def turn(self):
        self.yaw = random.uniform(-math.pi, math.pi)
        self.turn_timer = random.uniform(1, 3)

    def swim(self, world, dt):
        self.swim_time += dt
        self.walk_time += dt * 6
        x = self.x + math.cos(self.yaw) * self.speed * dt
        z = self.z + math.sin(self.yaw) * self.speed * dt
        if self.in_fluid(world, x=x, z=z):
            self.x, self.z = x, z
        else:
            self.turn()
        dy = math.sin(self.swim_time * 1.4) * self.speed * 0.35 * dt
        if self.in_fluid(world, y=self.center()[1] + dy):
            self.y += dy


class Fish(FluidMob):
    kind = loot = "fish"
    width, height = 20, 14


class Squid(FluidMob):
    kind = loot = "squid"
    width, height = 26, 22


class Larom(FluidMob):
    """The only swimmer that attacks."""
    kind = loot = "larom"
    fluid = LAVA_TILES
    health_range = (5, 5)
    width, height = 22, 20
    speed = 42

    def update(self, world, player, dt):
        dx, dz = player.x - self.x, player.z - self.z
        if math.hypot(dx, dz) < 180:
            self.yaw = math.atan2(dz, dx)
            self.turn_timer = 1
        super().update(world, player, dt)
        self.attack(player, 10, 1.0, dt)
