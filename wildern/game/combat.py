"""Spawning mobs, and fighting them."""

import random

from wildern.blocks import BLOCK_ID, LAVA_TILES, SOLID_TILES, WATER_TILES
from wildern.entities.mobs import Fish, FluidMob, Larom, Slime, Spider, Squid, Zombie
from wildern.entities.physics import cast_ray, ray_to_box
from wildern.settings import ATTACK_REACH, TILE, WORLD_D, WORLD_H

SLIMES_PER_WORLD = {"Peaceful": 0, "Normal": 7, "Hard": 12}
SLIMES_PER_SECTION = 3


class CombatMixin:
    def clear_mobs(self):
        self.slimes = []
        self.zombies = []
        self.spiders = []
        self.fish = []
        self.squids = []
        self.laroms = []

    def mobs(self):
        return (
            self.slimes, self.zombies, self.spiders,
            self.fish, self.squids, self.laroms,
        )

    def update_mobs(self, dt):
        for group in self.mobs():
            for mob in list(group):
                mob.update(self.world, self.player, dt)
                if isinstance(mob, FluidMob) and not mob.in_fluid(self.world):
                    group.remove(mob)

    def spawn_slimes(self, count, first_column, last_column, seed):
        if self.difficulty == "Peaceful":
            return
        rng = random.Random(seed)
        for _ in range(count):
            tx, tz = rng.randrange(first_column, last_column), rng.randrange(4, WORLD_D - 4)
            ground = self.world.ground_level(tx, tz)
            if ground is not None:
                self.slimes.append(Slime.on_block(tx, ground, tz))

    def spawn_world_slimes(self):
        self.spawn_slimes(SLIMES_PER_WORLD[self.difficulty], 12, self.world.width - 12,
                          self.world.seed + 23)

    def spawn_environment_mobs(self, dt):
        self.aquatic_spawn_timer += dt
        self.larom_spawn_timer += dt
        self.spider_spawn_timer += dt
        if self.difficulty == "Peaceful":
            self.spiders.clear()
            self.laroms.clear()
            self.spider_spawn_timer = self.larom_spawn_timer = 0
        if self.difficulty == "Peaceful" or not self.is_night():
            self.zombies.clear()
            self.zombie_spawn_timer = 0
        else:
            self.zombie_spawn_timer += dt

        if self.zombie_spawn_timer >= 7:
            self.zombie_spawn_timer = 0
            self.spawn_zombie()
        if self.aquatic_spawn_timer >= 12:
            self.aquatic_spawn_timer = 0
            self.spawn_swimmer(Fish, self.fish, 5, WATER_TILES)
            self.spawn_swimmer(Squid, self.squids, 3, WATER_TILES)
        if self.larom_spawn_timer >= 10:
            self.larom_spawn_timer = 0
            self.spawn_swimmer(Larom, self.laroms, 3, LAVA_TILES)
        if self.spider_spawn_timer >= 12:
            self.spider_spawn_timer = 0
            self.spawn_spider()

    def spawn_zombie(self):
        if len(self.zombies) >= 8:
            return
        center_x = int(self.player.x // TILE)
        for _ in range(6):
            tx = center_x + random.choice((-1, 1)) * random.randrange(12, 24)
            tz = random.randrange(2, WORLD_D - 2)
            if not 2 <= tx < self.world.width - 2:
                continue
            ground = self.world.ground_level(tx, tz)
            if ground is not None:
                self.zombies.append(Zombie.on_block(tx, ground, tz))
                return

    def spawn_swimmer(self, kind, group, cap, fluid):
        if len(group) >= cap:
            return
        cells = self.world.cells_near(self.player.cell(), (28, 16, 28), fluid)
        if len(cells):
            group.append(kind.in_block(*random.choice(cells).tolist()))

    def spawn_spider(self):
        """Spiders appear on cave floors, out of the player's sight."""
        if len(self.spiders) >= 5:
            return
        floors = self.world.cells_near(self.player.cell(), (28, 18, 28), SOLID_TILES)
        x, y, z = floors.T
        open_above = self.world.tiles[x, y - 1, z] == BLOCK_ID[None]
        in_cave = (y > self.world.surface[x, z] + 6) & (y < WORLD_H - 2)
        floors = floors[open_above & in_cave]
        player = self.player.cell()
        for _ in range(6 if len(floors) else 0):
            floor = random.choice(floors).tolist()
            if sum(abs(a - b) for a, b in zip(floor, player)) >= 10:
                self.spiders.append(Spider.on_block(*floor))
                return

    def targeted_mob(self):
        """The nearest mob under the crosshair within reach, as (group, mob), or None."""
        eye, direction = self.player.eye(), self.player.look_direction()
        block = cast_ray(self.world, eye, direction, ATTACK_REACH)
        reach = block.distance if block else ATTACK_REACH
        hits = []
        for group in self.mobs():
            for mob in group:
                distance = ray_to_box(eye, direction, mob.box().grown(6))
                if distance is not None and distance <= reach:
                    hits.append((distance, group, mob))
        return min(hits, key=lambda hit: hit[0])[1:] if hits else None

    def attack(self):
        if self.player.attack_cooldown > 0:
            return
        self.player.attack_cooldown = 0.35
        self.player.attack_animation_timer = self.player.attack_animation_duration
        target = self.targeted_mob()
        if target:
            self.hurt_mob(*target, 1)

    def hurt_mob(self, group, mob, damage):
        mob.health -= damage
        if mob.health > 0:
            self.notify(f"{mob.kind.title()} hit!", 0.8)
            return
        group.remove(mob)
        if mob.loot:
            self.player.inventory[mob.loot] += 1
            self.assign_hotbar(mob.loot)
            self.notify(f"+1 {mob.loot.replace('_', ' ')}", 1.5)
        else:
            self.notify(f"{mob.kind.title()} defeated", 1.5)
