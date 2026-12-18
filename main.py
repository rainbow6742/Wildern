import json
import math
import os
import random
import sys
from pathlib import Path

import pygame


WIDTH, HEIGHT = 960, 540
TILE = 32
WORLD_W, WORLD_H = 160, 50
if getattr(sys, "frozen", False):
    SAVE_DIR = Path(os.environ.get("APPDATA", Path.home())) / "Wildern" / "worlds"
else:
    SAVE_DIR = Path(__file__).resolve().parent / "worlds"

SKY = (112, 183, 224)
COLORS = {
    "grass": (82, 143, 55),
    "dirt": (125, 83, 48),
    "stone": (118, 122, 127),
    "wood": (142, 96, 52),
    "leaf": (54, 125, 53),
    "sand": (211, 190, 119),
}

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
        self.tiles = [[0 for _ in range(WORLD_H)] for _ in range(WORLD_W)]
        self.generate()

    def generate(self):
        rng = random.Random(self.seed)
        surface = []
        h = WORLD_H - 17
        for x in range(WORLD_W):
            h += rng.choice([-1, 0, 0, 0, 1])
            h = clamp(h, 24, 34)
            surface.append(h)

        for x, top in enumerate(surface):
            biome = "sand" if (x + self.seed) % 47 == 0 else "land"
            for y in range(WORLD_H):
                if y == top:
                    self.tiles[x][y] = "sand" if biome == "sand" else "grass"
                elif y > top:
                    if biome == "sand" and y < top + 4:
                        self.tiles[x][y] = "sand"
                    elif y < top + 5:
                        self.tiles[x][y] = "dirt"
                    else:
                        self.tiles[x][y] = "stone"

        for x in range(8, WORLD_W - 8, 7):
            if rng.random() < 0.42:
                top = next((y for y in range(WORLD_H) if self.tiles[x][y]), WORLD_H - 1)
                trunk_y = top - 1
                for y in range(trunk_y - 3, trunk_y + 1):
                    if 0 <= y < WORLD_H:
                        self.tiles[x][y] = "wood"
                for oy in (-5, -4, -3):
                    for ox in (-2, -1, 0, 1, 2):
                        tx, ty = x + ox, trunk_y + oy
                        if 0 <= tx < WORLD_W and 0 <= ty < WORLD_H:
                            if abs(ox) + abs(oy) < 6:
                                self.tiles[tx][ty] = "leaf"

    def get(self, tx, ty):
        if 0 <= tx < WORLD_W and 0 <= ty < WORLD_H:
            return self.tiles[tx][ty]
        return "stone" if ty >= WORLD_H else None

    def set(self, tx, ty, tile):
        if 0 <= tx < WORLD_W and 0 <= ty < WORLD_H:
            self.tiles[tx][ty] = tile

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
            "tiles": self.tiles,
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
            }
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path):
        data = json.loads(path.read_text(encoding="utf-8"))
        world = cls(data["name"], data["difficulty"], data["hunger"], data["seed"])
        world.tiles = data["tiles"]
        world.player_data = data.get("player")
        return world


