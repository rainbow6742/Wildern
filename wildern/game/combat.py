"""Spawning mobs, and fighting them."""

import math
import random

from wildern.blocks import FLUID_TILES, LAVA_TILES, SOLID_TILES, SURFACE_TILES, WATER_TILES
from wildern.entities.mobs import FluidMob, Spider, Zombie
from wildern.settings import TILE, WORLD_H


class CombatMixin:
    def mobs(self):
        return (
            self.slimes, self.zombies, self.spiders,
            self.fish, self.squids, self.laroms,
        )

    def spawn_environment_mobs(self, dt):
        self.aquatic_spawn_timer += dt
        self.larom_spawn_timer += dt
        self.spider_spawn_timer += dt
        if self.difficulty == "Peaceful":
            self.zombies.clear()
            self.spiders.clear()
            self.laroms.clear()
            self.zombie_spawn_timer = 0
            self.spider_spawn_timer = 0
        elif not self.is_night():
            self.zombies.clear()
            self.zombie_spawn_timer = 0
        else:
            self.zombie_spawn_timer += dt
            if self.zombie_spawn_timer >= 7:
                self.zombie_spawn_timer = 0
                if len(self.zombies) < 8:
                    rng = random.Random(self.world.seed + int(self.world_tick * 100))
                    for _ in range(6):
                        tx = int(self.player.x // TILE) + rng.choice((-1, 1)) * rng.randrange(12, 24)
                        if not 2 <= tx < self.world.width - 2:
                            continue
                        ground_y = next(
                            (y for y in range(WORLD_H)
                             if self.world.get(tx, y) in SURFACE_TILES), None)
                        if ground_y is not None and not any(
                            zombie.x == tx * TILE + 16 for zombie in self.zombies
                        ):
                            self.zombies.append(Zombie(tx * TILE + 16,
                                                       ground_y * TILE - 46))
                            break

        if self.aquatic_spawn_timer >= 12:
            self.aquatic_spawn_timer = 0
            rng = random.Random(self.world.seed + int(self.world_tick * 10) + 71)
            for kind, group, cap in (
                ("fish", self.fish, 5), ("squid", self.squids, 3),
            ):
                if len(group) >= cap:
                    continue
                candidates = []
                center_x = int(self.player.x // TILE)
                center_y = int(self.player.y // TILE)
                for tx in range(max(0, center_x - 28),
                                min(self.world.width, center_x + 29)):
                    for ty in range(max(0, center_y - 15), min(WORLD_H, center_y + 16)):
                        if self.world.get(tx, ty) in WATER_TILES:
                            candidates.append((tx, ty))
                if candidates:
                    tx, ty = rng.choice(candidates)
                    group.append(FluidMob(kind, tx * TILE + 16, ty * TILE + 16))

        if self.larom_spawn_timer >= 10:
            self.larom_spawn_timer = 0
            if len(self.laroms) < 3 and self.difficulty != "Peaceful":
                rng = random.Random(self.world.seed + int(self.world_tick * 10) + 97)
                center_x = int(self.player.x // TILE)
                candidates = [
                    (tx, ty)
                    for tx in range(max(0, center_x - 35),
                                    min(self.world.width, center_x + 36))
                    for ty in range(max(0, int(self.player.y // TILE) - 18),
                                    min(WORLD_H, int(self.player.y // TILE) + 19))
                    if self.world.get(tx, ty) in LAVA_TILES
                ]
                if candidates:
                    tx, ty = rng.choice(candidates)
                    self.laroms.append(FluidMob("larom", tx * TILE + 16, ty * TILE + 16))

        if self.spider_spawn_timer >= 12:
            self.spider_spawn_timer = 0
            if len(self.spiders) < 5 and self.difficulty != "Peaceful":
                rng = random.Random(self.world.seed + int(self.world_tick * 10) + 211)
                center_x = int(self.player.x // TILE)
                center_y = int(self.player.y // TILE)
                candidates = []
                for tx in range(max(2, center_x - 28),
                                min(self.world.width - 2, center_x + 29)):
                    min_floor = max(self.world.surface[tx] + 7, center_y - 18, 2)
                    max_floor = min(WORLD_H - 2, center_y + 19)
                    for floor_y in range(min_floor, max_floor):
                        if self.world.get(tx, floor_y) not in SOLID_TILES:
                            continue
                        spider = Spider(tx * TILE + TILE // 2,
                                        floor_y * TILE - 20)
                        rect = spider.rect()
                        clear = all(
                            self.world.get(test_x, test_y)
                            not in (SOLID_TILES | FLUID_TILES)
                            for test_x in range(max(0, rect.left // TILE),
                                                min(self.world.width, (rect.right - 1) // TILE + 1))
                            for test_y in range(max(0, rect.top // TILE),
                                                min(WORLD_H, (rect.bottom - 1) // TILE + 1))
                        )
                        if clear and not any(
                            spider.rect().inflate(40, 24).colliderect(other.rect())
                            for other in self.spiders
                        ):
                            candidates.append(spider)
                if candidates:
                    self.spiders.append(rng.choice(candidates))

    def attack(self, target_position=None):
        if self.player.attack_cooldown > 0:
            return
        self.player.attack_cooldown = 0.35
        self.player.attack_animation_timer = self.player.attack_animation_duration
        self.player.attack_direction = self.player.facing
        candidates = []
        for enemies in self.mobs():
            for enemy in enemies:
                dx = enemy.x - self.player.x
                vertical_distance = abs(enemy.rect().centery - self.player.rect().centery)
                if (abs(dx) <= 68 and vertical_distance <= 70
                        and (dx == 0 or dx * self.player.facing > 0)):
                    if (target_position is None
                            or enemy.rect().inflate(34, 30).collidepoint(target_position)):
                        candidates.append((math.hypot(dx, vertical_distance), enemies, enemy))
        if not candidates:
            return
        _, enemies, enemy = min(candidates, key=lambda candidate: candidate[0])
        self.hurt_mob(enemies, enemy, 1)

    def hurt_mob(self, enemies, enemy, damage):
        enemy.health -= damage
        if enemy.health <= 0:
            enemies.remove(enemy)
            loot = getattr(enemy, "loot",
                           "rotten_flesh" if isinstance(enemy, Zombie) else "slime")
            if loot:
                self.player.inventory[loot] += 1
                self.assign_hotbar(loot)
                self.message = f"+1 {loot.replace('_', ' ')}"
            else:
                self.message = f"{enemy.kind.title()} defeated"
            self.message_timer = 1.5
        else:
            kind = getattr(enemy, "kind", None)
            self.message = f"{kind.title()} hit!" if kind else "Monster hit!"
            self.message_timer = 0.8
