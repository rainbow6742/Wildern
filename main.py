import json
import math
import os
import random
import sys
from pathlib import Path

import pygame


WIDTH, HEIGHT = 960, 540
TILE = 32
WORLD_W, WORLD_H = 600, 64
if getattr(sys, "frozen", False):
    SAVE_DIR = Path(os.environ.get("APPDATA", Path.home())) / "Wildern" / "worlds"
else:
    SAVE_DIR = Path(__file__).resolve().parent / "worlds"

SKY = (112, 183, 224)
COLORS = {
    "grass": (82, 143, 55),
    "dirt": (125, 83, 48),
    "stone": (118, 122, 127),
    "deepslate": (65, 72, 81),
    "wood": (142, 96, 52),
    "leaf": (54, 125, 53),
    "sand": (211, 190, 119),
    "water": (47, 137, 199),
    "bedrock": (38, 40, 46),
    "coal": (47, 48, 51),
    "iron": (191, 137, 105),
    "copper": (192, 111, 66),
    "diamond": (74, 221, 213),
    "planks": (187, 139, 77),
    "workbench": (153, 101, 55),
    "torch": (246, 190, 74),
    "apple": (207, 63, 53),
    "slime": (91, 207, 106),
    "stick": (177, 127, 71),
    "wood_pickaxe": (180, 138, 82),
    "iron_pickaxe": (192, 201, 202),
    "bed": (172, 75, 79),
    "rotten_flesh": (139, 107, 76),
}
ITEMS = tuple(COLORS)
HOTBAR_SIZE = 9
SOLID_TILES = {
    "grass", "dirt", "stone", "deepslate", "sand", "bedrock",
    "coal", "iron", "copper", "diamond", "planks", "workbench", "bed",
}
ORE_TILES = ("coal", "iron", "copper", "diamond")
RECIPES = (
    ("Planks", "planks", {"wood": 1}, 4),
    ("Sticks x4", "stick", {"planks": 2}, 4),
    ("Workbench", "workbench", {"planks": 4}, 1),
    ("Torch x4", "torch", {"coal": 1, "wood": 1}, 4),
    ("Wood pickaxe", "wood_pickaxe", {"planks": 3, "stick": 2}, 1),
    ("Iron pickaxe", "iron_pickaxe", {"iron": 3, "stick": 2}, 1),
    ("Bed", "bed", {"planks": 4, "leaf": 2}, 1),
)

CHARACTERS = [
    {"name": "Ranger", "color": (70, 145, 220), "speed": 1.08},
    {"name": "Explorer", "color": (235, 176, 62), "speed": 1.12},
    {"name": "Gardener", "color": (83, 178, 99), "speed": 1.03},
]


def clamp(value, low, high):
    return max(low, min(high, value))


class Button:
    def __init__(self, rect, text, action, selected=False):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.action = action
        self.selected = selected

    def draw(self, surface, font):
        color = (70, 155, 92) if self.selected else (48, 55, 66)
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, (220, 226, 222), self.rect, 2, border_radius=8)
        label = font.render(self.text, True, (244, 247, 242))
        surface.blit(label, label.get_rect(center=self.rect.center))

    def hit(self, pos):
        return self.rect.collidepoint(pos)