class Player:
    def __init__(self, world, character):
        self.character = character
        self.x = WORLD_W * TILE // 2
        surface_y = next(
            (y * TILE for y in range(WORLD_H) if world.get(WORLD_W // 2, y)),
            HEIGHT - 100,
        )
        self.y = max(40, surface_y - 64)
        self.w, self.h = 24, 48
        self.vx = 0
        self.vy = 0
        self.on_ground = False
        self.facing = 1
        self.health = 100
        self.hunger = 100
        self.inventory = {"dirt": 8, "stone": 4, "wood": 2, "leaf": 0, "sand": 0}
        self.selected = "dirt"

    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y), self.w, self.h)

    def collides(self, world):
        rect = self.rect()
        for ty in range(max(0, rect.top // TILE), min(WORLD_H, (rect.bottom - 1) // TILE + 1)):
            for tx in range(max(0, rect.left // TILE), min(WORLD_W, (rect.right - 1) // TILE + 1)):
                if world.get(tx, ty):
                    if rect.colliderect(pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)):
                        return True
        return False

    def update(self, world, keys, dt, world_name):
        left = keys[pygame.K_a] or keys[pygame.K_LEFT]
        right = keys[pygame.K_d] or keys[pygame.K_RIGHT]
        move = (1 if right else 0) - (1 if left else 0)
        if move:
            self.facing = move
        self.vx = move * 210 * self.character["speed"]
        if (keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE]) and self.on_ground:
            self.vy = -430

        self.x += self.vx * dt
        if self.collides(world):
            self.x -= self.vx * dt
            self.vx = 0

        self.vy = min(700, self.vy + 1100 * dt)
        self.y += self.vy * dt
        if self.collides(world):
            self.y -= self.vy * dt
            if self.vy > 0:
                self.on_ground = True
            self.vy = 0
        else:
            self.on_ground = False

        self.x = clamp(self.x, self.w / 2, WORLD_W * TILE - self.w / 2)
        if self.y > WORLD_H * TILE:
            self.health -= 25
            self.y = 100
            self.vy = 0

        difficulty_damage = {"Peaceful": 0, "Normal": 1, "Hard": 3}[world_name]
        if world_name != "Peaceful":
            self.health -= difficulty_damage * dt * 0.15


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
        self.difficulty = "Normal"
        self.hunger = True
        self.character_index = 0
        self.camera_x = 0
        self.save_timer = 0
        self.message = ""
        self.message_timer = 0
        self.look_offset = 0
        self.camera_y = 0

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
                Button((90, 275, 170, 44), "Hunger On", "hunger_on", self.hunger),
                Button((270, 275, 170, 44), "Hunger Off", "hunger_off", not self.hunger),
                Button((650, 155, 220, 44), "Character: Ranger", "char0", self.character_index == 0),
                Button((650, 205, 220, 44), "Character: Explorer", "char1", self.character_index == 1),
                Button((650, 255, 220, 44), "Character: Gardener", "char2", self.character_index == 2),
                Button((cx - 190, 420, 180, 52), "Create", "start"),
                Button((cx + 10, 420, 180, 52), "Back", "back"),
            ]
        elif self.state == "load":
            worlds = self.world_files()
            self.buttons = []
            for i, path in enumerate(worlds[:8]):
                self.buttons.append(Button((cx - 230, 145 + i * 42, 460, 34), path.stem, str(path)))
            self.buttons.append(Button((cx - 90, 490, 180, 38), "Back", "back"))

    def world_files(self):
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        return sorted(SAVE_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)

    def start_world(self, loaded=None):
        if loaded:
            self.world = loaded
            self.world_name = loaded.difficulty
            self.difficulty = loaded.difficulty
            self.hunger = loaded.hunger
        else:
            name = self.world_name.strip() or "New Wildern"
            self.world = World(name, self.difficulty, self.hunger)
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
                                  WORLD_W * TILE - self.player.w / 2)
            self.player.y = saved_player.get("y", self.player.y)
            self.player.health = saved_player.get("health", 100)
            self.player.hunger = saved_player.get("hunger", 100)
            self.player.inventory.update(saved_player.get("inventory", {}))
            if saved_player.get("selected") in self.player.inventory:
                self.player.selected = saved_player["selected"]
        self.state = "playing"
        self.camera_x = clamp(self.player.x - WIDTH // 2, 0, WORLD_W * TILE - WIDTH)
        self.camera_y = clamp(self.player.y - HEIGHT * 0.58, 0, WORLD_H * TILE - HEIGHT)
        self.look_offset = 0
        self.message = f"Welcome to {self.world.name}"
        self.message_timer = 4

    def handle_click(self, pos):
        for button in self.buttons:
            if button.hit(pos):
                action = button.action
                if action == "create":
                    self.world_name = ""
                    self.state = "create"
                elif action == "load":
                    self.state = "load"
                elif action == "quit":
                    pygame.quit()
                    sys.exit()
                elif action == "back":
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
                elif action.endswith(".json"):
                    try:
                        loaded = World.load(Path(action))
                        self.character_index = 0
                        self.start_world(loaded)
                    except Exception as exc:
                        self.message = f"Could not load world: {exc}"
                        self.message_timer = 5
                self.setup_buttons()
                return

    def draw_menu(self):
        self.screen.fill((52, 75, 94))
        title = self.title_font.render("WILDERN", True, (238, 241, 232))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))
        for button in self.buttons:
            button.draw(self.screen, self.font)

    def draw_create(self):
        self.screen.fill((55, 82, 91))
        title = self.font.render("Create a new world", True, (245, 247, 240))
        self.screen.blit(title, (90, 55))
        pygame.draw.rect(self.screen, (34, 42, 48), (90, 95, 530, 44), border_radius=8)
        name_text = self.world_name or "New Wildern"
        name_label = self.font.render(name_text, True, (245, 247, 240))
        self.screen.blit(name_label, (105, 105))

        self.screen.blit(self.font.render("Difficulty", True, (220, 228, 220)), (90, 125))
        self.screen.blit(self.font.render("Hunger", True, (220, 228, 220)), (90, 245))
        self.screen.blit(self.font.render("Character", True, (220, 228, 220)), (650, 125))
        for button in self.buttons:
            button.draw(self.screen, self.small)

        mouse_x, mouse_y = pygame.mouse.get_pos()
        preview = pygame.Rect(650, 315, 220, 70)
        pygame.draw.rect(self.screen, (36, 44, 52), preview, border_radius=8)
        char = CHARACTERS[self.character_index]
        pygame.draw.circle(self.screen, char["color"], (690, 350), 18)
        pygame.draw.rect(self.screen, char["color"], (702, 350, 12, 25))

    def draw_load(self):
        self.screen.fill((55, 82, 91))
        title = self.font.render("Load a world", True, (245, 247, 240))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 90)))
        if not self.world_files():
            empty = self.small.render("No saved worlds yet", True, (210, 218, 210))
            self.screen.blit(empty, empty.get_rect(center=(WIDTH // 2, 180)))
        for button in self.buttons:
            button.draw(self.screen, self.small)

    def world_to_screen(self, tx, ty):
        return int(tx * TILE - self.camera_x), int(ty * TILE - self.camera_y)

    def draw_world(self):
        self.screen.fill(SKY)
        for cloud_x in range(int(self.camera_x * 0.35) // 240 - 1,
                             int((self.camera_x * 0.35 + WIDTH) // 240) + 2):
            x = cloud_x * 240 - int(self.camera_x * 0.35)
            y = 55 + (cloud_x * 37 % 100)
            pygame.draw.ellipse(self.screen, (237, 246, 246), (x, y, 72, 22))
            pygame.draw.ellipse(self.screen, (237, 246, 246), (x + 16, y - 11, 34, 30))

        for tx in range(max(0, int(self.camera_x // TILE) - 1),
                        min(WORLD_W, int((self.camera_x + WIDTH) // TILE) + 2)):
            start_y = max(0, int(self.camera_y // TILE) - 1)
            end_y = min(WORLD_H, int((self.camera_y + HEIGHT) // TILE) + 2)
            for ty in range(start_y, end_y):
                tile = self.world.get(tx, ty)
                if not tile:
                    continue
                sx, sy = self.world_to_screen(tx, ty)
                rect = pygame.Rect(sx, sy, TILE, TILE)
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
                pygame.draw.rect(self.screen, (0, 0, 0), rect, 1)

        self.draw_decorations()

        px = int(self.player.x - self.camera_x)
        py = int(self.player.y - self.camera_y)
        char = self.player.character
        pygame.draw.rect(self.screen, char["color"], (px - 12, py + 14, 24, 34), border_radius=5)
        pygame.draw.circle(self.screen, (221, 178, 135), (px, py + 10), 11)
        pygame.draw.rect(self.screen, (48, 53, 60),
                         (px - 13 if self.player.facing > 0 else px + 2, py + 46, 11, 6))

        self.draw_hud()

    def draw_decorations(self):
        start_x = max(0, int(self.camera_x // TILE) - 1)
        end_x = min(WORLD_W, int((self.camera_x + WIDTH) // TILE) + 2)
        for tx in range(start_x, end_x):
            top = next((ty for ty in range(WORLD_H) if self.world.get(tx, ty)), None)
            if top is None or self.world.get(tx, top) != "grass":
                continue
            if (tx * 7919 + self.world.seed) % 11 not in (0, 1):
                continue
            sx, sy = self.world_to_screen(tx, top)
            base_x, base_y = sx + TILE // 2, sy
            pygame.draw.line(self.screen, (48, 113, 48),
                             (base_x, base_y), (base_x, base_y - 10), 2)
            petal = (238, 216, 111) if tx % 2 else (226, 130, 123)
            pygame.draw.circle(self.screen, petal, (base_x, base_y - 11), 4)
            pygame.draw.circle(self.screen, (248, 231, 173), (base_x, base_y - 11), 1)

    def draw_hud(self):
        panel = pygame.Rect(14, 14, 260, 76)
        pygame.draw.rect(self.screen, (30, 38, 44), panel, border_radius=8)
        pygame.draw.rect(self.screen, (225, 230, 224), panel, 2, border_radius=8)
        health = clamp(self.player.health / 100, 0, 1)
        pygame.draw.rect(self.screen, (70, 70, 70), (28, 28, 200, 12), border_radius=5)
        pygame.draw.rect(self.screen, (195, 70, 70), (28, 28, int(200 * health), 12), border_radius=5)
        self.screen.blit(self.small.render(f"Health {int(self.player.health)}", True, (245, 245, 245)), (28, 43))

        if self.world.hunger:
            hunger = clamp(self.player.hunger / 100, 0, 1)
            pygame.draw.rect(self.screen, (70, 70, 70), (28, 64, 200, 9), border_radius=5)
            pygame.draw.rect(self.screen, (220, 166, 62), (28, 64, int(200 * hunger), 9), border_radius=5)

        hotbar = pygame.Rect(14, HEIGHT - 58, 560, 44)
        pygame.draw.rect(self.screen, (30, 38, 44), hotbar, border_radius=7)
        x = 20
        for tile in ("dirt", "stone", "wood", "leaf", "sand"):
            rect = pygame.Rect(x, HEIGHT - 52, 96, 32)
            selected = tile == self.player.selected
            pygame.draw.rect(self.screen, (75, 120, 90) if selected else (70, 74, 78),
                             rect, border_radius=5)
            pygame.draw.rect(self.screen, (235, 238, 232), rect, 2, border_radius=5)
            label = self.small.render(f"{tile} {self.player.inventory[tile]}", True, (245, 245, 245))
            self.screen.blit(label, label.get_rect(center=rect.center))
            x += 108

        if self.message_timer > 0:
            label = self.font.render(self.message, True, (245, 247, 238))
            box = label.get_rect(center=(WIDTH // 2, 40))
            pygame.draw.rect(self.screen, (30, 38, 44),
                             box.inflate(24, 14), border_radius=8)
            self.screen.blit(label, box)

    def mine_or_place(self, world_mouse, place):
        tx = int(world_mouse[0] // TILE)
        ty = int(world_mouse[1] // TILE)
        if not (0 <= tx < WORLD_W and 0 <= ty < WORLD_H):
            return
        distance = math.hypot(tx * TILE + 16 - self.player.x, ty * TILE + 16 - self.player.y)
        if distance > 160:
            self.message = "Too far away"
            self.message_timer = 1.5
            return
        if place:
            tile = self.player.selected
            if self.player.inventory[tile] > 0 and not self.world.get(tx, ty):
                target = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
                if not target.colliderect(self.player.rect()):
                    self.world.set(tx, ty, tile)
                    self.player.inventory[tile] -= 1
        else:
            tile = self.world.get(tx, ty)
            if tile:
                drops = {
                    "grass": "dirt",
                    "dirt": "dirt",
                    "stone": "stone",
                    "wood": "wood",
                    "leaf": "leaf",
                    "sand": "sand",
                }
                drop = drops.get(tile)
                self.world.set(tx, ty, None)
                if drop:
                    self.player.inventory[drop] += 1
                    self.message = f"+1 {drop}"
                    self.message_timer = 1.2

    def handle_playing_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.world.save(self.player)
                self.state = "menu"
                self.setup_buttons()
            if event.key == pygame.K_q:
                self.look_offset = -220
            if event.key == pygame.K_e:
                self.look_offset = 220
            if event.key in (pygame.K_q, pygame.K_e) and event.mod & pygame.KMOD_SHIFT:
                self.look_offset = 0
            if event.key == pygame.K_F5:
                self.world.save(self.player)
                self.message = "World saved"
                self.message_timer = 2
            if pygame.K_1 <= event.key <= pygame.K_5:
                choices = ("dirt", "stone", "wood", "leaf", "sand")
                self.player.selected = choices[event.key - pygame.K_1]
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            if my >= HEIGHT - 58:
                choices = ("dirt", "stone", "wood", "leaf", "sand")
                index = (mx - 20) // 108
                if 0 <= index < len(choices):
                    self.player.selected = choices[index]
            else:
                world_mouse = (mx + self.camera_x, my + self.camera_y)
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
                    if event.key == pygame.K_BACKSPACE:
                        self.world_name = self.world_name[:-1]
                    elif event.key == pygame.K_RETURN:
                        self.start_world()
                    elif event.unicode.isprintable() and len(self.world_name) < 24:
                        self.world_name += event.unicode
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.state == "playing":
                        self.handle_playing_event(event)
                    else:
                        self.handle_click(event.pos)

            if self.state == "playing":
                keys = pygame.key.get_pressed()
                self.player.update(self.world, keys, dt, self.world_name)
                if self.world.hunger:
                    rate = {"Peaceful": 0.5, "Normal": 1.2, "Hard": 2.0}[self.difficulty]
                    self.player.hunger = max(0, self.player.hunger - rate * dt)
                    if self.player.hunger == 0:
                        self.player.health = max(0, self.player.health - 4 * dt)

                self.save_timer += dt
                if self.save_timer >= 30:
                    self.world.save(self.player)
                    self.save_timer = 0
                self.message_timer = max(0, self.message_timer - dt)
                target_camera_x = self.player.x - WIDTH // 2 + self.look_offset
                self.camera_x += (target_camera_x - self.camera_x) * min(1, dt * 6)
                self.camera_x = clamp(self.camera_x, 0, WORLD_W * TILE - WIDTH)
                target_camera_y = self.player.y - HEIGHT * 0.58
                self.camera_y += (target_camera_y - self.camera_y) * min(1, dt * 6)
                self.camera_y = clamp(self.camera_y, 0, WORLD_H * TILE - HEIGHT)
                self.draw_world()

                if self.player.health <= 0:
                    self.state = "menu"
                    self.setup_buttons()
                    self.message = ""
            else:
                if self.state == "menu":
                    self.draw_menu()
                elif self.state == "create":
                    self.draw_create()
                elif self.state == "load":
                    self.draw_load()

            pygame.display.flip()


if __name__ == "__main__":
    Game().run()
