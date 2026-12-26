"""The game itself: start-up, starting a world and the main loop."""

import sys

import pygame

from wildern.entities.player import CHARACTERS, Player
from wildern.game.combat import SLIMES_PER_SECTION, CombatMixin
from wildern.game.controls import ControlsMixin
from wildern.game.hud import HudMixin
from wildern.game.inventory import InventoryMixin
from wildern.game.menus import SCROLLING_SCREENS, MenusMixin
from wildern.game.mining import MiningMixin
from wildern.game.music import MusicMixin
from wildern.game.rendering import RenderingMixin
from wildern.game.survival import SurvivalMixin
from wildern.game.weather import WeatherMixin
from wildern.game.window import WindowMixin
from wildern.settings import (
    DAY_CYCLE_LENGTH, LAVA_UPDATE_INTERVAL, NIGHT_START, PERSPECTIVE_MAX, SAND_UPDATE_INTERVAL,
    TILE, WATER_UPDATE_INTERVAL,
)
from wildern.ui import PixelFont
from wildern.world.world import World

PAGE_EVENTS = (pygame.KEYDOWN, pygame.MOUSEWHEEL, pygame.MOUSEBUTTONDOWN,
               pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION)


class Game(
    WindowMixin, ControlsMixin, MusicMixin, WeatherMixin, SurvivalMixin,
    CombatMixin, MiningMixin, InventoryMixin, MenusMixin, RenderingMixin, HudMixin,
):
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Wildern")
        self.fullscreen = False
        # Before the window: whichever is made last keeps the OpenGL context, and the window
        # stays black without it.
        self.init_renderer()
        self.screen = self.open_window()
        self.init_music()
        self.mouse_captured = False
        self.last_mouse_position = None
        self.clock = pygame.time.Clock()
        self.font = PixelFont(20)
        self.small = PixelFont(16)
        self.tiny = PixelFont(10)
        self.title_font = PixelFont(58, bold=True)
        self.state = "menu"
        self.settings_return_state = "menu"
        self.exit_return_state = "menu"
        self.perspective = PERSPECTIVE_MAX
        self.clouds_enabled = True
        self.world = None
        self.player = None
        self.world_name = ""
        self.world_seed_text = ""
        self.create_input = "name"
        self.difficulty = "Normal"
        self.hunger = True
        self.keep_inventory = False
        self.character_index = 0
        self.save_timer = 0
        self.message = ""
        self.message_timer = 0
        self.inventory_open = False
        self.workbench_open = False
        self.inventory_message = ""
        self.inventory_selected_item = None
        self.crafting_scroll = 0
        self.clear_mobs()
        self.world_tick = 0
        self.reset_timers()
        self.reset_lightning()
        self.load_page = 0
        self.load_world_paths = []
        self.selected_world_path = None
        self.edit_name = ""
        self.edit_difficulty = "Normal"
        self.edit_hunger = True
        self.edit_keep_inventory = False
        self.delete_world_path = None
        self.world_path = None
        self.load_return_state = "menu"
        self.edit_return_state = "load"
        self.reset_mining()
        self.mining_particles = []
        self.mining_blocked_until_release = False
        self.init_menus()

    def reset_timers(self):
        self.water_update_timer = 0
        self.lava_update_timer = 0
        self.sand_update_timer = 0
        self.zombie_spawn_timer = 0
        self.spider_spawn_timer = 0
        self.aquatic_spawn_timer = 0
        self.larom_spawn_timer = 0

    def start_world(self, loaded=None):
        if loaded:
            self.world = loaded
            self.world_path = self.selected_world_path
            self.world_name = loaded.difficulty
            self.difficulty = loaded.difficulty
            self.hunger = loaded.hunger
            self.keep_inventory = loaded.keep_inventory
        else:
            self.world_path = None
            name = self.world_name.strip() or "New Wildern"
            seed = int(self.world_seed_text) if self.world_seed_text else None
            self.world = World(name, self.difficulty, self.hunger, seed,
                               self.keep_inventory)
            self.world.roll_weather()
            self.world_name = self.difficulty
        self.reset_lightning()
        self.reset_timers()
        self.reset_mining()
        self.mining_particles = []
        self.world_tick = self.world.day_time
        self.place_player()
        self.clear_mobs()
        self.spawn_world_slimes()
        self.refresh_hotbar()
        self.state = "playing"
        self.inventory_open = False
        self.workbench_open = False
        self.notify(f"Welcome to {self.world.name}", 4)
        self.setup_buttons()

    def place_player(self):
        """Create the player where the save left off, or at the spawn point."""
        saved = self.world.player_data or {}
        names = [character["name"] for character in CHARACTERS]
        if saved.get("character") in names:
            self.character_index = names.index(saved["character"])
        self.player = Player(self.world, CHARACTERS[self.character_index])
        if saved:
            self.player.restore(saved, self.world)
        if not self.world.default_spawn:
            self.world.default_spawn = list(self.world.find_spawn())
        if not self.world.spawn:
            self.world.spawn = self.world.default_spawn.copy()
        elif not saved:
            self.player.stand_on(*self.world.spawn)

    def extend_world_left(self, columns):
        old_width = self.world.width
        self.world.extend_left(columns)
        shift = columns * TILE
        self.player.x += shift
        if self.mining_target:
            tx, ty, tz = self.mining_target
            self.mining_target = (tx + columns, ty, tz)
        for particle in self.mining_particles:
            particle["position"][0] += shift
        self.lightning_bolt = [(x + shift, y, z) for x, y, z in self.lightning_bolt]
        for group in self.mobs():
            for mob in group:
                mob.x += shift
        self.spawn_slimes(SLIMES_PER_SECTION, 12, columns - 12, self.world.seed + old_width + 1)

    def extend_world_right(self, columns):
        old_width = self.world.width
        self.world.extend_to(old_width + columns)
        self.spawn_slimes(SLIMES_PER_SECTION, old_width + 12, self.world.width - 12,
                          self.world.seed + old_width)

    def in_world(self):
        """Whether a world is open, also behind a screen that was opened from the pause menu."""
        state = self.state
        if state == "settings":
            state = self.settings_return_state
        elif state == "confirm_exit":
            state = self.exit_return_state
        elif state == "edit_world":
            state = self.edit_return_state
        if state in ("load", "confirm_delete"):
            state = self.load_return_state
        return state in ("playing", "paused")

    def player_underground(self):
        if not self.player:
            return False
        return self.world.is_underground(*self.player.cell())

    def player_in_snow(self):
        return bool(self.player) and self.world.is_snowy(self.player.cell()[0])

    def is_night(self):
        return self.world_tick % DAY_CYCLE_LENGTH >= NIGHT_START

    def run(self):
        self.setup_buttons()
        while True:
            dt = min(self.clock.tick(60) / 1000, 0.05)
            for event in pygame.event.get():
                if self.handle_global_key(event):
                    continue
                if event.type == pygame.QUIT:
                    if self.state == "menu":
                        pygame.quit()
                        sys.exit()
                    self.exit_return_state = (
                        "paused" if self.state in ("playing", "paused") else "menu")
                    self.state = "confirm_exit"
                    self.setup_buttons()
                if event.type == pygame.KEYDOWN and self.state == "create":
                    self.handle_create_key(event)
                elif self.state in SCROLLING_SCREENS and event.type in PAGE_EVENTS:
                    self.handle_page_event(event)
                    if event.type == pygame.KEYDOWN and self.state == "edit_world":
                        self.handle_edit_world_key(event)
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.state = self.settings_return_state
                        self.setup_buttons()
                elif event.type == pygame.KEYDOWN and self.state == "confirm_exit":
                    if event.key == pygame.K_ESCAPE:
                        self.state = self.exit_return_state
                        self.setup_buttons()
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.handle_click((375, 339))
                elif event.type == pygame.KEYDOWN and self.state == "playing":
                    self.handle_playing_event(event)
                elif event.type == pygame.KEYDOWN and self.state == "paused":
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                        self.state = "playing"
                        self.setup_buttons()
                elif event.type == pygame.MOUSEWHEEL and self.state == "playing":
                    self.handle_playing_event(event)
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.state == "playing":
                        self.handle_playing_event(event)
                    elif event.button != 1:
                        continue  # the wheel also counts as a button
                    elif self.state == "create":
                        self.handle_create_click(event)
                    else:
                        self.handle_click(event.pos)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.reset_mining()
                    self.mining_blocked_until_release = False

            self.update_mouse_capture()
            if self.state == "playing":
                keys = pygame.key.get_pressed()
                self.update_look(keys, dt)
                if not self.inventory_open:
                    self.player.update(self.world, keys, dt)
                self.update_underwater(dt)
                self.update_lava(dt)
                self.world.update_leaf_decay(dt)
                self.update_mining(dt)
                self.update_mining_particles(dt)
                self.player.attack_cooldown = max(0, self.player.attack_cooldown - dt)
                self.player.update_attack_animation(dt)
                if (not self.inventory_open and keys[pygame.K_f]
                        and self.player.attack_cooldown <= 0):
                    self.attack()
                self.water_update_timer += dt
                while self.water_update_timer >= WATER_UPDATE_INTERVAL:
                    self.world.update_water()
                    self.water_update_timer -= WATER_UPDATE_INTERVAL
                self.lava_update_timer += dt
                while self.lava_update_timer >= LAVA_UPDATE_INTERVAL:
                    self.world.update_lava()
                    self.lava_update_timer -= LAVA_UPDATE_INTERVAL
                self.sand_update_timer += dt
                while self.sand_update_timer >= SAND_UPDATE_INTERVAL:
                    self.world.update_sand()
                    self.sand_update_timer -= SAND_UPDATE_INTERVAL
                self.update_weather(dt)
                if not self.inventory_open:
                    self.spawn_environment_mobs(dt)
                    self.update_mobs(dt)
                if self.world.hunger and not self.inventory_open:
                    rate = {"Peaceful": 0.5, "Normal": 1.2, "Hard": 2.0}[self.difficulty]
                    self.player.hunger = max(0, self.player.hunger - rate * dt)
                    if self.player.hunger == 0:
                        self.player.take_damage(4 * dt)
                self.update_regeneration(dt)

                self.save_timer += dt
                if self.save_timer >= 30:
                    self.world_path = self.world.save(self.player)
                    self.save_timer = 0
                self.message_timer = max(0, self.message_timer - dt)
                if self.player.x <= 100 * TILE:
                    self.extend_world_left(300)
                elif self.player.x >= (self.world.width - 100) * TILE:
                    self.extend_world_right(300)
                self.refresh_hotbar()
                self.draw_world()

                if self.player.health <= 0:
                    self.respawn_player()
            else:
                if self.state == "menu":
                    self.draw_menu()
                elif self.state == "create":
                    self.draw_create()
                elif self.state == "load":
                    self.draw_load()
                elif self.state == "edit_world":
                    self.draw_edit_world()
                elif self.state == "confirm_delete":
                    self.draw_confirm_delete()
                elif self.state == "settings":
                    self.draw_settings()
                elif self.state == "confirm_exit":
                    self.draw_confirm_exit()
                elif self.state == "paused":
                    self.draw_pause()

            self.update_music(dt)
            pygame.display.flip()