class World:
    def __init__(self, name, difficulty="Normal", hunger=True, seed=None):
        self.name = name
        self.difficulty = difficulty
        self.hunger = hunger
        self.seed = seed if seed is not None else random.randint(1, 999999)
        self.width = WORLD_W
        self.tiles = []
        self.surface = []
        self.spawn = None
        self.default_spawn = None
        self.generate()

    def generate(self, width=None):
        self.width = width or self.width
        self.tiles = [[None for _ in range(WORLD_H)] for _ in range(self.width)]
        rng = random.Random(self.seed)
        surface = []
        h = 25
        for x in range(self.width):
            h += rng.choice([-1, 0, 0, 0, 1])
            h += round(math.sin(x / 19) * 0.28 + math.sin(x / 53) * 0.2)
            h = clamp(h, 18, 33)
            surface.append(h)

        for x, top in enumerate(surface):
            for y in range(WORLD_H):
                if y == top:
                    self.tiles[x][y] = "grass"
                elif y > top:
                    if y < top + 5:
                        self.tiles[x][y] = "dirt"
                    elif y >= 43:
                        self.tiles[x][y] = "deepslate"
                    else:
                        self.tiles[x][y] = "stone"

        self.surface = surface
        self._generate_water(surface, rng)
        self._generate_caves(surface, rng)
        self._generate_ores(surface, rng)
        self._generate_trees(surface, rng)
        for x in range(self.width):
            self.tiles[x][WORLD_H - 1] = "bedrock"

    def _generate_water(self, surface, rng):
        zones = []
        for center in range(55, self.width - 35, 95):
            center += rng.randint(-18, 18)
            half_width = rng.randint(5, 10)
            left = max(1, center - half_width)
            right = min(self.width - 1, center + half_width + 1)
            heights = sorted(surface[left:right])
            waterline = heights[int((len(heights) - 1) * 0.68)]
            zones.append((center, half_width, left, right, waterline))

        for center, half_width, left, right, waterline in zones:
            for x in range(left, right):
                distance = abs(x - center) / max(1, half_width)
                depth = 2 + round((1 - distance) * 2)
                floor = max(surface[x] + 1, waterline + depth)
                carve_from = min(surface[x], waterline)
                for y in range(carve_from, floor):
                    self.tiles[x][y] = None
                for y in range(waterline, min(floor, WORLD_H - 1)):
                    self.tiles[x][y] = "water"

        river_count = max(1, self.width // 360)
        for river_index in range(river_count):
            segment = self.width // river_count
            start = max(8, river_index * segment + rng.randint(8, max(9, segment // 3)))
            length = min(rng.randint(55, 90), self.width - start - 4)
            if length < 20:
                continue
            river_y = surface[start] + 1
            for x in range(start, start + length):
                river_y += clamp(surface[x] + 1 - river_y, -1, 1)
                river_y = clamp(river_y, 20, WORLD_H - 8)
                for offset in range(-2, 3):
                    tx = x + offset
                    if not 0 < tx < self.width:
                        continue
                    depth = 2 if abs(offset) < 2 else 1
                    floor = max(surface[tx] + 1, river_y + depth)
                    for y in range(min(surface[tx], river_y), floor):
                        self.tiles[tx][y] = None
                    if abs(offset) < 2:
                        for y in range(river_y, min(floor, WORLD_H - 1)):
                            self.tiles[tx][y] = "water"

    def _generate_caves(self, surface, rng):
        for _ in range(self.width // 6):
            x = rng.randrange(2, self.width - 2)
            y = rng.randrange(30, WORLD_H - 7)
            steps = rng.randrange(12, 45)
            for _ in range(steps):
                radius = rng.choice((1, 1, 2))
                for ox in range(-radius, radius + 1):
                    for oy in range(-radius, radius + 1):
                        tx, ty = x + ox, y + oy
                        if (0 <= tx < self.width and surface[tx] + 6 < ty < WORLD_H - 2
                                and ox * ox + oy * oy <= radius * radius + 1):
                            self.tiles[tx][ty] = None
                x = clamp(x + rng.choice((-1, 0, 1)), 1, self.width - 2)
                y = clamp(y + rng.choice((-1, 0, 1)), 29, WORLD_H - 3)

    def _generate_ores(self, surface, rng):
        for ore, count in (("coal", 500), ("iron", 330), ("copper", 330), ("diamond", 85)):
            for _ in range(count * self.width // WORLD_W):
                x = rng.randrange(self.width)
                min_y = max(48 if ore == "diamond" else 34, surface[x] + 8)
                y = rng.randrange(min_y, WORLD_H - 2)
                if self.tiles[x][y] in ("stone", "deepslate"):
                    self.tiles[x][y] = ore

    def _generate_trees(self, surface, rng):
        for x in range(4, self.width - 4, 5):
            if rng.random() >= 0.42:
                continue
            ground_y = surface[x]
            if self.tiles[x][ground_y] != "grass":
                continue
            trunk_top = ground_y - rng.randrange(4, 7)
            for y in range(trunk_top, ground_y):
                self.tiles[x][y] = "wood"
            for oy in range(-2, 3):
                for ox in range(-3, 4):
                    tx, ty = x + ox, trunk_top + oy
                    if (0 <= tx < self.width and 0 <= ty < WORLD_H - 1
                            and abs(ox) + abs(oy) < 5 and not self.tiles[tx][ty]):
                        self.tiles[tx][ty] = "leaf"

    def get(self, tx, ty):
        if 0 <= tx < self.width and 0 <= ty < WORLD_H:
            return self.tiles[tx][ty]
        return "bedrock" if ty >= WORLD_H else None

    def set(self, tx, ty, tile):
        if 0 <= tx < self.width and 0 <= ty < WORLD_H:
            self.tiles[tx][ty] = tile

    def extend_to(self, width):
        if width <= self.width:
            return
        previous_width = self.width
        previous_tiles = self.tiles
        previous_surface = self.surface
        self.generate(width)
        self.tiles[:previous_width] = previous_tiles
        self.surface[:previous_width] = previous_surface

    def save(self, player=None):
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(c for c in self.name if c.isalnum() or c in " -_").strip()
        safe_name = safe_name or "Untitled"
        path = SAVE_DIR / f"{safe_name}.json"
        data = {
            "name": self.name,
            "difficulty": self.difficulty,
            "hunger": self.hunger,
            "seed": self.seed,
            "width": self.width,
            "tiles": self.tiles,
            "surface": self.surface,
            "spawn": self.spawn,
            "default_spawn": self.default_spawn,
        }
        if player is not None:
            data["player"] = {
                "character": player.character["name"],
                "x": player.x,
                "y": player.y,
                "health": player.health,
                "hunger": player.hunger,
                "inventory": player.inventory,
                "selected": player.selected,
                "selected_slot": player.selected_slot,
                "hotbar": player.hotbar,
            }
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path):
        data = json.loads(path.read_text(encoding="utf-8"))
        world = cls(data["name"], data["difficulty"], data["hunger"], data["seed"])
        saved_tiles = data["tiles"]
        if len(saved_tiles) > WORLD_W:
            world.generate(len(saved_tiles))
        if (len(saved_tiles) == world.width
                and all(len(column) == WORLD_H for column in saved_tiles)):
            world.tiles = saved_tiles
            saved_surface = data.get("surface")
            if saved_surface and len(saved_surface) == world.width:
                world.surface = saved_surface
            else:
                world.surface = [
                    next((y for y, tile in enumerate(column)
                          if tile in SOLID_TILES), WORLD_H - 1)
                    for column in saved_tiles
                ]
        else:
            for x, column in enumerate(saved_tiles[:world.width]):
                for y, tile in enumerate(column[:WORLD_H - 1]):
                    world.tiles[x][y] = tile
            for x in range(world.width):
                world.tiles[x][WORLD_H - 1] = "bedrock"
        world.spawn = data.get("spawn")
        world.default_spawn = data.get("default_spawn")
        world.player_data = data.get("player")
        return world


class Slime:
    def __init__(self, x, y, difficulty):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0
        self.vy = 0
        self.health = 2 if difficulty == "Normal" else 3
        self.jump_timer = random.uniform(0.5, 2.0)
        self.attack_timer = 0

    def rect(self):
        return pygame.Rect(int(self.x - 13), int(self.y), 26, 22)

    def update(self, world, player, dt):
        direction = 1 if player.x > self.x else -1
        self.jump_timer -= dt
        if self.jump_timer <= 0:
            self.vx = direction * 80
            self.vy = -260
            self.jump_timer = random.uniform(1.0, 2.2)
        self.x += self.vx * dt
        self.vy = min(650, self.vy + 950 * dt)
        self.y += self.vy * dt
        rect = self.rect()
        tile_y = (rect.bottom - 1) // TILE
        for tx in range(max(0, rect.left // TILE), min(world.width, rect.right // TILE + 1)):
            if world.get(tx, tile_y) in SOLID_TILES:
                self.y = tile_y * TILE - rect.height
                self.vy = 0
                break
        self.x = clamp(self.x, 20, world.width * TILE - 20)
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.health = max(0, player.health - 8)
            self.attack_timer = 1.0


class Zombie:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vy = 0
        self.health = 3
        self.attack_timer = 0

    def rect(self):
        return pygame.Rect(int(self.x - 12), int(self.y), 24, 46)

    def update(self, world, player, dt):
        dx = player.x - self.x
        self.x += (1 if dx > 0 else -1) * min(abs(dx), 58 * dt)
        rect = self.rect()
        left, right = rect.left // TILE, (rect.right - 1) // TILE
        top, bottom = rect.top // TILE, (rect.bottom - 1) // TILE
        for ty in range(max(0, top), min(WORLD_H, bottom + 1)):
            for tx in range(max(0, left), min(world.width, right + 1)):
                if world.get(tx, ty) in SOLID_TILES and rect.colliderect(
                    pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
                ):
                    self.x -= (1 if dx > 0 else -1) * min(abs(dx), 58 * dt)
                    self.vy = -320
                    break
        self.vy = min(600, self.vy + 950 * dt)
        self.y += self.vy * dt
        rect = self.rect()
        foot_y = (rect.bottom - 1) // TILE
        for tx in range(max(0, rect.left // TILE), min(world.width, rect.right // TILE + 1)):
            if world.get(tx, foot_y) in SOLID_TILES:
                self.y = foot_y * TILE - rect.height
                self.vy = 0
                break
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.health = max(0, player.health - 10)
            self.attack_timer = 1.1


class Player:
    def __init__(self, world, character):
        self.character = character
        center = world.width // 2
        spawn_x = next(
            (x for radius in range(world.width)
             for x in (center - radius, center + radius)
             if 0 <= x < world.width and any(world.get(x, y) == "grass"
                                         for y in range(WORLD_H // 2))),
            center,
        )
        ground_y = next((y for y in range(WORLD_H // 2)
                         if world.get(spawn_x, y) == "grass"), 24)
        self.x = spawn_x * TILE + TILE // 2
        self.y = max(40, ground_y * TILE - 48)
        self.w, self.h = 24, 48
        self.vx = 0
        self.vy = 0
        self.on_ground = False
        self.facing = 1
        self.health = 100
        self.hunger = 100
        self.fall_speed = 0
        self.inventory = {item: 0 for item in ITEMS}
        self.hotbar = [""] * HOTBAR_SIZE
        self.selected_slot = 0
        self.selected = None
        self.attack_cooldown = 0

    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y), self.w, self.h)

    def collides(self, world):
        rect = self.rect()
        for ty in range(max(0, rect.top // TILE), min(WORLD_H, (rect.bottom - 1) // TILE + 1)):
            for tx in range(max(0, rect.left // TILE), min(world.width, (rect.right - 1) // TILE + 1)):
                if world.get(tx, ty) in SOLID_TILES:
                    if rect.colliderect(pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)):
                        return True
        return False

    def in_water(self, world):
        rect = self.rect()
        for ty in range(max(0, rect.top // TILE), min(WORLD_H, rect.bottom // TILE + 1)):
            for tx in range(max(0, rect.left // TILE), min(world.width, rect.right // TILE + 1)):
                if world.get(tx, ty) == "water":
                    return True
        return False

    def update(self, world, keys, dt, world_name):
        left = keys[pygame.K_a] or keys[pygame.K_LEFT]
        right = keys[pygame.K_d] or keys[pygame.K_RIGHT]
        move = (1 if right else 0) - (1 if left else 0)
        if move:
            self.facing = move
        self.vx = move * 210 * self.character["speed"]
        swimming = self.in_water(world)
        if ((keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE])
                and (self.on_ground or swimming)):
            self.vy = -430

        self.x += self.vx * dt
        if self.collides(world):
            self.x -= self.vx * dt
            self.vx = 0

        self.vy = min(700, self.vy + (350 if swimming else 1100) * dt)
        if swimming:
            self.vy = max(self.vy, -150)
        self.y += self.vy * dt
        if self.collides(world):
            self.y -= self.vy * dt
            if self.vy > 0:
                self.on_ground = True
                if self.vy > 480:
                    damage = min(75, int((self.vy - 480) * 0.14))
                    self.health = max(0, self.health - damage)
                    self.fall_speed = self.vy
            self.vy = 0
        else:
            self.on_ground = False

        self.x = clamp(self.x, self.w / 2, world.width * TILE - self.w / 2)



class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Wildern")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 20)
        self.small = pygame.font.SysFont("arial", 16)
        self.title_font = pygame.font.SysFont("arial", 58, bold=True)
        self.state = "menu"
        self.world = None
        self.player = None
        self.world_name = ""
        self.world_seed_text = ""
        self.create_input = "name"
        self.difficulty = "Normal"
        self.hunger = True
        self.character_index = 0
        self.camera_x = 0
        self.save_timer = 0
        self.message = ""
        self.message_timer = 0
        self.look_offset = 0
        self.camera_y = 0
        self.inventory_open = False
        self.slimes = []
        self.zombies = []
        self.world_tick = 0
        self.load_page = 0
        self.load_world_paths = []
        self.selected_world_path = None
        self.edit_name = ""
        self.edit_difficulty = "Normal"
        self.edit_hunger = True
        self.delete_world_path = None

    def setup_buttons(self):
        cx = WIDTH // 2
        if self.state == "menu":
            self.buttons = [
                Button((cx - 150, 230, 300, 54), "Create World", "create"),
                Button((cx - 150, 300, 300, 54), "Load World", "load"),
                Button((cx - 150, 370, 300, 54), "Quit", "quit"),
            ]
        elif self.state == "create":
            self.buttons = [
                Button((90, 155, 170, 44), "Peaceful", "Peaceful", self.difficulty == "Peaceful"),
                Button((270, 155, 170, 44), "Normal", "Normal", self.difficulty == "Normal"),
                Button((450, 155, 170, 44), "Hard", "Hard", self.difficulty == "Hard"),
                Button((90, 245, 170, 44), "Hunger On", "hunger_on", self.hunger),
                Button((270, 245, 170, 44), "Hunger Off", "hunger_off", not self.hunger),
                Button((650, 155, 220, 44), "Character: Ranger", "char0", self.character_index == 0),
                Button((650, 205, 220, 44), "Character: Explorer", "char1", self.character_index == 1),
                Button((650, 255, 220, 44), "Character: Gardener", "char2", self.character_index == 2),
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
        elif self.state == "edit_world":
            self.buttons = [
                Button((105, 185, 165, 42), "Peaceful", "Peaceful",
                       self.edit_difficulty == "Peaceful"),
                Button((285, 185, 165, 42), "Normal", "Normal",
                       self.edit_difficulty == "Normal"),
                Button((465, 185, 165, 42), "Hard", "Hard",
                       self.edit_difficulty == "Hard"),
                Button((105, 290, 190, 42), "Hunger On", "edit_hunger_on",
                       self.edit_hunger),
                Button((305, 290, 190, 42), "Hunger Off", "edit_hunger_off",
                       not self.edit_hunger),
                Button((245, 405, 190, 48), "Save Changes", "save_world_edits"),
                Button((465, 405, 190, 48), "Cancel", "back_to_load"),
            ]
        elif self.state == "confirm_delete":
            self.buttons = [
                Button((290, 315, 170, 48), "Delete World", "confirm_delete"),
                Button((500, 315, 170, 48), "Keep World", "cancel_delete"),
            ]
        elif self.state == "paused":
            self.buttons = [
                Button((cx - 150, 210, 300, 48), "Resume", "resume"),
                Button((cx - 150, 270, 300, 48), "Save World", "pause_save"),
                Button((cx - 150, 330, 300, 48), "Save & Main Menu", "pause_menu"),
            ]

    def world_files(self):
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        return sorted(SAVE_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)

    def world_list_label(self, path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            seed = data.get("seed", "unknown")
            return f"{data.get('name', path.stem)}  •  Seed {seed}"
        except (OSError, json.JSONDecodeError):
            return f"{path.stem}  •  unreadable save"

    def start_world(self, loaded=None):
        if loaded:
            self.world = loaded
            self.world_name = loaded.difficulty
            self.difficulty = loaded.difficulty
            self.hunger = loaded.hunger
        else:
            name = self.world_name.strip() or "New Wildern"
            seed = int(self.world_seed_text) if self.world_seed_text else None
            self.world = World(name, self.difficulty, self.hunger, seed)
            self.world_name = self.difficulty
        self.player = Player(self.world, CHARACTERS[self.character_index])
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
        if self.difficulty != "Peaceful":
            rng = random.Random(self.world.seed + 23)
            for _ in range(7 if self.difficulty == "Normal" else 12):
                tx = rng.randrange(12, self.world.width - 12)
                ground_y = next((y for y in range(WORLD_H)
                                 if self.world.get(tx, y) in ("grass", "sand")), 24)
                self.slimes.append(Slime(tx * TILE + 16, ground_y * TILE - 22,
                                         self.difficulty))
            for _ in range(7 if self.difficulty == "Normal" else 12):
                tx = rng.randrange(12, self.world.width - 12)
                ground_y = next((y for y in range(WORLD_H)
                                 if self.world.get(tx, y) == "grass"), 24)
                self.zombies.append(Zombie(tx * TILE + 16, ground_y * TILE - 46))
        self.state = "playing"
        self.inventory_open = False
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
        self.look_offset = 0
        self.message = f"Welcome to {self.world.name}"
        self.message_timer = 4
        self.setup_buttons()

    def handle_click(self, pos):
        for button in self.buttons:
            if button.hit(pos):
                action = button.action
                if action == "create":
                    self.world_name = ""
                    self.world_seed_text = ""
                    self.create_input = "name"
                    self.state = "create"
                elif action == "load":
                    self.state = "load"
                elif action == "quit":
                    pygame.quit()
                    sys.exit()
                elif action == "back":
                    self.state = "menu"
                elif action == "back_to_load":
                    self.state = "load"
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
                elif action == "save_world_edits":
                    self.save_world_edits()
                elif action == "resume":
                    self.state = "playing"
                elif action == "pause_save":
                    self.world.save(self.player)
                    self.message = "World saved"
                    self.message_timer = 2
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
                return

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
            temp_path = new_path.with_name(new_path.name + ".tmp")
            temp_path.write_text(json.dumps(data), encoding="utf-8")
            temp_path.replace(new_path)
            if new_path != old_path:
                old_path.unlink()
            self.selected_world_path = new_path
            self.state = "load"
            self.message = f"Saved settings for {name}"
            self.message_timer = 3
        except (OSError, json.JSONDecodeError) as exc:
            self.message = f"Could not save world settings: {exc}"
            self.message_timer = 5
        self.setup_buttons()

    def draw_menu(self):
        self.screen.fill((30, 47, 57))
        for i in range(0, WIDTH, TILE):
            pygame.draw.rect(self.screen, (36 + (i // TILE % 2) * 5, 65, 66),
                             (i, HEIGHT - 105, TILE, 105))
        pygame.draw.rect(self.screen, (82, 143, 55), (0, HEIGHT - 112, WIDTH, 18))
        pygame.draw.rect(self.screen, (125, 83, 48), (0, HEIGHT - 94, WIDTH, 94))
        for x in range(38, WIDTH, 118):
            pygame.draw.line(self.screen, (48, 113, 48), (x, HEIGHT - 111), (x, HEIGHT - 128), 3)
            pygame.draw.circle(self.screen, (54, 125, 53), (x, HEIGHT - 140), 27)
            pygame.draw.circle(self.screen, (71, 146, 63), (x - 10, HEIGHT - 148), 12)
        pygame.draw.rect(self.screen, (25, 38, 42), (WIDTH // 2 - 235, 65, 470, 340),
                         border_radius=18)
        pygame.draw.rect(self.screen, (145, 178, 132), (WIDTH // 2 - 235, 65, 470, 340),
                         3, border_radius=18)
        title = self.title_font.render("WILDERN", True, (232, 210, 145))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 125)))
        subtitle = self.small.render("GATHER • BUILD • EXPLORE", True, (205, 222, 209))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 170)))
        for button in self.buttons:
            button.draw(self.screen, self.font)

    def draw_create(self):
        self.screen.fill((55, 82, 91))
        title = self.font.render("Create a new world", True, (245, 247, 240))
        self.screen.blit(title, (90, 42))
        self.screen.blit(self.small.render("World name", True, (220, 228, 220)), (90, 63))
        name_rect = pygame.Rect(90, 84, 530, 40)
        seed_rect = pygame.Rect(90, 343, 530, 40)
        pygame.draw.rect(self.screen, (55, 78, 64) if self.create_input == "name"
                         else (34, 42, 48), name_rect, border_radius=8)
        pygame.draw.rect(self.screen, (55, 78, 64) if self.create_input == "seed"
                         else (34, 42, 48), seed_rect, border_radius=8)
        pygame.draw.rect(self.screen, (151, 185, 140), name_rect, 2, border_radius=8)
        pygame.draw.rect(self.screen, (151, 185, 140), seed_rect, 2, border_radius=8)
        name_text = self.world_name or "New Wildern"
        name_label = self.font.render(name_text, True, (245, 247, 240))
        self.screen.blit(name_label, (105, 93))

        self.screen.blit(self.font.render("Difficulty", True, (220, 228, 220)), (90, 132))
        self.screen.blit(self.font.render("Hunger", True, (220, 228, 220)), (90, 218))
        self.screen.blit(self.font.render("Character", True, (220, 228, 220)), (650, 125))
        self.screen.blit(self.small.render("World seed (numbers only; leave blank for random)",
                                           True, (220, 228, 220)), (90, 318))
        seed_label = self.font.render(self.world_seed_text or "Random", True, (245, 247, 240))
        self.screen.blit(seed_label, (105, 352))
        for button in self.buttons:
            button.draw(self.screen, self.small)

        mouse_x, mouse_y = pygame.mouse.get_pos()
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
        self.screen.fill((55, 82, 91))
        title = self.font.render("Worlds", True, (245, 247, 240))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 70)))
        paths = self.world_files()
        if not paths:
            empty = self.small.render("No saved worlds yet — create one from the main menu.",
                                      True, (210, 218, 210))
            self.screen.blit(empty, empty.get_rect(center=(WIDTH // 2, 190)))
        else:
            page_count = max(1, (len(paths) + 5) // 6)
            page_label = self.small.render(
                f"Page {self.load_page + 1} of {page_count}  •  Select a world, then Play, Edit, or Delete",
                True, (215, 225, 214))
            self.screen.blit(page_label, page_label.get_rect(center=(WIDTH // 2, 102)))
        for button in self.buttons:
            button.draw(self.screen, self.small)
        if len(paths) > 6:
            self.screen.blit(self.small.render(f"{len(paths)} saved worlds",
                                               True, (205, 215, 207)), (WIDTH - 160, 500))

    def draw_edit_world(self):
        self.screen.fill((55, 82, 91))
        title = self.font.render("Edit world settings", True, (245, 247, 240))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 70)))
        self.screen.blit(self.small.render("World name (type to change)", True,
                                           (220, 228, 220)), (105, 105))
        pygame.draw.rect(self.screen, (34, 42, 48), (105, 130, 740, 42), border_radius=8)
        name_label = self.font.render(self.edit_name or "Untitled", True, (245, 247, 240))
        self.screen.blit(name_label, (120, 139))
        self.screen.blit(self.small.render("Difficulty", True, (220, 228, 220)), (105, 157))
        self.screen.blit(self.small.render("Hunger", True, (220, 228, 220)), (105, 262))
        self.screen.blit(self.small.render(
            "Changing these settings keeps the current terrain, items, and spawn point.",
            True, (206, 218, 207)), (105, 355))
        for button in self.buttons:
            button.draw(self.screen, self.small)
        if self.message_timer > 0:
            message = self.small.render(self.message, True, (255, 195, 175))
            self.screen.blit(message, message.get_rect(center=(WIDTH // 2, 475)))

    def draw_confirm_delete(self):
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
            button.draw(self.screen, self.small)
        if self.message_timer > 0:
            error = self.small.render(self.message, True, (255, 195, 175))
            self.screen.blit(error, error.get_rect(center=(WIDTH // 2, 390)))

    def world_to_screen(self, tx, ty):
        return int(tx * TILE - self.camera_x), int(ty * TILE - self.camera_y)

    def draw_world(self):
        self.screen.fill(SKY)
        for cloud_x in range(int(self.camera_x * 0.35) // 240 - 1,
                             int((self.camera_x * 0.35 + WIDTH) // 240) + 2):
            x = cloud_x * 240 - int(self.camera_x * 0.35)
            y = 55 + (cloud_x * 37 % 100)
            for ox, oy, size in ((0, 8, 24), (20, 0, 28), (44, 9, 24), (20, 17, 28)):
                pygame.draw.rect(self.screen, (237, 246, 246),
                                 (x + ox, y + oy, size, size))
                pygame.draw.rect(self.screen, (215, 232, 235),
                                 (x + ox, y + oy + size - 4, size, 4))

        for tx in range(max(0, int(self.camera_x // TILE) - 1),
                        min(self.world.width, int((self.camera_x + WIDTH) // TILE) + 2)):
            start_y = max(0, int(self.camera_y // TILE) - 1)
            end_y = min(WORLD_H, int((self.camera_y + HEIGHT) // TILE) + 2)
            for ty in range(start_y, end_y):
                tile = self.world.get(tx, ty)
                sx, sy = self.world_to_screen(tx, ty)
                rect = pygame.Rect(sx, sy, TILE, TILE)
                if tile is None and ty >= self.world.surface[tx] + 1:
                    shade = (23, 27, 33) if (tx + ty) % 4 else (39, 43, 49)
                    pygame.draw.rect(self.screen, shade, rect)
                    pygame.draw.rect(self.screen, (49, 53, 59), rect, 1)
                    continue
                if not tile:
                    continue
                color = COLORS[tile]
                pygame.draw.rect(self.screen, color, rect)
                if tile == "grass":
                    pygame.draw.rect(self.screen, (105, 176, 70), (sx, sy, TILE, 6))
                elif tile == "dirt":
                    pygame.draw.rect(self.screen, (95, 63, 38), (sx + 7, sy + 9, 5, 5))
                elif tile == "stone":
                    pygame.draw.rect(self.screen, (145, 149, 151), (sx + 5, sy + 7, 7, 4))
                elif tile == "wood":
                    pygame.draw.line(self.screen, (92, 59, 34), (sx + 8, sy), (sx + 8, sy + TILE), 3)
                elif tile == "leaf":
                    pygame.draw.circle(self.screen, (76, 145, 67), (sx + 16, sy + 16), 7)
                elif tile in ORE_TILES:
                    for ox, oy in ((8, 9), (21, 21), (15, 13)):
                        pygame.draw.circle(self.screen, COLORS[tile], (sx + ox, sy + oy), 4)
                elif tile == "deepslate":
                    pygame.draw.line(self.screen, (87, 94, 103), (sx + 5, sy + 9), (sx + 25, sy + 7), 2)
                    pygame.draw.line(self.screen, (46, 52, 60), (sx + 8, sy + 23), (sx + 27, sy + 20), 2)
                elif tile == "water":
                    pygame.draw.line(self.screen, (121, 205, 235),
                                     (sx + 4, sy + 8), (sx + 14, sy + 8), 2)
                    pygame.draw.line(self.screen, (31, 102, 166),
                                     (sx + 18, sy + 25), (sx + 27, sy + 25), 2)
                elif tile == "bedrock":
                    pygame.draw.line(self.screen, (74, 77, 84), (sx + 3, sy + 7), (sx + 16, sy + 13), 3)
                    pygame.draw.line(self.screen, (23, 25, 30), (sx + 15, sy + 21), (sx + 29, sy + 28), 3)
                elif tile == "bed":
                    pygame.draw.rect(self.screen, (118, 59, 62), (sx + 2, sy + 17, 28, 12))
                    pygame.draw.rect(self.screen, (220, 202, 172), (sx + 4, sy + 11, 11, 9))
                    pygame.draw.rect(self.screen, (187, 80, 83), (sx + 15, sy + 12, 14, 14))
                    pygame.draw.line(self.screen, (92, 63, 47), (sx + 5, sy + 29),
                                     (sx + 5, sy + 32), 3)
                    pygame.draw.line(self.screen, (92, 63, 47), (sx + 27, sy + 29),
                                     (sx + 27, sy + 32), 3)
                pygame.draw.rect(self.screen, (0, 0, 0), rect, 1)

        self.draw_decorations()

        px = int(self.player.x - self.camera_x)
        py = int(self.player.y - self.camera_y)
        char = self.player.character
        pygame.draw.ellipse(self.screen, (60, 67, 55), (px - 17, py + 42, 34, 9))
        pygame.draw.rect(self.screen, (52, 65, 81), (px - 10, py + 38, 8, 9), border_radius=3)
        pygame.draw.rect(self.screen, (52, 65, 81), (px + 2, py + 38, 8, 9), border_radius=3)
        pygame.draw.rect(self.screen, char["color"], (px - 12, py + 14, 24, 27), border_radius=5)
        pygame.draw.rect(self.screen, tuple(max(0, c - 28) for c in char["color"]),
                         (px - 12, py + 35, 24, 6), border_radius=2)
        pygame.draw.rect(self.screen, (221, 178, 135),
                         (px + (10 if self.player.facing > 0 else -13), py + 20, 6, 14),
                         border_radius=3)
        pygame.draw.circle(self.screen, (221, 178, 135), (px, py + 10), 11)
        pygame.draw.arc(self.screen, (79, 53, 38), (px - 11, py, 22, 16), 0, math.pi, 4)
        eye_x = px + (4 if self.player.facing > 0 else -4)
        pygame.draw.circle(self.screen, (48, 53, 60), (eye_x, py + 10), 2)
        pygame.draw.rect(self.screen, (48, 53, 60), (px - 12, py + 45, 10, 4), border_radius=2)
        pygame.draw.rect(self.screen, (48, 53, 60), (px + 2, py + 45, 10, 4), border_radius=2)

        for slime in self.slimes:
            sx = int(slime.x - self.camera_x)
            sy = int(slime.y - self.camera_y)
            pygame.draw.ellipse(self.screen, (44, 104, 57), (sx - 15, sy + 15, 30, 7))
            pygame.draw.ellipse(self.screen, (73, 185, 97), (sx - 13, sy + 2, 26, 19))
            pygame.draw.ellipse(self.screen, (137, 230, 143), (sx - 8, sy + 5, 9, 5))
            pygame.draw.circle(self.screen, (35, 73, 46), (sx - 4, sy + 12), 2)
            pygame.draw.circle(self.screen, (35, 73, 46), (sx + 5, sy + 12), 2)
        for zombie in self.zombies:
            zx = int(zombie.x - self.camera_x)
            zy = int(zombie.y - self.camera_y)
            pygame.draw.ellipse(self.screen, (55, 62, 49), (zx - 14, zy + 42, 28, 8))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx - 9, zy + 2, 18, 19), border_radius=4)
            pygame.draw.rect(self.screen, (69, 106, 66), (zx - 11, zy + 19, 22, 18), border_radius=3)
            pygame.draw.rect(self.screen, (72, 131, 76), (zx - 16, zy + 20, 6, 16))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx + 10, zy + 20, 6, 16))
            pygame.draw.rect(self.screen, (57, 78, 60), (zx - 9, zy + 37, 7, 8))
            pygame.draw.rect(self.screen, (57, 78, 60), (zx + 2, zy + 37, 7, 8))
            pygame.draw.circle(self.screen, (192, 217, 171), (zx - 4, zy + 10), 2)
            pygame.draw.circle(self.screen, (192, 217, 171), (zx + 4, zy + 10), 2)

        self.draw_hud()
        if self.inventory_open:
            self.draw_inventory()

    def draw_decorations(self):
        start_x = max(0, int(self.camera_x // TILE) - 1)
        end_x = min(self.world.width, int((self.camera_x + WIDTH) // TILE) + 2)
        for tx in range(start_x, end_x):
            top = next((ty for ty in range(WORLD_H)
                        if self.world.get(tx, ty) in SOLID_TILES), None)
            if top is None or self.world.get(tx, top) != "grass":
                continue
            sx, sy = self.world_to_screen(tx, top)
            base_x, base_y = sx + TILE // 2, sy
            detail = (tx * 7919 + self.world.seed) % 17
            if detail < 5:
                pygame.draw.line(self.screen, (48, 113, 48), (base_x, base_y),
                                 (base_x - 2, base_y - 11), 2)
                petal = (238, 216, 111) if tx % 2 else (226, 130, 123)
                pygame.draw.circle(self.screen, petal, (base_x - 2, base_y - 12), 4)
                pygame.draw.circle(self.screen, (248, 231, 173), (base_x - 2, base_y - 12), 1)
            elif detail < 9:
                pygame.draw.ellipse(self.screen, (67, 151, 59), (sx + 3, sy - 7, 13, 8))
                pygame.draw.ellipse(self.screen, (83, 171, 69), (sx + 15, sy - 5, 14, 7))
            elif detail == 10:
                pygame.draw.ellipse(self.screen, (133, 115, 87), (sx + 6, sy - 5, 20, 7))
                pygame.draw.ellipse(self.screen, (162, 146, 111), (sx + 10, sy - 7, 11, 6))

    def item_icon(self, item, rect):
        if not item:
            return
        color = COLORS.get(item, (210, 210, 210))
        icon = pygame.Rect(rect.x + 13, rect.y + 10, 25, 25)
        pygame.draw.rect(self.screen, color, icon, border_radius=4)
        pygame.draw.rect(self.screen, tuple(max(0, c - 35) for c in color),
                         icon, 2, border_radius=4)
        glyph = item[:1].upper()
        label = self.small.render(glyph, True, (247, 247, 237))
        self.screen.blit(label, label.get_rect(center=icon.center))

    def draw_hotbar(self):
        slot_size, gap = 48, 6
        width = HOTBAR_SIZE * slot_size + (HOTBAR_SIZE - 1) * gap + 20
        x0 = (WIDTH - width) // 2 + 10
        y0 = HEIGHT - slot_size - 13
        pygame.draw.rect(self.screen, (27, 35, 40),
                         (x0 - 10, y0 - 7, width, slot_size + 14), border_radius=8)
        for index, item in enumerate(self.player.hotbar):
            rect = pygame.Rect(x0 + index * (slot_size + gap), y0, slot_size, slot_size)
            fill = (83, 123, 86) if index == self.player.selected_slot else (53, 61, 65)
            pygame.draw.rect(self.screen, fill, rect, border_radius=5)
            pygame.draw.rect(self.screen, (239, 226, 178) if index == self.player.selected_slot
                             else (116, 128, 124), rect, 2, border_radius=5)
            number = self.small.render(str(index + 1), True, (221, 226, 218))
            self.screen.blit(number, (rect.x + 3, rect.y + 2))
            self.item_icon(item, rect)
            if item and self.player.inventory.get(item, 0) > 1:
                count = self.small.render(str(self.player.inventory[item]), True, (255, 255, 255))
                self.screen.blit(count, (rect.right - count.get_width() - 3,
                                         rect.bottom - count.get_height() - 1))

    def draw_hud(self):
        panel = pygame.Rect(14, 14, 240, 66 if self.world.hunger else 48)
        pygame.draw.rect(self.screen, (30, 38, 44), panel, border_radius=8)
        pygame.draw.rect(self.screen, (225, 230, 224), panel, 2, border_radius=8)
        health = clamp(self.player.health / 100, 0, 1)
        pygame.draw.rect(self.screen, (70, 70, 70), (28, 27, 200, 12), border_radius=5)
        pygame.draw.rect(self.screen, (195, 70, 70), (28, 27, int(200 * health), 12), border_radius=5)
        self.screen.blit(self.small.render(f"Health {int(self.player.health)}", True,
                                           (245, 245, 245)), (28, 42))
        if self.world.hunger:
            hunger = clamp(self.player.hunger / 100, 0, 1)
            pygame.draw.rect(self.screen, (70, 70, 70), (28, 60, 200, 9), border_radius=5)
            pygame.draw.rect(self.screen, (220, 166, 62),
                             (28, 60, int(200 * hunger), 9), border_radius=5)
        self.draw_hotbar()
        selected_name = self.player.selected.replace("_", " ").title() if self.player.selected else "Empty slot"
        selected_label = self.small.render(selected_name, True, (248, 241, 216))
        self.screen.blit(selected_label, selected_label.get_rect(
            center=(WIDTH // 2, HEIGHT - 78)))
        if self.message_timer > 0:
            label = self.font.render(self.message, True, (245, 247, 238))
            box = label.get_rect(center=(WIDTH // 2, 42))
            pygame.draw.rect(self.screen, (30, 38, 44), box.inflate(24, 14), border_radius=8)
            self.screen.blit(label, box)

    def draw_inventory(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((7, 12, 15, 205))
        self.screen.blit(shade, (0, 0))
        panel = pygame.Rect(74, 33, 812, 466)
        pygame.draw.rect(self.screen, (42, 52, 54), panel, border_radius=14)
        pygame.draw.rect(self.screen, (185, 183, 142), panel, 3, border_radius=14)
        title = self.font.render("YOUR PACK", True, (241, 220, 164))
        self.screen.blit(title, (100, 55))
        hint = self.small.render("Click an item to put it in the selected hotbar slot • I/Esc to close",
                                 True, (210, 218, 207))
        self.screen.blit(hint, (100, 83))

        self.screen.blit(self.small.render("INVENTORY", True, (219, 228, 213)), (100, 119))
        slot_size, gap, columns = 55, 8, 5
        for index, item in enumerate(ITEMS):
            x = 100 + (index % columns) * (slot_size + gap)
            y = 145 + (index // columns) * (slot_size + gap)
            rect = pygame.Rect(x, y, slot_size, slot_size)
            pygame.draw.rect(self.screen, (57, 68, 68), rect, border_radius=5)
            pygame.draw.rect(self.screen, (123, 137, 125), rect, 2, border_radius=5)
            count = self.player.inventory.get(item, 0)
            if count:
                self.item_icon(item, rect)
                count_label = self.small.render(str(count), True, (255, 255, 255))
                self.screen.blit(count_label, (rect.right - count_label.get_width() - 3,
                                               rect.bottom - count_label.get_height() - 1))
            if rect.collidepoint(pygame.mouse.get_pos()):
                self.draw_tooltip(item.replace("_", " ").title(), pygame.mouse.get_pos())

        pygame.draw.line(self.screen, (112, 124, 112), (490, 116), (490, 475), 2)
        self.screen.blit(self.small.render("CRAFTING", True, (219, 228, 213)), (515, 119))
        has_workbench = self.player.inventory["workbench"] > 0
        for index, (name, output, costs, amount) in enumerate(RECIPES):
            rect = pygame.Rect(515, 145 + index * 52, 340, 44)
            can_make = all(self.player.inventory[item] >= count for item, count in costs.items())
            if output not in ("planks", "stick", "workbench", "bed") and not has_workbench:
                can_make = False
            color = (72, 111, 77) if can_make else (54, 61, 61)
            pygame.draw.rect(self.screen, color, rect, border_radius=6)
            pygame.draw.rect(self.screen, (121, 139, 119), rect, 1, border_radius=6)
            self.item_icon(output, pygame.Rect(rect.x + 2, rect.y + 2, 40, 40))
            text = self.small.render(f"{name}  ({self.recipe_costs(costs)})",
                                     True, (244, 241, 221) if can_make else (154, 163, 153))
            self.screen.blit(text, (rect.x + 49, rect.y + 13))
            if rect.collidepoint(pygame.mouse.get_pos()):
                self.draw_tooltip(f"{name}: {self.recipe_costs(costs)}", pygame.mouse.get_pos())
        if not has_workbench:
            note = self.small.render("Craft a workbench to unlock tool recipes.",
                                     True, (224, 206, 145))
            self.screen.blit(note, (515, 465))

    def draw_pause(self):
        self.draw_world()
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((9, 16, 18, 185))
        self.screen.blit(shade, (0, 0))
        panel = pygame.Rect(WIDTH // 2 - 220, 65, 440, 405)
        pygame.draw.rect(self.screen, (35, 47, 46), panel, border_radius=18)
        pygame.draw.rect(self.screen, (194, 179, 130), panel, 3, border_radius=18)
        for i in range(5):
            x = panel.left + 28 + i * 92
            pygame.draw.rect(self.screen, (79, 131, 73), (x, 118, 24, 22))
            pygame.draw.rect(self.screen, (115, 77, 51), (x + 8, 140, 8, 15))
        title = self.title_font.render("PAUSED", True, (232, 210, 145))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 105)))
        for button in self.buttons:
            button.draw(self.screen, self.font)
        self.screen.blit(self.small.render("ESC to resume", True, (207, 220, 207)),
                         (WIDTH // 2 - 50, 430))

    def recipe_costs(self, costs):
        return " + ".join(f"{count} {item.replace('_', ' ')}" for item, count in costs.items())

    def draw_tooltip(self, text, pos):
        label = self.small.render(text, True, (255, 250, 225))
        rect = label.get_rect(topleft=(min(pos[0] + 12, WIDTH - label.get_width() - 16),
                                       min(pos[1] + 12, HEIGHT - label.get_height() - 14)))
        pygame.draw.rect(self.screen, (24, 29, 30), rect.inflate(12, 8), border_radius=4)
        pygame.draw.rect(self.screen, (207, 198, 155), rect.inflate(12, 8), 1, border_radius=4)
        self.screen.blit(label, rect)

    def craft(self, recipe_index):
        name, output, costs, amount = RECIPES[recipe_index]
        if output not in ("planks", "stick", "workbench", "bed") and not self.player.inventory["workbench"]:
            self.message = "Craft a workbench first"
            self.message_timer = 2
            return
        if not all(self.player.inventory[item] >= count for item, count in costs.items()):
            self.message = "Not enough materials"
            self.message_timer = 2
            return
        for item, count in costs.items():
            self.player.inventory[item] -= count
        self.player.inventory[output] += amount
        self.assign_hotbar(output)
        self.message = f"Crafted {name}"
        self.message_timer = 2

    def assign_hotbar(self, item):
        if item not in self.player.hotbar:
            for index, existing in enumerate(self.player.hotbar):
                if not existing:
                    self.player.hotbar[index] = item
                    if index == self.player.selected_slot:
                        self.player.selected = item
                    break

    def mine_or_place(self, world_mouse, place):
        tx = int(world_mouse[0] // TILE)
        ty = int(world_mouse[1] // TILE)
        if not (0 <= tx < self.world.width and 0 <= ty < WORLD_H):
            return
        distance = math.hypot(tx * TILE + 16 - self.player.x, ty * TILE + 16 - self.player.y)
        if distance > 160:
            self.message = "Too far away"
            self.message_timer = 1.5
            return
        if place:
            tile = self.player.selected
            placeable = {"dirt", "stone", "deepslate", "wood", "leaf", "sand",
                         "planks", "workbench", "torch", "bed"}
            if (tile in placeable and self.player.inventory[tile] > 0
                    and not self.world.get(tx, ty)):
                target = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
                if not target.colliderect(self.player.rect()):
                    self.world.set(tx, ty, tile)
                    self.player.inventory[tile] -= 1
        else:
            tile = self.world.get(tx, ty)
            if tile and tile not in ("bedrock", "water"):
                if tile == "bed" and self.world.spawn == [tx, ty]:
                    self.world.spawn = None
                self.world.set(tx, ty, None)
                drop = "dirt" if tile == "grass" else tile
                if drop in self.player.inventory:
                    self.player.inventory[drop] += 1
                    self.assign_hotbar(drop)
                    self.message = f"+1 {drop.replace('_', ' ')}"
                    self.message_timer = 1.2
                if tile == "leaf" and random.random() < 0.06:
                    self.player.inventory["apple"] += 1
                    self.assign_hotbar("apple")

    def attack(self):
        if self.player.attack_cooldown > 0:
            return
        self.player.attack_cooldown = 0.35
        for enemies, loot in ((self.slimes, "slime"), (self.zombies, "rotten_flesh")):
            for enemy in list(enemies):
                dx = enemy.x - self.player.x
                if abs(dx) <= 68 and (dx == 0 or dx * self.player.facing > 0):
                    enemy.health -= 1
                    if enemy.health <= 0:
                        enemies.remove(enemy)
                        self.player.inventory[loot] += 1
                        self.assign_hotbar(loot)
                        self.message = f"+1 {loot.replace('_', ' ')}"
                        self.message_timer = 1.5
                    else:
                        self.message = "Monster hit!"
                        self.message_timer = 0.8
                    return

    def handle_inventory_click(self, pos):
        slot_size, gap, columns = 55, 8, 5
        for index, item in enumerate(ITEMS):
            rect = pygame.Rect(100 + (index % columns) * (slot_size + gap),
                               145 + (index // columns) * (slot_size + gap),
                               slot_size, slot_size)
            if rect.collidepoint(pos):
                if self.player.inventory.get(item, 0) > 0:
                    self.player.hotbar[self.player.selected_slot] = item
                    self.player.selected = item
                else:
                    self.message = f"{item.replace('_', ' ').title()} (0)"
                    self.message_timer = 1.5
                return
        for index, (_, _, _, _) in enumerate(RECIPES):
            rect = pygame.Rect(515, 145 + index * 52, 340, 44)
            if rect.collidepoint(pos):
                self.craft(index)
                return

    def handle_playing_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.inventory_open = False
                self.state = "paused"
                self.setup_buttons()
            elif event.key == pygame.K_i:
                self.inventory_open = not self.inventory_open
            elif self.inventory_open:
                return
            elif event.key == pygame.K_q:
                self.look_offset = -300
                if event.mod & pygame.KMOD_SHIFT:
                    self.look_offset = 0
            elif event.key == pygame.K_e:
                self.look_offset = 300
                if event.mod & pygame.KMOD_SHIFT:
                    self.look_offset = 0
            elif event.key == pygame.K_F5:
                self.world.save(self.player)
                self.message = "World saved"
                self.message_timer = 2
            elif event.key == pygame.K_f:
                self.attack()
            elif event.key == pygame.K_r and self.player.inventory["apple"]:
                self.player.inventory["apple"] -= 1
                self.player.hunger = min(100, self.player.hunger + 30)
                self.message = "You ate an apple"
                self.message_timer = 1.5
            elif pygame.K_1 <= event.key <= pygame.K_9:
                self.player.selected_slot = event.key - pygame.K_1
                self.player.selected = self.player.hotbar[self.player.selected_slot] or None
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if self.inventory_open:
                self.handle_inventory_click((mx, my))
            else:
                slot_size, gap = 48, 6
                x0 = (WIDTH - (HOTBAR_SIZE * slot_size + (HOTBAR_SIZE - 1) * gap + 20)) // 2 + 10
                y0 = HEIGHT - slot_size - 13
                for index in range(HOTBAR_SIZE):
                    rect = pygame.Rect(x0 + index * (slot_size + gap), y0, slot_size, slot_size)
                    if rect.collidepoint((mx, my)):
                        self.player.selected_slot = index
                        self.player.selected = self.player.hotbar[index] or None
                        return
                world_mouse = (mx + self.camera_x, my + self.camera_y)
                tx, ty = int(world_mouse[0] // TILE), int(world_mouse[1] // TILE)
                bed_distance = math.hypot(tx * TILE + 16 - self.player.x,
                                          ty * TILE + 16 - self.player.y)
                if event.button == 1 and self.world.get(tx, ty) == "bed" and bed_distance <= 160:
                    self.world.spawn = [tx, ty]
                    self.message = "Spawn point set at this bed"
                    self.message_timer = 2
                elif event.button == 1 and any(
                    slime.rect().inflate(34, 30).collidepoint(world_mouse) for slime in self.slimes
                ):
                    self.attack()
                elif event.button == 1 and any(
                    zombie.rect().inflate(34, 30).collidepoint(world_mouse) for zombie in self.zombies
                ):
                    self.attack()
                else:
                    self.mine_or_place(world_mouse, event.button == 3)

    def run(self):
        self.setup_buttons()
        while True:
            dt = min(self.clock.tick(60) / 1000, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.KEYDOWN and self.state == "create":
                    self.handle_create_key(event)
                elif event.type == pygame.KEYDOWN and self.state == "edit_world":
                    if event.key == pygame.K_ESCAPE:
                        self.state = "load"
                        self.setup_buttons()
                    elif event.key == pygame.K_BACKSPACE:
                        self.edit_name = self.edit_name[:-1]
                    elif event.key == pygame.K_RETURN:
                        self.save_world_edits()
                    elif event.unicode.isprintable() and len(self.edit_name) < 24:
                        self.edit_name += event.unicode
                elif event.type == pygame.KEYDOWN and self.state == "playing":
                    self.handle_playing_event(event)
                elif event.type == pygame.KEYDOWN and self.state == "paused":
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                        self.state = "playing"
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.state == "playing":
                        self.handle_playing_event(event)
                    elif self.state == "create":
                        self.handle_create_click(event)
                    else:
                        self.handle_click(event.pos)

            if self.state == "playing":
                keys = pygame.key.get_pressed()
                if not self.inventory_open:
                    self.player.update(self.world, keys, dt, self.world_name)
                self.player.attack_cooldown = max(0, self.player.attack_cooldown - dt)
                if not self.inventory_open:
                    for slime in self.slimes:
                        slime.update(self.world, self.player, dt)
                    for zombie in self.zombies:
                        zombie.update(self.world, self.player, dt)
                self.world_tick += dt
                if self.world.hunger and not self.inventory_open:
                    rate = {"Peaceful": 0.5, "Normal": 1.2, "Hard": 2.0}[self.difficulty]
                    self.player.hunger = max(0, self.player.hunger - rate * dt)
                    if self.player.hunger == 0:
                        self.player.health = max(0, self.player.health - 4 * dt)

                self.save_timer += dt
                if self.save_timer >= 30:
                    self.world.save(self.player)
                    self.save_timer = 0
                self.message_timer = max(0, self.message_timer - dt)
                if self.player.x >= (self.world.width - 100) * TILE:
                    old_width = self.world.width
                    self.world.extend_to(old_width + 300)
                    if self.difficulty != "Peaceful":
                        rng = random.Random(self.world.seed + old_width)
                        for _ in range(3):
                            tx = rng.randrange(old_width + 12, self.world.width - 12)
                            ground_y = next((y for y in range(WORLD_H)
                                             if self.world.get(tx, y) == "grass"), 24)
                            if self.difficulty == "Normal":
                                self.slimes.append(Slime(tx * TILE + 16,
                                                         ground_y * TILE - 22,
                                                         self.difficulty))
                            else:
                                self.zombies.append(Zombie(tx * TILE + 16,
                                                           ground_y * TILE - 46))
                target_camera_x = self.player.x - WIDTH // 2 + self.look_offset
                self.camera_x += (target_camera_x - self.camera_x) * min(1, dt * 6)
                self.camera_x = clamp(self.camera_x, 0, self.world.width * TILE - WIDTH)
                target_camera_y = self.player.y - HEIGHT * 0.58
                self.camera_y += (target_camera_y - self.camera_y) * min(1, dt * 6)
                self.camera_y = clamp(self.camera_y, 0, WORLD_H * TILE - HEIGHT)
                self.draw_world()

                if self.player.health <= 0:
                    spawn = self.world.spawn or self.world.default_spawn
                    if spawn:
                        self.player.x = spawn[0] * TILE + TILE // 2
                        self.player.y = spawn[1] * TILE - self.player.h
                    else:
                        self.player.x = TILE * 10
                        self.player.y = 100
                    self.player.health = 60
                    self.player.vx = self.player.vy = 0
                    self.camera_x = clamp(self.player.x - WIDTH // 2, 0,
                                          self.world.width * TILE - WIDTH)
                    self.camera_y = clamp(self.player.y - HEIGHT * 0.58, 0,
                                          WORLD_H * TILE - HEIGHT)
                    self.message = "You woke up at your spawn point"
                    self.message_timer = 3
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
                elif self.state == "paused":
                    self.draw_pause()

            pygame.display.flip()


if __name__ == "__main__":
    Game().run()
