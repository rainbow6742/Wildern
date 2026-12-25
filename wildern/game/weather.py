"""Rain, snow and lightning."""

import math
import random

import pygame

from wildern.settings import HEIGHT, TILE, WIDTH
from wildern.utils import clamp


class WeatherMixin:
    def update_weather(self, dt):
        if self.state != "playing":
            return
        self.world.advance_time(dt)
        self.world_tick += dt
        self.lightning_flash = max(0, self.lightning_flash - dt)
        if self.world.weather != "thunderstorm":
            self.lightning_flash = 0
            self.lightning_bolt = []
            self.lightning_timer = random.uniform(3, 8)
            return
        self.lightning_timer -= dt
        if self.lightning_timer <= 0:
            radius = WIDTH // (2 * TILE)
            center = int(self.player.x // TILE)
            tx = random.randint(max(0, center - radius),
                                min(self.world.width - 1, center + radius))
            self.strike_lightning(tx)
            self.lightning_timer = random.uniform(3, 8)

    def strike_lightning(self, tx):
        if self.state != "playing" or self.world.weather != "thunderstorm":
            return
        tx = int(clamp(tx, 0, self.world.width - 1))
        x = tx * TILE + TILE // 2
        y = self.world.sky_surface(tx) * TILE
        self.lightning_bolt = [(x, 0)]
        for bolt_y in range(48, y, 48):
            self.lightning_bolt.append((x + random.randint(-12, 12), bolt_y))
        self.lightning_bolt.append((x, y))
        self.lightning_flash = 0.18

        def in_range(entity):
            rect = entity.rect()
            dx = max(rect.left - x, 0, x - rect.right)
            dy = max(rect.top - y, 0, y - rect.bottom)
            return math.hypot(dx, dy) <= TILE

        if in_range(self.player):
            self.player.take_damage(30)
        for group in self.mobs():
            for mob in list(group):
                if in_range(mob):
                    self.hurt_mob(group, mob, 30)

    def draw_weather(self):
        # Menu worlds stay clear; never leak a gameplay bolt or flash into menus.
        if self.state != "playing" or self.world.weather == "clear":
            return
        if self.world.weather == "thunderstorm":
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((13, 22, 43, 90))
            self.screen.blit(shade, (0, 0))
        # Whatever falls as rain elsewhere falls as snow in the snow biome.
        first = max(0, int(self.camera_x // TILE))
        last = min(self.world.width, int((self.camera_x + WIDTH) // TILE) + 1)
        for tx in range(first, last):
            ground = self.world.sky_surface(tx) * TILE - self.camera_y
            limit = min(HEIGHT, int(ground))
            if limit <= 0:
                continue
            if self.world.is_snowy(tx):
                self.draw_snow_column(tx, limit)
                continue
            for drop in range(3):
                x = int(tx * TILE + 4 + drop * 10 - self.camera_x)
                offset = int(self.world_tick * 560 + tx * 37 + drop * 71) % 96
                for y in range(offset - 96, limit, 96):
                    top, bottom = max(0, y), min(limit - 1, y + 15)
                    if bottom >= top:
                        pygame.draw.line(self.screen, (148, 192, 224),
                                         (x, top), (x, bottom))
        if self.lightning_flash > 0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((225, 237, 255, int(100 * self.lightning_flash / 0.18)))
            self.screen.blit(flash, (0, 0))
            points = [(int(x - self.camera_x), int(y - self.camera_y))
                      for x, y in self.lightning_bolt]
            if len(points) > 1:
                pygame.draw.lines(self.screen, (159, 196, 255), False, points, 5)
                pygame.draw.lines(self.screen, (248, 252, 255), False, points, 2)

    def draw_snow_column(self, tx, limit):
        for flake in range(3):
            phase = random.Random(tx * 3 + flake).randrange(9600)  # scattered, but steady
            sway = round(math.sin(self.world_tick * 1.5 + phase) * 3)
            x = int(tx * TILE + 4 + flake * 10 + sway - self.camera_x)
            size = 2 + (tx + flake) % 3
            speed = 55 + flake * 15
            offset = int(self.world_tick * speed + phase - self.camera_y) % 96
            for y in range(offset - 96, limit, 96):
                top, bottom = max(0, y), min(limit, y + size)
                if bottom > top:
                    pygame.draw.rect(self.screen, (244, 249, 255),
                                     (x, top, size, bottom - top))
