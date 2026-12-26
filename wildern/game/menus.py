"""Menu, settings, pause and world-management screens."""

import json
import math
import random
import sys

import pygame

from wildern import paths
from wildern.blocks import WATER_TILES
from wildern.entities.mobs import Fish, FluidMob, Slime, Spider, Squid
from wildern.entities.player import CHARACTERS
from wildern.game.controls import CONTROLS_HELP
from wildern.render import Camera, Scene
from wildern.settings import (
    DAY_LENGTH, HEIGHT, PERSPECTIVE_MAX, PERSPECTIVE_MIN, PERSPECTIVE_STEP,
    THIRD_PERSON_PERSPECTIVE, TILE, WIDTH, WORLD_D, WORLD_H,
)
from wildern.ui import Button, Label, ScrollPage, Slider, TextField
from wildern.utils import clamp
from wildern.world.world import World

SCROLLING_SCREENS = ("settings", "edit_world")


class MenusMixin:
    def init_menus(self):
        self.buttons = []
        self.page = ScrollPage((110, 92, 740, 412))
        self.laid_out_state = None
        self.init_menu_world()

    def setup_buttons(self):
        """Lay out the current screen; called whenever the screen or a choice on it changes."""
        cx = WIDTH // 2
        self.buttons = []
        if self.state != self.laid_out_state:
            self.laid_out_state = self.state
            self.page.reset()
        if self.state in SCROLLING_SCREENS:
            self.page.set_widgets(self.settings_widgets() if self.state == "settings"
                                  else self.edit_world_widgets())
        if self.state == "menu":
            self.buttons = [
                Button((cx - 150, 205, 300, 50), "Create World", "create"),
                Button((cx - 150, 270, 300, 50), "Load World", "load"),
                Button((cx - 150, 335, 300, 50), "Settings", "settings"),
                Button((cx - 150, 400, 300, 50), "Exit", "quit"),
            ]
        elif self.state == "confirm_exit":
            self.buttons = [
                Button((290, 315, 170, 48), "Yes", "exit_yes"),
                Button((500, 315, 170, 48), "No", "exit_no"),
            ]
        elif self.state == "create":
            self.buttons = [
                Button((90, 155, 170, 44), "Peaceful", "Peaceful", self.difficulty == "Peaceful"),
                Button((270, 155, 170, 44), "Normal", "Normal", self.difficulty == "Normal"),
                Button((450, 155, 170, 44), "Hard", "Hard", self.difficulty == "Hard"),
                Button((90, 245, 170, 44), "Hunger On", "hunger_on", self.hunger),
                Button((270, 245, 170, 44), "Hunger Off", "hunger_off", not self.hunger),
                Button((450, 245, 170, 44),
                       f"Keep: {'On' if self.keep_inventory else 'Off'}",
                       "toggle_keep_inventory", self.keep_inventory),
                Button((650, 155, 220, 44), "Ranger", "char0", self.character_index == 0),
                Button((650, 205, 220, 44), "Explorer", "char1", self.character_index == 1),
                Button((650, 255, 220, 44), "Gardener", "char2", self.character_index == 2),
                Button((cx - 190, 420, 180, 52), "Create", "start"),
                Button((cx + 10, 420, 180, 52), "Back", "back"),
            ]
        elif self.state == "load":
            worlds = self.world_files()
            page_size = 6
            page_count = max(1, (len(worlds) + page_size - 1) // page_size)
            self.load_page = clamp(self.load_page, 0, page_count - 1)
            start = self.load_page * page_size
            self.load_world_paths = worlds[start:start + page_size]
            self.buttons = [
                Button((110, 132 + i * 46, 740, 38), self.world_list_label(path),
                       f"select_world:{i}", path == self.selected_world_path)
                for i, path in enumerate(self.load_world_paths)
            ]
            self.buttons.extend([
                Button((95, 434, 145, 44), "Edit", "edit_selected",
                       self.selected_world_path is not None),
                Button((265, 434, 145, 44), "Play", "load_selected",
                       self.selected_world_path is not None),
                Button((435, 434, 145, 44), "Delete", "delete_selected",
                       self.selected_world_path is not None),
                Button((605, 434, 145, 44), "Back", "back"),
            ])
            if page_count > 1:
                self.buttons.extend([
                    Button((300, 490, 145, 34), "Previous", "previous_page"),
                    Button((515, 490, 145, 34), "Next", "next_page"),
                ])
        elif self.state == "confirm_delete":
            self.buttons = [
                Button((290, 315, 170, 48), "Delete World", "confirm_delete"),
                Button((500, 315, 170, 48), "Keep World", "cancel_delete"),
            ]
        elif self.state == "paused":
            self.buttons = [
                Button((cx - 150, 125, 300, 36), "Resume", "resume"),
                Button((cx - 150, 170, 300, 36), "Save World", "pause_save"),
                Button((cx - 150, 215, 300, 36), "Edit World", "pause_edit"),
                Button((cx - 150, 260, 300, 36), "Load World", "pause_load"),
                Button((cx - 150, 305, 300, 36), "Save & Main Menu", "pause_menu"),
                Button((cx - 150, 350, 300, 36), "Settings", "pause_settings"),
                Button((cx - 150, 395, 300, 36), "Save & Exit", "pause_exit"),
                Button((cx - 150, 440, 300, 36), "Exit", "quit"),
            ]

    def settings_widgets(self):
        """What is on the settings page, in page coordinates."""
        third_person = self.perspective <= THIRD_PERSON_PERSPECTIVE
        widgets = [
            Label((20, 16), 690, f"Perspective  {self.perspective:.2f}  "
                  f"({'Third' if third_person else 'First'} person)", self.font),
            Slider((20, 48, 690, 34), PERSPECTIVE_MIN, PERSPECTIVE_MAX, PERSPECTIVE_STEP,
                   self.perspective, self.set_perspective),
            Label((20, 96), 690, f"Drag to zoom your view out or in. {PERSPECTIVE_MIN:.2f} "
                  "shows you from behind.", self.small),
            Label((20, 158), 690, "Clouds in the sky", self.font),
            Button((20, 188, 250, 44), f"Clouds: {'On' if self.clouds_enabled else 'Off'}",
                   "toggle_clouds", self.clouds_enabled),
            Label((20, 262), 690, "Controls", self.font),
        ]
        y = 296
        for keys, effect in CONTROLS_HELP:
            widgets += [Label((20, y), 250, keys, self.small, (232, 210, 145)),
                        Label((280, y), 430, effect, self.small)]
            y += 28
        widgets.append(Button((265, y + 16, 200, 44), "Back", "settings_back"))
        return widgets

    def set_perspective(self, value):
        self.perspective = value
        self.page.widgets[0] = self.settings_widgets()[0]  # keeps the slider being dragged

    def edit_world_widgets(self):
        """What is on the page for changing a world, in page coordinates."""
        return [
            Label((20, 16), 700, "World name (type to change)", self.font),
            TextField((20, 44, 700, 44), self.edit_name or "Untitled"),
            Label((20, 116), 700, "Difficulty", self.font),
            *(Button((20 + index * 185, 144, 170, 44), difficulty, difficulty,
                     self.edit_difficulty == difficulty)
              for index, difficulty in enumerate(("Peaceful", "Normal", "Hard"))),
            Label((20, 216), 700, "Hunger", self.font),
            Button((20, 244, 190, 44), "Hunger On", "edit_hunger_on", self.edit_hunger),
            Button((225, 244, 190, 44), "Hunger Off", "edit_hunger_off", not self.edit_hunger),
            Label((20, 316), 700, "Keep inventory on death", self.font),
            Button((20, 344, 190, 44), f"Keep: {'On' if self.edit_keep_inventory else 'Off'}",
                   "toggle_edit_keep_inventory", self.edit_keep_inventory),
            Label((20, 416), 700, "Changing these settings keeps the current terrain, items, "
                  "and spawn point.", self.small),
            Button((150, 462, 200, 48), "Save Changes", "save_world_edits"),
            Button((380, 462, 200, 48), "Cancel", "back_to_load"),
        ]

    def handle_page_event(self, event):
        """Input on a scrolling screen."""
        action = self.page.handle_event(event)
        if action:
            self.run_action(action)

    def handle_edit_world_key(self, event):
        if event.key == pygame.K_ESCAPE:
            self.state = self.edit_return_state
        elif event.key == pygame.K_RETURN:
            self.save_world_edits()
        elif event.key == pygame.K_BACKSPACE:
            self.edit_name = self.edit_name[:-1]
        elif event.unicode.isprintable() and len(self.edit_name) < 24:
            self.edit_name += event.unicode
        self.setup_buttons()

    def world_files(self):
        paths.SAVE_DIR.mkdir(parents=True, exist_ok=True)
        return sorted(paths.SAVE_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)

    def world_list_label(self, path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            seed = data.get("seed", "unknown")
            return f"{data.get('name', path.stem)}  â€¢  Seed {seed}"
        except (OSError, json.JSONDecodeError):
            return f"{path.stem}  â€¢  unreadable save"

    def handle_click(self, pos):
        for button in self.buttons:
            if button.hit(pos):
                self.run_action(button.action)
                return

    def run_action(self, action):
        if action == "create":
            self.world_name = ""
            self.world_seed_text = ""
            self.create_input = "name"
            self.state = "create"
        elif action == "load":
            self.load_return_state = "menu"
            self.state = "load"
        elif action == "quit":
            if self.state == "menu":
                pygame.quit()
                sys.exit()
            self.exit_return_state = self.state
            self.state = "confirm_exit"
        elif action == "exit_yes":
            pygame.quit()
            sys.exit()
        elif action == "exit_no":
            self.state = self.exit_return_state
        elif action == "settings":
            self.settings_return_state = "menu"
            self.state = "settings"
        elif action == "settings_back":
            self.state = self.settings_return_state
        elif action == "pause_settings":
            self.settings_return_state = "paused"
            self.state = "settings"
        elif action == "toggle_clouds":
            self.clouds_enabled = not self.clouds_enabled
        elif action == "pause_exit":
            try:
                self.world.save(self.player)
            except OSError as exc:
                self.message = f"Could not save world: {exc}"
                self.message_timer = 5
                self.state = "paused"
            else:
                pygame.quit()
                sys.exit()
        elif action == "back":
            self.state = self.load_return_state if self.state == "load" else "menu"
            if self.state == "paused":
                self.setup_buttons()
        elif action == "back_to_load":
            self.state = self.edit_return_state
        elif action.startswith("select_world:"):
            index = int(action.split(":", 1)[1])
            self.selected_world_path = self.load_world_paths[index]
            self.setup_buttons()
        elif action == "previous_page":
            self.load_page = max(0, self.load_page - 1)
            self.setup_buttons()
        elif action == "next_page":
            self.load_page += 1
            self.setup_buttons()
        elif action == "edit_selected" and self.selected_world_path:
            try:
                data = json.loads(self.selected_world_path.read_text(encoding="utf-8"))
                self.edit_name = data.get("name", self.selected_world_path.stem)
                self.edit_difficulty = data.get("difficulty", "Normal")
                self.edit_hunger = data.get("hunger", True)
                self.edit_keep_inventory = data.get("keep_inventory", False)
                self.edit_return_state = "load"
                self.state = "edit_world"
            except (OSError, json.JSONDecodeError) as exc:
                self.message = f"Could not open world settings: {exc}"
                self.message_timer = 5
        elif action == "load_selected" and self.selected_world_path:
            try:
                loaded = World.load(self.selected_world_path)
                self.character_index = 0
                self.start_world(loaded)
            except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
                self.message = f"Could not load world: {exc}"
                self.message_timer = 5
        elif action == "delete_selected" and self.selected_world_path:
            self.delete_world_path = self.selected_world_path
            self.state = "confirm_delete"
        elif action == "confirm_delete" and self.delete_world_path:
            try:
                self.delete_world_path.unlink()
                self.selected_world_path = None
                self.delete_world_path = None
                self.state = "load"
            except OSError as exc:
                self.message = f"Could not delete world: {exc}"
                self.message_timer = 5
        elif action == "cancel_delete":
            self.delete_world_path = None
            self.state = "load"
        elif action in ("Peaceful", "Normal", "Hard") and self.state == "edit_world":
            self.edit_difficulty = action
        elif action == "edit_hunger_on":
            self.edit_hunger = True
        elif action == "edit_hunger_off":
            self.edit_hunger = False
        elif action == "toggle_keep_inventory":
            self.keep_inventory = not self.keep_inventory
        elif action == "toggle_edit_keep_inventory":
            self.edit_keep_inventory = not self.edit_keep_inventory
        elif action == "save_world_edits":
            self.save_world_edits()
        elif action == "resume":
            self.state = "playing"
        elif action == "pause_save":
            self.world_path = self.world.save(self.player)
            self.message = "World saved"
            self.message_timer = 2
        elif action == "pause_edit":
            try:
                self.world_path = self.world.save(self.player)
                self.selected_world_path = self.world_path
                data = json.loads(self.world_path.read_text(encoding="utf-8"))
                self.edit_name = data.get("name", self.world_path.stem)
                self.edit_difficulty = data.get("difficulty", self.difficulty)
                self.edit_hunger = data.get("hunger", self.hunger)
                self.edit_keep_inventory = data.get(
                    "keep_inventory", self.world.keep_inventory)
                self.edit_return_state = "paused"
                self.state = "edit_world"
            except (OSError, json.JSONDecodeError) as exc:
                self.message = f"Could not open world settings: {exc}"
                self.message_timer = 5
        elif action == "pause_load":
            try:
                self.world_path = self.world.save(self.player)
                self.selected_world_path = self.world_path
                self.load_return_state = "paused"
                self.state = "load"
            except OSError as exc:
                self.message = f"Could not save world: {exc}"
                self.message_timer = 5
        elif action == "pause_menu":
            self.world.save(self.player)
            self.state = "menu"
        elif action in ("Peaceful", "Normal", "Hard"):
            self.difficulty = action
        elif action == "hunger_on":
            self.hunger = True
        elif action == "hunger_off":
            self.hunger = False
        elif action.startswith("char"):
            self.character_index = int(action[-1])
        elif action == "start":
            self.start_world()
        self.setup_buttons()

    def save_world_edits(self):
        if not self.selected_world_path:
            return
        old_path = self.selected_world_path
        name = self.edit_name.strip()[:24] or "Untitled"
        safe_name = "".join(c for c in name if c.isalnum() or c in " -_").strip()
        if not safe_name:
            safe_name = "Untitled"
        new_path = old_path.with_name(f"{safe_name}.json")
        if new_path.exists() and new_path != old_path:
            self.message = "A world with that name already exists"
            self.message_timer = 3
            return
        try:
            data = json.loads(old_path.read_text(encoding="utf-8"))
            data["name"] = name
            data["difficulty"] = self.edit_difficulty
            data["hunger"] = self.edit_hunger
            data["keep_inventory"] = self.edit_keep_inventory
            temp_path = new_path.with_name(new_path.name + ".tmp")
            temp_path.write_text(json.dumps(data), encoding="utf-8")
            temp_path.replace(new_path)
            if new_path != old_path:
                old_path.unlink()
            self.selected_world_path = new_path
            self.state = self.edit_return_state
            if self.edit_return_state == "paused" and self.world:
                self.world_path = new_path
                self.world.name = name
                self.world.difficulty = self.edit_difficulty
                self.world.hunger = self.edit_hunger
                self.world.keep_inventory = self.edit_keep_inventory
                self.difficulty = self.edit_difficulty
                self.hunger = self.edit_hunger
                self.keep_inventory = self.edit_keep_inventory
                if self.difficulty == "Peaceful":
                    self.slimes.clear()
                    self.zombies.clear()
                    self.spiders.clear()
                    self.laroms.clear()
                elif not self.slimes and not self.zombies:
                    self.spawn_world_slimes()
            self.message = f"Saved settings for {name}"
            self.message_timer = 3
        except (OSError, json.JSONDecodeError) as exc:
            self.message = f"Could not save world settings: {exc}"
            self.message_timer = 5
        self.setup_buttons()

    def init_menu_world(self):
        """The world drifting by behind the main menu, with a few wandering mobs."""
        world = self.menu_world = World("MenuBg", difficulty="Normal", hunger=False)
        self.menu_mobs = []
        for _ in range(12):
            tx, tz = random.randrange(15, world.width - 15), random.randrange(12, WORLD_D - 12)
            ground = world.ground_level(tx, tz)
            if ground is not None:
                self.menu_mobs.append(random.choice((Slime, Spider)).on_block(tx, ground, tz))
        middle = (world.width // 2, WORLD_H // 2, WORLD_D // 2)
        water = world.cells_near(middle, (world.width, WORLD_H, WORLD_D), WATER_TILES).tolist()
        for kind in (Fish, Squid) * 5 if water else ():
            self.menu_mobs.append(kind.in_block(*random.choice(water)))
        self.menu_camera = Camera(world.width * TILE / 2, 0, WORLD_D * TILE * 0.45,
                                  yaw=0.5, pitch=-0.28)
        self.menu_time = 40.0

    def update_menu_world(self, dt):
        world, camera = self.menu_world, self.menu_camera
        self.menu_time += dt
        # Fly along the valley and turn around at its ends.
        camera.yaw = 0.5 + math.sin(self.menu_time / 25) * 0.4
        camera.x = (world.width / 2 + math.sin(self.menu_time / 120) * world.width * 0.35) * TILE
        ahead = [int(camera.x // TILE) + distance for distance in range(-2, 12)]
        ground = min(world.sky_surface(tx, tz) for tx in ahead
                     for tz in range(WORLD_D // 2 - 8, WORLD_D // 2 + 8))
        height = (ground - 5) * TILE
        camera.y = height if not camera.y else camera.y + (height - camera.y) * min(1, dt)
        for mob in self.menu_mobs:
            if isinstance(mob, FluidMob):
                mob.update(world, None, dt)
            else:
                mob.wander(dt)
                mob.move(world, dt)

    def draw_menu(self):
        self.update_menu_world(0.016)
        self.screen.blit(self.renderer.draw(Scene(
            self.menu_world, self.menu_camera, self.menu_time % (DAY_LENGTH - 10),
            clouds=self.clouds_enabled, mobs=self.menu_mobs)), (0, 0))
        pygame.draw.rect(self.screen, (25, 38, 42), (WIDTH // 2 - 235, 45, 470, 450),
                         border_radius=18)
        pygame.draw.rect(self.screen, (145, 178, 132), (WIDTH // 2 - 235, 45, 470, 450),
                         3, border_radius=18)
        title = self.title_font.render("WILDERN", True, (232, 210, 145))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 125)))
        subtitle = self.small.render("GATHER • BUILD • EXPLORE", True,
                                     (205, 222, 209), letter_spacing=4)
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 170)))
        for button in self.buttons:
            button.draw(self.screen, self.font)

    def draw_page(self, title):
        """A scrolling screen: a title above a framed page."""
        self.screen.fill((30, 47, 57))
        heading = self.title_font.render(title, True, (232, 210, 145))
        self.screen.blit(heading, heading.get_rect(center=(WIDTH // 2, 45)))
        frame = self.page.viewport.inflate(20, 20)
        pygame.draw.rect(self.screen, (25, 38, 42), frame)
        pygame.draw.rect(self.screen, (145, 178, 132), frame, 3)
        self.page.draw(self.screen, self.font)

    def draw_settings(self):
        self.draw_page("SETTINGS")

    def draw_confirm_exit(self):
        self.screen.fill((30, 47, 57))
        if self.exit_return_state == "paused" and self.world:
            self.draw_world()
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((9, 16, 18, 185))
            self.screen.blit(shade, (0, 0))
        else:
            buttons = self.buttons
            self.buttons = []
            self.draw_menu()
            self.buttons = buttons
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((9, 16, 18, 145))
            self.screen.blit(shade, (0, 0))
        panel = pygame.Rect(190, 105, 580, 320)
        pygame.draw.rect(self.screen, (32, 41, 43), panel)
        pygame.draw.rect(self.screen, (193, 139, 112), panel, 3)
        title = self.font.render("Discard unsaved changes?", True,
                                 (244, 216, 186))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 165)))
        detail = self.small.render("Yes exits now. No returns to the previous screen.",
                                   True, (222, 224, 212))
        self.screen.blit(detail, detail.get_rect(center=(WIDTH // 2, 220)))
        for button in self.buttons:
            button.draw(self.screen, self.font)

    def draw_create(self):
        self.screen.fill((30, 47, 57))
        self.screen.fill((55, 82, 91))
        title = self.font.render("Create a new world", True, (245, 247, 240))
        self.screen.blit(title, (90, 42))
        self.screen.blit(self.font.render(
            "World name", True, (220, 228, 220), letter_spacing=1), (90, 63))
        name_rect = pygame.Rect(90, 84, 530, 40)
        seed_rect = pygame.Rect(90, 343, 530, 40)
        pygame.draw.rect(self.screen, (55, 78, 64) if self.create_input == "name"
                         else (34, 42, 48), name_rect, border_radius=8)
        pygame.draw.rect(self.screen, (55, 78, 64) if self.create_input == "seed"
                         else (34, 42, 48), seed_rect, border_radius=8)
        pygame.draw.rect(self.screen, (151, 185, 140), name_rect, 2, border_radius=8)
        pygame.draw.rect(self.screen, (151, 185, 140), seed_rect, 2, border_radius=8)
        name_text = self.world_name or "New Wildern"
        name_label = self.font.render(name_text, True, (245, 247, 240),
                                      letter_spacing=1)
        self.screen.blit(name_label, (105, 93))

        self.screen.blit(self.font.render("Difficulty", True, (220, 228, 220)), (90, 132))
        self.screen.blit(self.font.render("Hunger", True, (220, 228, 220)), (90, 218))
        self.screen.blit(self.font.render("Keep on death", True, (220, 228, 220)),
                         (450, 218))
        self.screen.blit(self.font.render("Character", True, (220, 228, 220)), (650, 125))
        self.screen.blit(self.font.render(
            "Seed: numbers only; blank = random", True, (220, 228, 220),
            letter_spacing=1), (90, 318))
        seed_label = self.font.render(self.world_seed_text or "Random", True,
                                       (245, 247, 240), letter_spacing=1)
        self.screen.blit(seed_label, (105, 352))
        for button in self.buttons:
            button.draw(self.screen, self.font)

        preview = pygame.Rect(650, 315, 220, 70)
        pygame.draw.rect(self.screen, (36, 44, 52), preview, border_radius=8)
        char = CHARACTERS[self.character_index]
        pygame.draw.circle(self.screen, char["color"], (690, 350), 18)
        pygame.draw.rect(self.screen, char["color"], (702, 350, 12, 25))

    def handle_create_key(self, event):
        if event.key == pygame.K_BACKSPACE:
            if self.create_input == "seed":
                self.world_seed_text = self.world_seed_text[:-1]
            else:
                self.world_name = self.world_name[:-1]
        elif event.key == pygame.K_TAB:
            self.create_input = "seed" if self.create_input == "name" else "name"
        elif event.key == pygame.K_RETURN:
            self.start_world()
        elif self.create_input == "seed":
            if event.unicode.isascii() and event.unicode.isdigit() and len(self.world_seed_text) < 20:
                self.world_seed_text += event.unicode
        elif event.unicode.isprintable() and len(self.world_name) < 24:
            self.world_name += event.unicode

    def handle_create_click(self, event):
        if pygame.Rect(90, 84, 530, 40).collidepoint(event.pos):
            self.create_input = "name"
        elif pygame.Rect(90, 343, 530, 40).collidepoint(event.pos):
            self.create_input = "seed"
        else:
            self.handle_click(event.pos)

    def draw_load(self):
        self.screen.fill((30, 47, 57))
        self.screen.fill((55, 82, 91))
        title = self.font.render("Worlds", True, (245, 247, 240))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 70)))
        paths = self.world_files()
        if not paths:
            empty = self.small.render("No saved worlds yet â€” create one from the main menu.",
                                      True, (210, 218, 210))
            self.screen.blit(empty, empty.get_rect(center=(WIDTH // 2, 190)))
        else:
            page_count = max(1, (len(paths) + 5) // 6)
            page_label = self.small.render(
                f"Page {self.load_page + 1} of {page_count}  â€¢  Select a world, then Play, Edit, or Delete",
                True, (215, 225, 214))
            self.screen.blit(page_label, page_label.get_rect(center=(WIDTH // 2, 102)))
        for button in self.buttons:
            button.draw(self.screen, self.font)
        if len(paths) > 6:
            self.screen.blit(self.small.render(f"{len(paths)} saved worlds",
                                               True, (205, 215, 207)), (WIDTH - 160, 500))

    def draw_edit_world(self):
        self.draw_page("EDIT WORLD")
        if self.message_timer > 0:
            message = self.small.render(self.message, True, (255, 195, 175))
            self.screen.blit(message, message.get_rect(center=(WIDTH // 2, 526)))

    def draw_confirm_delete(self):
        self.screen.fill((30, 47, 57))
        self.screen.fill((39, 49, 52))
        panel = pygame.Rect(190, 105, 580, 320)
        pygame.draw.rect(self.screen, (32, 41, 43), panel, border_radius=14)
        pygame.draw.rect(self.screen, (193, 139, 112), panel, 3, border_radius=14)
        title = self.font.render("Delete this world?", True, (244, 216, 186))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 165)))
        name = self.delete_world_path.stem if self.delete_world_path else "selected world"
        detail = self.small.render(f'"{name}" and its saved progress will be permanently removed.',
                                   True, (222, 224, 212))
        self.screen.blit(detail, detail.get_rect(center=(WIDTH // 2, 220)))
        for button in self.buttons:
            button.draw(self.screen, self.font)
        if self.message_timer > 0:
            error = self.small.render(self.message, True, (255, 195, 175))
            self.screen.blit(error, error.get_rect(center=(WIDTH // 2, 390)))

    def draw_pause(self):
        self.screen.fill((30, 47, 57))
        self.draw_world()
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((9, 16, 18, 185))
        self.screen.blit(shade, (0, 0))
        panel = pygame.Rect(WIDTH // 2 - 220, 35, 440, 470)
        pygame.draw.rect(self.screen, (35, 47, 46), panel, border_radius=18)
        pygame.draw.rect(self.screen, (194, 179, 130), panel, 3, border_radius=18)
        title = self.title_font.render("PAUSED", True, (232, 210, 145))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 82)))
        for button in self.buttons:
            button.draw(self.screen, self.font)
        self.screen.blit(self.small.render("ESC to resume", True, (207, 220, 207)),
                         (WIDTH // 2 - 50, 483))
