"""The game itself: start-up, starting a world and the main loop."""

import random
import sys

import pygame

from wildern.blocks import ARMOR_PROTECTION, LAVA_TILES, SURFACE_TILES, WATER_TILES
from wildern.entities.mobs import FluidMob, Slime
from wildern.entities.player import CHARACTERS, Player
from wildern.game.combat import CombatMixin
from wildern.game.controls import ControlsMixin
from wildern.game.hud import HudMixin
from wildern.game.inventory import InventoryMixin
from wildern.game.menus import MenusMixin
from wildern.game.mining import MiningMixin
from wildern.game.music import MusicMixin
from wildern.game.rendering import RenderingMixin
from wildern.game.survival import SurvivalMixin
from wildern.game.weather import WeatherMixin
from wildern.game.window import WindowMixin
from wildern.settings import (
    DAY_CYCLE_LENGTH, FOOD_REGEN_DURATION, HEIGHT, HOTBAR_SIZE, LAVA_UPDATE_INTERVAL, NIGHT_START,
    SAND_UPDATE_INTERVAL, TILE, WATER_UPDATE_INTERVAL, WIDTH, WORLD_H,
)
from wildern.ui import PixelFont
from wildern.utils import clamp
from wildern.world.world import World


class Game(
    WindowMixin, ControlsMixin, MusicMixin, WeatherMixin, SurvivalMixin,
    CombatMixin, MiningMixin, InventoryMixin, MenusMixin, RenderingMixin, HudMixin,
):
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Wildern")
        self.fullscreen = False
        self.screen = self.open_window()
        self.init_music()
        self.scene_surface = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = PixelFont(20)
        self.small = PixelFont(16)
        self.tiny = PixelFont(10)
        self.title_font = PixelFont(58, bold=True)
        self.state = "menu"
        self.init_menu_world()
        self.settings_return_state = "menu"
        self.exit_return_state = "menu"
        self.view_mode = "normal"
        self.clouds_enabled = True
        self.zoom_levels = (0.65, 0.8, 1.0, 1.2, 1.4)
        self.zoom_index = 2
        self.world = None
        self.player = None
        self.world_name = ""
        self.world_seed_text = ""
        self.create_input = "name"
        self.difficulty = "Normal"
        self.hunger = True
        self.keep_inventory = False
        self.character_index = 0
        self.camera_x = 0
        self.save_timer = 0
        self.message = ""
        self.message_timer = 0
        self.look_offset = 0
        self.camera_y = 0
        self.inventory_open = False
        self.workbench_open = False
        self.inventory_message = ""
        self.inventory_selected_item = None
        self.crafting_scroll = 0
        self.slimes = []
        self.zombies = []
        self.spiders = []
        self.fish = []
        self.squids = []
        self.laroms = []
        self.world_tick = 0
        self.water_update_timer = 0
        self.lava_update_timer = 0
        self.sand_update_timer = 0
        self.zombie_spawn_timer = 0
        self.spider_spawn_timer = 0
        self.aquatic_spawn_timer = 0
        self.larom_spawn_timer = 0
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
        self.mining_target = None
        self.mining_elapsed = 0
        self.mining_duration = 0
        self.mining_tool = None
        self.mining_particles = []
        self.mining_blocked_until_release = False
        self.init_menu_world()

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
        self.lightning_timer = random.uniform(3, 8)
        self.lightning_flash = 0
        self.lightning_bolt = []
        self.player = Player(self.world, CHARACTERS[self.character_index])
        self.water_update_timer = 0
        self.lava_update_timer = 0
        self.sand_update_timer = 0
        self.zombie_spawn_timer = 0
        self.spider_spawn_timer = 0
        self.aquatic_spawn_timer = 0
        self.larom_spawn_timer = 0
        self.world_tick = self.world.day_time
        saved_player = getattr(self.world, "player_data", None)
        if saved_player:
            for index, character in enumerate(CHARACTERS):
                if character["name"] == saved_player.get("character"):
                    self.character_index = index
                    self.player = Player(self.world, character)
                    break
            self.player.x = clamp(saved_player.get("x", self.player.x), self.player.w / 2,
                                  self.world.width * TILE - self.player.w / 2)
            self.player.y = saved_player.get("y", self.player.y)
            self.player.health = saved_player.get("health", 100)
            self.player.hunger = saved_player.get("hunger", 100)
            self.player.regeneration_timer = max(
                0, min(FOOD_REGEN_DURATION, saved_player.get("regeneration_timer", 0)))
            self.player.underwater_timer = max(
                0, saved_player.get("underwater_timer", 0))
            self.player.lava_timer = max(0, saved_player.get("lava_timer", 0))
            if saved_player.get("armor") in ARMOR_PROTECTION:
                self.player.armor = saved_player["armor"]
            self.player.inventory.update(saved_player.get("inventory", {}))
            self.player.hotbar = saved_player.get("hotbar", [""] * HOTBAR_SIZE)
            self.player.selected_slot = saved_player.get("selected_slot", 0)
            if saved_player.get("selected") in self.player.inventory:
                self.player.selected = saved_player["selected"]
            else:
                self.player.selected = self.player.hotbar[self.player.selected_slot]
            if self.player.selected and not any(self.player.hotbar):
                self.player.hotbar[0] = self.player.selected
        self.slimes = []
        self.zombies = []
        self.spiders = []
        self.fish = []
        self.squids = []
        self.laroms = []
        if self.difficulty != "Peaceful":
            rng = random.Random(self.world.seed + 23)
            for _ in range(7 if self.difficulty == "Normal" else 12):
                tx = rng.randrange(12, self.world.width - 12)
                ground_y = next((y for y in range(WORLD_H)
                                 if self.world.get(tx, y) in SURFACE_TILES), 24)
                self.slimes.append(Slime(tx * TILE + 16, ground_y * TILE - 22,
                                         self.difficulty))
        self.refresh_hotbar()
        self.state = "playing"
        self.inventory_open = False
        self.workbench_open = False
        if not self.world.default_spawn:
            self.world.default_spawn = [
                int(self.player.x // TILE),
                int((self.player.y + self.player.h) // TILE),
            ]
        if self.world.spawn and not saved_player:
            self.player.x = clamp(self.world.spawn[0] * TILE + TILE // 2,
                                  self.player.w / 2, self.world.width * TILE - self.player.w / 2)
            self.player.y = self.world.spawn[1] * TILE - self.player.h
        elif not self.world.spawn:
            self.world.spawn = self.world.default_spawn.copy()
        self.camera_x = clamp(self.player.x - WIDTH // 2, 0, self.world.width * TILE - WIDTH)
        self.camera_y = clamp(self.player.y - HEIGHT * 0.58, 0, WORLD_H * TILE - HEIGHT)
        self.look_offset = {"left": -300, "normal": 0, "right": 300}[self.view_mode]
        self.message = f"Welcome to {self.world.name}"
        self.message_timer = 4
        self.setup_buttons()

    def extend_world_left(self, columns):
        old_width = self.world.width
        self.world.extend_left(columns)
        shift = columns * TILE
        self.player.x += shift
        self.camera_x += shift
        if self.mining_target:
            self.mining_target = (self.mining_target[0] + columns,
                                  self.mining_target[1])
        for particle in self.mining_particles:
            particle["x"] += shift
        for group in self.mobs():
            for mob in group:
                mob.x += shift
        if self.difficulty != "Peaceful":
            rng = random.Random(self.world.seed + old_width + 1)
            for _ in range(3):
                tx = rng.randrange(12, columns - 12)
                ground_y = next(
                    (y for y in range(WORLD_H)
                     if self.world.get(tx, y) in SURFACE_TILES), 24)
                self.slimes.append(Slime(tx * TILE + 16,
                                         ground_y * TILE - 22,
                                         self.difficulty))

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
        return self.world.is_underground(int(self.player.x // TILE), int(self.player.y // TILE))

    def player_in_snow(self):
        return bool(self.player) and self.world.is_snowy(int(self.player.x // TILE))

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
                elif event.type == pygame.KEYDOWN and self.state == "edit_world":
                    if event.key == pygame.K_ESCAPE:
                        self.state = self.edit_return_state
                        self.setup_buttons()
                    elif event.key == pygame.K_BACKSPACE:
                        self.edit_name = self.edit_name[:-1]
                    elif event.key == pygame.K_RETURN:
                        self.save_world_edits()
                    elif event.unicode.isprintable() and len(self.edit_name) < 24:
                        self.edit_name += event.unicode
                elif event.type == pygame.KEYDOWN and self.state == "settings":
                    if event.key == pygame.K_ESCAPE:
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
                    elif self.state == "create":
                        self.handle_create_click(event)
                    else:
                        self.handle_click(event.pos)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.reset_mining()
                    self.mining_blocked_until_release = False

            if self.state == "playing":
                keys = pygame.key.get_pressed()
                if not self.inventory_open:
                    self.player.update(self.world, keys, dt, self.world_name)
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
                    for group in self.mobs():
                        for mob in list(group):
                            mob.update(self.world, self.player, dt)
                            if isinstance(mob, FluidMob):
                                fluid = LAVA_TILES if mob.kind == "larom" else WATER_TILES
                                if self.world.get(int(mob.x // TILE),
                                                  int(mob.y // TILE)) not in fluid:
                                    group.remove(mob)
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
                    old_width = self.world.width
                    self.world.extend_to(old_width + 300)
                    if self.difficulty != "Peaceful":
                        rng = random.Random(self.world.seed + old_width)
                        for _ in range(3):
                            tx = rng.randrange(old_width + 12, self.world.width - 12)
                            ground_y = next((y for y in range(WORLD_H)
                                             if self.world.get(tx, y) in SURFACE_TILES), 24)
                            self.slimes.append(Slime(tx * TILE + 16,
                                                     ground_y * TILE - 22,
                                                     self.difficulty))
                target_camera_x = self.player.x - WIDTH // 2 + self.look_offset
                self.camera_x += (target_camera_x - self.camera_x) * min(1, dt * 6)
                self.camera_x = clamp(self.camera_x, 0, self.world.width * TILE - WIDTH)
                target_camera_y = self.player.y - HEIGHT * 0.58
                self.camera_y += (target_camera_y - self.camera_y) * min(1, dt * 6)
                self.camera_y = min(WORLD_H * TILE - HEIGHT, self.camera_y)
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
