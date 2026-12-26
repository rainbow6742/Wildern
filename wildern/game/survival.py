"""The player's health over time: regeneration, drowning, lava, food and respawning."""

from wildern.blocks import ITEMS
from wildern.settings import (
    DROWNING_DAMAGE_RATE, DROWNING_GRACE_PERIOD, FOOD_REGEN_DURATION, FOOD_REGEN_RATE, HEIGHT,
    HOTBAR_SIZE, LAVA_DAMAGE_RATE, NATURAL_REGEN_RATE, TILE, WIDTH, WORLD_H,
)
from wildern.utils import clamp


class SurvivalMixin:
    def respawn_player(self):
        if not self.world.keep_inventory:
            self.player.inventory = {item: 0 for item in ITEMS}
            self.player.hotbar = [""] * HOTBAR_SIZE
            self.player.selected_slot = 0
            self.player.selected = None
            self.player.armor = None
        self.refresh_hotbar()
        spawn = self.world.spawn or self.world.default_spawn
        if spawn:
            self.player.x = spawn[0] * TILE + TILE // 2
            self.player.y = spawn[1] * TILE - self.player.h
        else:
            self.player.x = TILE * 10
            self.player.y = 100
        self.player.health = 60
        self.player.vx = self.player.vy = 0
        self.player.on_ice = False
        self.player.fall_distance = 0
        self.player.regeneration_timer = 0
        self.player.underwater_timer = 0
        self.player.lava_timer = 0
        self.camera_x = clamp(self.player.x - WIDTH // 2, 0,
                              self.world.width * TILE - WIDTH)
        self.camera_y = clamp(self.player.y - HEIGHT * 0.58, 0,
                              WORLD_H * TILE - HEIGHT)
        self.message = ("You woke up at your spawn point" if self.world.keep_inventory
                        else "You died; inventory lost")
        self.message_timer = 3

    def update_regeneration(self, dt):
        effect_time = min(dt, self.player.regeneration_timer)
        if (self.player.health > 0
                and self.player.underwater_timer < DROWNING_GRACE_PERIOD
                and self.player.lava_timer <= 0):
            healing = NATURAL_REGEN_RATE * dt + FOOD_REGEN_RATE * effect_time
            self.player.health = min(100, self.player.health + healing)
        self.player.regeneration_timer = max(0, self.player.regeneration_timer - dt)

    def update_underwater(self, dt):
        if not self.player.is_underwater(self.world):
            self.player.underwater_timer = 0
            return
        previous_time = self.player.underwater_timer
        self.player.underwater_timer += dt
        damage_time = max(
            0, self.player.underwater_timer - max(previous_time, DROWNING_GRACE_PERIOD))
        if self.player.health > 0 and damage_time > 0:
            self.player.take_damage(DROWNING_DAMAGE_RATE * damage_time)

    def update_lava(self, dt):
        if not self.player.in_lava(self.world):
            self.player.lava_timer = 0
            return
        self.player.lava_timer += dt
        if self.player.health > 0:
            self.player.take_damage(LAVA_DAMAGE_RATE * dt)

    def eat_apple(self):
        if self.player.inventory["apple"] <= 0:
            return False
        self.player.inventory["apple"] -= 1
        self.player.hunger = min(100, self.player.hunger + 30)
        self.player.regeneration_timer = max(
            self.player.regeneration_timer, FOOD_REGEN_DURATION)
        self.message = "Regeneration I for 100 seconds"
        self.message_timer = 1.5
        self.refresh_hotbar()
        return True
