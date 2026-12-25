"""Hostile and passive mobs."""

import math
import random

import pygame

from wildern.blocks import LAVA_TILES, SOLID_TILES, WATER_TILES
from wildern.settings import TILE, WORLD_H
from wildern.utils import clamp


def move_ground_mob(mob, world, dt, gravity=950):
    previous_x = mob.x
    mob.x += mob.vx * dt
    rect = mob.rect()
    blocked = False
    for ty in range(max(0, rect.top // TILE),
                    min(WORLD_H, (rect.bottom - 1) // TILE + 1)):
        for tx in range(max(0, rect.left // TILE),
                        min(world.width, (rect.right - 1) // TILE + 1)):
            if (world.get(tx, ty) in SOLID_TILES
                    and rect.colliderect(pygame.Rect(tx * TILE, ty * TILE, TILE, TILE))):
                mob.x = previous_x
                blocked = True
                break
        if blocked:
            break
    if blocked and mob.on_ground:
        mob.vy = -320
        mob.on_ground = False

    mob.vy = min(650, mob.vy + gravity * dt)
    mob.y += mob.vy * dt
    rect = mob.rect()
    mob.on_ground = False
    for ty in range(max(0, rect.top // TILE),
                    min(WORLD_H, (rect.bottom - 1) // TILE + 1)):
        for tx in range(max(0, rect.left // TILE),
                        min(world.width, (rect.right - 1) // TILE + 1)):
            tile_rect = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
            if world.get(tx, ty) in SOLID_TILES and rect.colliderect(tile_rect):
                if mob.vy >= 0:
                    mob.y = tile_rect.top - rect.height
                    mob.on_ground = True
                else:
                    mob.y = tile_rect.bottom
                mob.vy = 0
                break
        if mob.vy == 0:
            break
    mob.x = clamp(mob.x, mob.rect().width / 2,
                  world.width * TILE - mob.rect().width / 2)


class Slime:
    def __init__(self, x, y, difficulty):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0
        self.vy = 0
        self.max_health = random.choice((3, 4))
        self.health = self.max_health
        self.jump_timer = random.uniform(0.5, 2.0)
        self.on_ground = False
        self.attack_timer = 0

    def rect(self):
        return pygame.Rect(int(self.x - 13), int(self.y), 26, 22)

    def update(self, world, player, dt):
        direction = 1 if player.x > self.x else -1
        if self.on_ground:
            self.jump_timer -= dt
            if self.jump_timer <= 0:
                self.vx = direction * 90
                self.vy = -340
                self.jump_timer = random.uniform(0.7, 1.4)
                self.on_ground = False
        move_ground_mob(self, world, dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.take_damage(8)
            self.attack_timer = 1.0


class Zombie:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0
        self.vy = 0
        self.max_health = random.choice((4, 5))
        self.health = self.max_health
        self.attack_timer = 0
        self.jump_timer = random.uniform(0.8, 1.8)
        self.on_ground = False

    def rect(self):
        return pygame.Rect(int(self.x - 12), int(self.y), 24, 46)

    def update(self, world, player, dt):
        dx = player.x - self.x
        self.vx = (1 if dx > 0 else -1) * min(abs(dx), 58)
        if self.on_ground and abs(dx) > 40:
            self.jump_timer -= dt
            if self.jump_timer <= 0:
                self.vy = -300
                self.jump_timer = random.uniform(0.8, 1.8)
                self.on_ground = False
        move_ground_mob(self, world, dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.take_damage(10)
            self.attack_timer = 1.1


class Spider:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0
        self.vy = 0
        self.max_health = 5
        self.health = self.max_health
        self.kind = "spider"
        self.loot = None
        self.attack_timer = 0
        self.jump_timer = random.uniform(0.7, 1.5)
        self.on_ground = False
        self.direction = 1

    def rect(self):
        return pygame.Rect(int(self.x - 15), int(self.y), 30, 20)

    def update(self, world, player, dt):
        dx = player.x - self.x
        if dx:
            self.direction = 1 if dx > 0 else -1
        self.vx = (1 if dx > 0 else -1) * min(abs(dx), 76)
        if self.on_ground and abs(dx) > 40:
            self.jump_timer -= dt
            if self.jump_timer <= 0:
                self.vy = -340
                self.jump_timer = random.uniform(0.7, 1.5)
                self.on_ground = False
        move_ground_mob(self, world, dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.take_damage(10)
            self.attack_timer = 1.1


class FluidMob:
    def __init__(self, kind, x, y):
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.max_health = 5 if kind == "larom" else 2
        self.health = self.max_health
        self.loot = kind
        self.direction = random.choice((-1, 1))
        self.turn_timer = random.uniform(1, 3)
        self.attack_timer = 0
        self.w = 26 if kind == "squid" else 20
        self.h = 22 if kind == "squid" else 14

    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2),
                           self.w, self.h)

    def update(self, world, player, dt):
        self.turn_timer -= dt
        if self.turn_timer <= 0:
            self.direction = random.choice((-1, 1))
            self.turn_timer = random.uniform(1, 3)

        speed = 42 if self.kind == "larom" else 24
        if self.kind == "larom" and abs(player.x - self.x) < 180:
            self.direction = 1 if player.x > self.x else -1
        vertical_speed = math.sin(pygame.time.get_ticks() / 700 + self.x) * speed * 0.35
        next_x = self.x + self.direction * speed * dt
        next_y = self.y + vertical_speed * dt
        fluid = LAVA_TILES if self.kind == "larom" else WATER_TILES
        if world.get(int(next_x // TILE), int(self.y // TILE)) in fluid:
            self.x = next_x
        else:
            self.direction *= -1
        if world.get(int(self.x // TILE), int(next_y // TILE)) in fluid:
            self.y = next_y

        self.attack_timer = max(0, self.attack_timer - dt)
        if (self.kind == "larom" and self.rect().inflate(8, 8).colliderect(player.rect())
                and self.attack_timer == 0):
            player.take_damage(10)
            self.attack_timer = 1.0
