"""Mining and placing the block the player looks at."""

import random

import pygame

from wildern.blocks import (
    COLORS, FLUID_TILES, MINING_REQUIREMENTS, MINING_SECONDS, PICKAXE_TIERS, PLACEABLE_ITEMS,
)
from wildern.entities.physics import Box, cast_ray
from wildern.settings import BLOCK_REACH, DAY_CYCLE_LENGTH, NIGHT_START, TILE
from wildern.utils import clamp


class MiningMixin:
    def targeted_block(self):
        """The block under the crosshair, or None if there is none within reach."""
        return cast_ray(self.world, self.player.eye(), self.player.look_direction(),
                        BLOCK_REACH)

    def use_targeted_block(self):
        """Right click: sleep in a bed, or place the selected block."""
        hit = self.targeted_block()
        if not hit:
            return
        if self.world.get(*hit.cell) == "bed":
            self.sleep_in_bed(hit.cell)
        else:
            self.place_block(tuple(c + step for c, step in zip(hit.cell, hit.face)))

    def sleep_in_bed(self, cell):
        self.world.spawn = list(cell)
        if self.world_tick % DAY_CYCLE_LENGTH >= NIGHT_START:
            self.world_tick = self.world.day_time = DAY_CYCLE_LENGTH - 8
            self.notify("You sleep until sunrise")
        else:
            self.notify("Spawn point set at this bed")

    def place_block(self, cell):
        tile = self.player.selected
        if tile not in PLACEABLE_ITEMS or self.player.inventory[tile] <= 0:
            return
        occupant = self.world.get(*cell)
        if not self.world.contains(*cell) or (occupant and occupant not in FLUID_TILES):
            return
        space = Box.of_cell(*cell)
        if any(space.overlaps(body.box())
               for body in (self.player, *(mob for group in self.mobs() for mob in group))):
            return
        self.world.set(*cell, tile)
        self.player.inventory[tile] -= 1

    def break_block(self, cell):
        tile = self.world.get(*cell)
        if not tile or tile == "bedrock" or tile in FLUID_TILES:
            return
        self.spawn_mining_particles(cell, tile)
        if tile == "bed" and self.world.spawn == list(cell):
            self.world.spawn = None
        self.world.set(*cell, None)
        self.collect_drop(tile)
        if tile == "leaf" and random.random() < 0.06:
            self.player.inventory["apple"] += 1
            self.assign_hotbar("apple")

    def collect_drop(self, tile):
        drop = "dirt" if tile == "grass" else tile
        required = MINING_REQUIREMENTS.get(tile)
        tier = PICKAXE_TIERS.get(self.player.selected, 0)
        if required and tier < PICKAXE_TIERS[required]:
            self.notify(f"Needs a {required.replace('_', ' ')} to collect "
                        f"{drop.replace('_', ' ')}")
            return
        self.player.inventory[drop] += 1
        self.assign_hotbar(drop)
        self.notify(f"+1 {drop.replace('_', ' ')}", 1.2)

    def mining_time(self, tile):
        tier = PICKAXE_TIERS.get(self.player.selected, 0)
        speed_up = max(0.45, 1 - tier * 0.16) if tier else 1
        return MINING_SECONDS[tile] * speed_up

    def mining_progress(self):
        """How far the targeted block is broken, from 0 to 1, or None when not mining."""
        if not self.mining_target or not self.mining_duration:
            return None
        return clamp(self.mining_elapsed / self.mining_duration, 0, 1)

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
        self.mine_targeted_block(dt)

    def mine_targeted_block(self, dt):
        """Keep breaking the block under the crosshair; looking at another one starts over."""
        hit = self.targeted_block()
        tile = self.world.get(*hit.cell) if hit else None
        if tile == "bedrock":
            self.notify("Bedrock cannot be broken", 1.5)
        if tile in (None, "bedrock"):
            self.reset_mining()
            return
        if (self.mining_target, self.mining_tool) != (hit.cell, self.player.selected):
            self.mining_target = hit.cell
            self.mining_tool = self.player.selected
            self.mining_elapsed = 0
            self.mining_duration = self.mining_time(tile)
        self.mining_elapsed += dt
        if self.mining_elapsed >= self.mining_duration:
            self.break_block(hit.cell)
            self.reset_mining()

    def spawn_mining_particles(self, cell, tile):
        for _ in range(12):
            self.mining_particles.append({
                "position": [(c + random.uniform(0.2, 0.8)) * TILE for c in cell],
                "velocity": [random.uniform(-95, 95), random.uniform(-150, -35),
                             random.uniform(-95, 95)],
                "life": random.uniform(0.25, 0.55),
                "color": tuple(clamp(channel + random.randint(-24, 24), 0, 255)
                               for channel in COLORS[tile]),
            })

    def update_mining_particles(self, dt):
        for particle in self.mining_particles:
            particle["life"] -= dt
            particle["velocity"][1] += 360 * dt
            particle["position"] = [p + v * dt for p, v in
                                    zip(particle["position"], particle["velocity"])]
        self.mining_particles = [
            particle for particle in self.mining_particles if particle["life"] > 0
        ]
