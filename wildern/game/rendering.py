"""Showing the world on screen: which scene to draw, and what is drawn over it."""

import sys

import pygame

from wildern.game.weather import LIGHTNING_FLASH_SECONDS
from wildern.render import Camera, Scene
from wildern.render.renderer import shared_renderer
from wildern.settings import HEIGHT, THIRD_PERSON_PERSPECTIVE, WIDTH


class RenderingMixin:
    def init_renderer(self):
        try:
            self.renderer = shared_renderer()
        except Exception as exc:  # moderngl raises plain exceptions
            pygame.quit()
            sys.exit(f"Wildern needs a graphics driver with OpenGL 3.3 or newer: {exc}")

    def draw_world(self):
        """The world as the player sees it, with the HUD and the inventory."""
        self.screen.blit(self.renderer.draw(self.player_scene()), (0, 0))
        if self.lightning_flash > 0:
            flash = pygame.Surface((WIDTH, HEIGHT))
            flash.fill((225, 237, 255))
            flash.set_alpha(int(100 * self.lightning_flash / LIGHTNING_FLASH_SECONDS))
            self.screen.blit(flash, (0, 0))
        self.draw_hud()
        if self.inventory_open:
            self.draw_inventory()

    def player_scene(self):
        target = self.targeted_block()
        return Scene(
            world=self.world,
            camera=Camera.for_player(self.player, self.world, self.perspective),
            time=self.world_tick,
            clouds=self.clouds_enabled,
            mobs=[mob for group in self.mobs() for mob in group],
            player=self.player,
            first_person=self.perspective > THIRD_PERSON_PERSPECTIVE,
            particles=self.mining_particles,
            bolt=self.lightning_bolt if self.lightning_flash > 0 else [],
            target=target.cell if target else None,
            mining_progress=self.mining_progress(),
        )
