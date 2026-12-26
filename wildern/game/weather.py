"""The passing of time, and lightning. Rain and snow are drawn by wildern/render/sky.py."""

import random

from wildern.settings import TILE, WORLD_D
from wildern.utils import clamp

LIGHTNING_RADIUS = 15  # blocks around the player
LIGHTNING_FLASH_SECONDS = 0.18


class WeatherMixin:
    def reset_lightning(self):
        self.lightning_flash = 0
        self.lightning_bolt = []
        self.lightning_timer = random.uniform(3, 8)

    def update_weather(self, dt):
        if self.state != "playing":
            return
        self.world.advance_time(dt)
        self.world_tick += dt
        self.lightning_flash = max(0, self.lightning_flash - dt)
        if self.world.weather != "thunderstorm":
            self.reset_lightning()
            return
        self.lightning_timer -= dt
        if self.lightning_timer <= 0:
            tx, _, tz = self.player.cell()
            self.strike_lightning(tx + random.randint(-LIGHTNING_RADIUS, LIGHTNING_RADIUS),
                                  tz + random.randint(-LIGHTNING_RADIUS, LIGHTNING_RADIUS))
            self.lightning_timer = random.uniform(3, 8)

    def strike_lightning(self, tx, tz):
        if self.state != "playing" or self.world.weather != "thunderstorm":
            return
        tx = int(clamp(tx, 0, self.world.width - 1))
        tz = int(clamp(tz, 0, WORLD_D - 1))
        x, z = (tx + 0.5) * TILE, (tz + 0.5) * TILE
        y = self.world.sky_surface(tx, tz) * TILE
        # The bolt starts above the top of the world.
        self.lightning_bolt = [
            (x + random.randint(-14, 14), bolt_y, z + random.randint(-14, 14))
            for bolt_y in range(-10 * TILE, y - 24, 48)
        ] + [(x, y, z)]
        self.lightning_flash = LIGHTNING_FLASH_SECONDS

        def in_range(body):
            return body.box().distance_to((x, y, z)) <= TILE

        if in_range(self.player):
            self.player.take_damage(30)
        for group in self.mobs():
            for mob in list(group):
                if in_range(mob):
                    self.hurt_mob(group, mob, 30)
