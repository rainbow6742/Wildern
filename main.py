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
# Music files live in assets/. A PyInstaller --onefile exe unpacks them to sys._MEIPASS
# (build with --add-data "assets;assets"); an assets folder next to the exe works too.
ASSET_DIRS = [Path(d) / "assets" for d in (
    getattr(sys, "_MEIPASS", None),
    Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else None,
    Path(__file__).resolve().parent) if d]
PLAINS_MUSIC = {"day": "Endless_Plains.mp3", "night": "Wildern_night.mp3",
                "rain": "Serene_Rainfall.mp3", "thunderstorm": "Ominous_Depths.mp3",
                "cave": "Echoing_Depths.mp3", "menu": "Wildern_menu.mp3",
                "worlds": "Soft_Horizon.mp3", "settings": "Settings_Menu.mp3"}
WORLD_SCREENS = ("create", "load", "edit_world", "confirm_delete")  # these play the "worlds" song
MUSIC_FADE_SPEED = 0.5  # max volume change per second (dusk and dawn are slower: 8 s)

SKY = (112, 183, 224)
WEATHER_SKY = {"rain": (128, 136, 146), "thunderstorm": (84, 90, 99)}
COLORS = {
    "grass": (82, 143, 55),
    "snow": (226, 236, 244),
    "ice": (150, 205, 235),
    "dirt": (125, 83, 48),
    "stone": (118, 122, 127),
    "deepslate": (65, 72, 81),
    "wood": (142, 96, 52),
    "leaf": (54, 125, 53),
    "sand": (211, 190, 119),
    "water": (47, 137, 199),
    "flowing_water": (62, 158, 218),
    "lava": (226, 91, 29),
    "flowing_lava": (255, 126, 35),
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
    "stone_pickaxe": (133, 139, 143),
    "iron_pickaxe": (192, 201, 202),
    "wood_armor": (160, 112, 70),
    "stone_armor": (132, 139, 144),
    "iron_armor": (190, 196, 198),
    "diamond_armor": (88, 213, 203),
    "bed": (172, 75, 79),
    "rotten_flesh": (139, 107, 76),
    "fish": (218, 147, 78),
    "squid": (116, 113, 190),
    "larom": (212, 81, 49),
}
ITEMS = (
    "dirt", "stone", "deepslate", "sand", "snow", "ice", "wood", "leaf", "coal",
    "copper", "iron", "diamond", "planks", "stick", "workbench",
    "torch", "bed", "apple", "slime", "rotten_flesh", "wood_pickaxe",
    "stone_pickaxe", "iron_pickaxe", "wood_armor", "stone_armor",
    "iron_armor", "diamond_armor", "fish", "squid", "larom",
)
ITEM_SLOT_LABELS = {
    "dirt": "Dirt", "stone": "Stone", "deepslate": "Slate", "sand": "Sand",
    "snow": "Snow", "ice": "Ice",
    "wood": "Wood", "leaf": "Leaves", "coal": "Coal", "copper": "Copper",
    "iron": "Iron", "diamond": "Diamond", "planks": "Planks", "stick": "Sticks",
    "workbench": "Bench", "torch": "Torch", "bed": "Bed", "apple": "Apple",
    "slime": "Slime", "rotten_flesh": "Flesh", "wood_pickaxe": "Wood pick",
    "stone_pickaxe": "Stone pick", "iron_pickaxe": "Iron pick",
    "wood_armor": "Wood armor", "stone_armor": "Stone armor",
    "iron_armor": "Iron armor", "diamond_armor": "Diamond armor",
    "fish": "Fish", "squid": "Squid", "larom": "Larom",
}
ITEM_DESCRIPTIONS = {
    "dirt": "A common block for building and paths.",
    "stone": "A sturdy block; mine it with a pickaxe.",
    "deepslate": "A deep underground building block.",
    "sand": "A loose block that falls when unsupported.",
    "snow": "A soft block that covers snowy land.",
    "ice": "Frozen water from snowy lakes and rivers.",
    "wood": "Tree logs used to craft planks.",
    "leaf": "Tree foliage that decays without nearby wood.",
    "coal": "Ore used for torches and fuel.",
    "copper": "Ore used to craft tools.",
    "iron": "Ore for stronger tools and armor.",
    "diamond": "Rare ore for the strongest gear.",
    "planks": "A basic building and crafting material.",
    "stick": "A handle for tools and weapons.",
    "workbench": "Open advanced recipes nearby with Enter.",
    "torch": "A light source for dark places.",
    "bed": "Set your spawn point and skip the night.",
    "apple": "Eat it for a temporary regeneration boost.",
    "slime": "A drop collected from slimes.",
    "rotten_flesh": "A drop collected from zombies.",
    "wood_pickaxe": "Mine stone and deepslate faster.",
    "stone_pickaxe": "Mine coal, copper, and iron ore.",
    "iron_pickaxe": "Required to collect diamond ore.",
    "wood_armor": "Wear it to reduce incoming damage.",
    "stone_armor": "Wear it to reduce incoming damage.",
    "iron_armor": "Wear it to reduce incoming damage.",
    "diamond_armor": "The strongest protection.",
    "fish": "A creature drop from the water.",
    "squid": "A creature drop from the water.",
    "larom": "A dangerous creature from lava.",
}
HOTBAR_SIZE = 9
WATER_TILES = {"water", "flowing_water"}
LAVA_TILES = {"lava", "flowing_lava"}
FLUID_TILES = WATER_TILES | LAVA_TILES
MAX_WATER_FALL = 99999
MAX_WATER_SPREAD = 10
WATER_UPDATE_INTERVAL = 0.18
LAVA_UPDATE_INTERVAL = 0.36
MAX_LAVA_FALL = 14
MAX_LAVA_SPREAD = 3
CRAFTING_VISIBLE_ROWS = 8
CRAFTING_ROW_HEIGHT = 40
SAND_UPDATE_INTERVAL = 0.12
LEAF_SUPPORT_RADIUS = 4
LEAF_DECAY_SECONDS = 45.0
LEAF_DECAY_STAGGER = 0.2
SHORE_WATER_JUMP_SPEED = 205
SHORE_LAVA_JUMP_SPEED = 145
LAVA_GENERATION_VERSION = 2
CAVE_BACKGROUND_DEPTH = 5
NATURAL_REGEN_RATE = 1.0
FOOD_REGEN_RATE = 3.0
FOOD_REGEN_DURATION = 100.0
DROWNING_GRACE_PERIOD = 15.0
DROWNING_DAMAGE_RATE = 8.0
LAVA_DAMAGE_RATE = 15.0
DAY_LENGTH = 240.0
NIGHT_LENGTH = 240.0
NIGHT_START = DAY_LENGTH
DAY_CYCLE_LENGTH = DAY_LENGTH + NIGHT_LENGTH
ARMOR_PROTECTION = {
    "wood_armor": 0.10, "stone_armor": 0.20,
    "iron_armor": 0.35, "diamond_armor": 0.50,
}
BIOMES = ("plains", "snow")
SURFACE_TILES = ("grass", "sand", "snow", "ice")
SOLID_TILES = {
    "grass", "dirt", "stone", "deepslate", "sand", "snow", "ice", "bedrock",
    "coal", "iron", "copper", "diamond", "planks", "workbench", "bed",
}
ORE_TILES = ("coal", "iron", "copper", "diamond")
MINING_REQUIREMENTS = {
    "stone": "wood_pickaxe", "deepslate": "wood_pickaxe", "coal": "stone_pickaxe",
    "copper": "stone_pickaxe", "iron": "stone_pickaxe", "diamond": "iron_pickaxe",
}
MINED_BACKGROUNDS = {
    "grass": "dirt", "dirt": "dirt", "stone": "cave", "deepslate": "cave",
    "coal": "cave", "copper": "cave", "iron": "cave", "diamond": "cave",
}
PICKAXE_TIERS = {"wood_pickaxe": 1, "stone_pickaxe": 2, "iron_pickaxe": 3}
RECIPES = (
    ("Planks", "planks", {"wood": 1}, 4),
    ("Sticks x4", "stick", {"planks": 2}, 4),
    ("Workbench", "workbench", {"planks": 4}, 1),
    ("Torch x4", "torch", {"coal": 1, "wood": 1}, 4),
    ("Wood pickaxe", "wood_pickaxe", {"planks": 3, "stick": 2}, 1),
    ("Stone pickaxe", "stone_pickaxe", {"stone": 3, "stick": 2}, 1),
    ("Iron pickaxe", "iron_pickaxe", {"iron": 3, "stick": 2}, 1),
    ("Wood armor", "wood_armor", {"wood": 12}, 1),
    ("Stone armor", "stone_armor", {"stone": 12}, 1),
    ("Iron armor", "iron_armor", {"iron": 12}, 1),
    ("Diamond armor", "diamond_armor", {"diamond": 8}, 1),
    ("Bed", "bed", {"planks": 4, "leaf": 2}, 1),
)
HANDCRAFT_OUTPUTS = {"planks", "stick", "workbench"}

CHARACTERS = [
    {"name": "Ranger", "color": (70, 145, 220), "speed": 1.08},
    {"name": "Explorer", "color": (235, 176, 62), "speed": 1.12},
    {"name": "Gardener", "color": (83, 178, 99), "speed": 1.03},
]


def find_asset(name):
    return next((d / name for d in ASSET_DIRS if (d / name).is_file()), None)


def plains_music_mix(day_time, weather="clear", underground=False):
    """Which song plays at this time of day and weather, and how loud.

    Underground the cave song replaces everything else.

    Rain and thunderstorms each have their own song, day and night.

    Dusk and dawn take 8 seconds (as the sky changes colour): the old song fades out over the
    first half and the next one fades in over the second half."""
    if underground:
        return "cave", 1.0
    if weather in ("rain", "thunderstorm"):
        return weather, 1.0
    night = night_strength_at(day_time)
    return ("day" if night < 0.5 else "night"), abs(1.0 - 2.0 * night)


def clamp(value, low, high):
    return max(low, min(high, value))


def night_strength_at(day_time):
    phase = day_time % DAY_CYCLE_LENGTH
    if phase < DAY_LENGTH - 8:
        return 0.0
    if phase < DAY_LENGTH:
        return (phase - (DAY_LENGTH - 8)) / 8
    if phase < DAY_CYCLE_LENGTH - 8:
        return 1.0
    return 1 - (phase - (DAY_CYCLE_LENGTH - 8)) / 8


class PixelFont:
    GLYPHS = {
        "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
        "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
        "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
        "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
        "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
        "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
        "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
        "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
        "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
        "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
        "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
        "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
        "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
        "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
        "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
        "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
        "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
        "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
        "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
        "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
        "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
        "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
        "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
        "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
        "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
        "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
        "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
        "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
        "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
        "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
        "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
        "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
        "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
        "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
        "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
        "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
        ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
        ",": ("00000", "00000", "00000", "00000", "00110", "00100", "01000"),
        ":": ("00000", "00110", "00110", "00000", "00110", "00110", "00000"),
        ";": ("00000", "00110", "00110", "00000", "00110", "00100", "01000"),
        "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
        "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
        "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
        "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
        "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
        "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
        "=": ("00000", "11111", "00000", "11111", "00000", "00000", "00000"),
        "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
        ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
        "'": ("00100", "00100", "00010", "00000", "00000", "00000", "00000"),
        '"': ("01010", "01010", "00100", "00000", "00000", "00000", "00000"),
        "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
        "â€¢": ("00000", "00000", "00100", "01110", "00100", "00000", "00000"),
        "Ã—": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
        "â€”": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
        " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    }

    def __init__(self, size, bold=True):
        self.scale_x = max(1, size // 10)
        self.scale_y = max(1, size // 8)
        self.bold = bold
        self.cache = {}

    def render(self, text, antialias, color, background=None, letter_spacing=0):
        text = str(text).upper()
        color = tuple(color)
        background_key = tuple(background) if background is not None else None
        key = (text, color, background_key, letter_spacing)
        if key in self.cache:
            return self.cache[key]
        advances = [
            (2 if char == " " else 6 + int(self.bold)) * self.scale_x
            for char in text
        ]
        width = sum(advances) + letter_spacing * max(0, len(text) - 1)
        height = 7 * self.scale_y
        surface = pygame.Surface((max(1, width), height), pygame.SRCALPHA)
        if background is not None:
            surface.fill(background)
        x = 0
        for index, char in enumerate(text):
            glyph = self.GLYPHS.get(char, self.GLYPHS["?"])
            for row, pattern in enumerate(glyph):
                for column, pixel in enumerate(pattern):
                    if pixel == "1":
                        rect = pygame.Rect(
                            x + column * self.scale_x,
                            row * self.scale_y,
                            self.scale_x,
                            self.scale_y,
                        )
                        pygame.draw.rect(surface, color, rect)
                        if self.bold:
                            pygame.draw.rect(surface, color, rect.move(self.scale_x, 0))
            x += advances[index] + (letter_spacing if index < len(text) - 1 else 0)
        if len(self.cache) >= 512:
            self.cache.clear()
        self.cache[key] = surface
        return surface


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
    def __init__(self, name, difficulty="Normal", hunger=True, seed=None,
                 keep_inventory=False):
        self.name = name
        self.difficulty = difficulty
        self.hunger = hunger
        self.keep_inventory = keep_inventory
        self.seed = seed if seed is not None else random.randint(1, 999999)
        self.width = WORLD_W
        self.tiles = []
        self.surface = []
        self.biomes = []
        self.backgrounds = {}
        self.water_flow = {}
        self.lava_flow = {}
        self.leaf_decay = {}
        self.day_time = 0.0
        self.weather = "clear"
        self.spawn = None
        self.default_spawn = None
        self.generate()

    def roll_weather(self):
        roll = random.randrange(16)
        self.weather = "thunderstorm" if roll == 0 else "rain" if roll < 3 else "clear"

    def advance_time(self, dt):
        elapsed = self.day_time + dt
        for _ in range(int(elapsed // DAY_CYCLE_LENGTH)):
            self.roll_weather()
        self.day_time = elapsed % DAY_CYCLE_LENGTH

    def is_underground(self, tx, ty):
        """True below the world's natural ground level (caves, tunnels, mine shafts)."""
        if not (0 <= tx < self.width and 0 <= ty < WORLD_H):
            return False
        return ty > self.surface[tx]

    def sky_surface(self, tx):
        return next((y for y, tile in enumerate(self.tiles[tx])
                     if tile in SOLID_TILES), WORLD_H)

    def is_snowy(self, tx):
        return 0 <= tx < self.width and self.biomes[tx] == "snow"

    def _generate_biomes(self):
        """One snowy stretch per 300 columns, kept clear of the section edges so that
        the spawn point and the seams between sections are always plains."""
        self.biomes = ["plains"] * self.width
        for segment in range((self.width + 299) // 300):
            rng = random.Random(self.seed + 640007 + segment * 104729)
            length = rng.randint(70, 120)
            start = segment * 300 + rng.randint(40, 260 - length)
            for x in range(start, min(self.width, start + length)):
                self.biomes[x] = "snow"

    def _cover_with_snow(self):
        for x, column in enumerate(self.tiles):
            if not self.is_snowy(x):
                continue
            top = next((y for y, tile in enumerate(column)
                        if tile not in (None, "wood", "leaf")), None)
            if top is not None and column[top] in ("grass", "water"):
                column[top] = "snow" if column[top] == "grass" else "ice"

    def generate(self, width=None):
        self.width = width or self.width
        self.tiles = [[None for _ in range(WORLD_H)] for _ in range(self.width)]
        self.backgrounds = {}
        self.water_flow = {}
        self.lava_flow = {}
        self.leaf_decay = {}
        rng = random.Random(self.seed)
        surface = []
        h = 25
        for x in range(self.width):
            h += rng.choice([-1, 0, 0, 0, 1])
            h += round(math.sin(x / 19) * 0.28 + math.sin(x / 53) * 0.2)
            h = clamp(h, 18, 33)
            if surface:
                h = clamp(h, surface[-1] - 1, surface[-1] + 1)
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

        terrain_surface = surface.copy()
        self.surface = surface
        shore_ground_surface = self._generate_water(surface)
        self._generate_caves(terrain_surface)
        self._generate_lava(terrain_surface, rng)
        self._generate_ores(terrain_surface, rng)
        self._generate_trees(terrain_surface, rng)
        self._flatten_water_shores(shore_ground_surface)
        for x in range(self.width):
            self.tiles[x][WORLD_H - 1] = "bedrock"
        self._generate_biomes()
        self._cover_with_snow()

    def _generate_water(self, surface):
        ground_surface = surface.copy()
        zones = []
        for segment in range((self.width + 299) // 300):
            for slot, offset in enumerate((50, 150, 250)):
                zone_rng = random.Random(self.seed + 730201 + segment * 3 + slot)
                center = segment * 300 + offset + zone_rng.randint(-18, 18)
                half_width = zone_rng.randint(5, 10)
                if center - half_width >= self.width - 1:
                    continue
                left = max(1, center - half_width)
                right = min(self.width - 1, center + half_width + 1)
                heights = sorted(surface[left:right])
                waterline = min(
                    WORLD_H - 8,
                    heights[int((len(heights) - 1) * 0.68)] + 2,
                )
                zones.append((center, half_width, left, right, waterline))

        for center, half_width, left, right, waterline in zones:
            for x in range(left, right):
                distance = abs(x - center) / max(1, half_width)
                depth = 4 + round((1 - distance) * 2)
                floor = max(surface[x] + 1, waterline + depth)
                carve_from = min(surface[x], waterline)
                for y in range(carve_from, floor):
                    self.tiles[x][y] = None
                for y in range(waterline, min(floor, WORLD_H - 1)):
                    self.tiles[x][y] = "water"
                if floor > waterline:
                    surface[x] = waterline - 1

        for segment in range((self.width + 599) // 600):
            river_rng = random.Random(self.seed + 880013 + segment * 104729)
            start = segment * 600 + 80 + river_rng.randint(0, 80)
            length = min(river_rng.randint(55, 90), self.width - start - 4)
            if length < 20:
                continue
            river_y = surface[start] + 1
            for x in range(start, start + length):
                river_y += clamp(surface[x] + 1 - river_y, -1, 1)
                river_y = clamp(river_y, 20, WORLD_H - 8)
                for offset in range(-1, 2):
                    tx = x + offset
                    if not 0 < tx < self.width:
                        continue
                    floor = max(surface[tx] + 1, river_y + 2)
                    for y in range(min(surface[tx], river_y), floor):
                        self.tiles[tx][y] = None
                    for y in range(river_y, min(floor, WORLD_H - 1)):
                        self.tiles[tx][y] = "water"
                    if floor > river_y:
                        surface[tx] = river_y - 1

        self._generate_sandy_banks(ground_surface)
        return ground_surface

    def _generate_sandy_banks(self, ground_surface):
        water_columns = {}
        for x, column in enumerate(self.tiles):
            water_top = next((y for y, tile in enumerate(column) if tile == "water"), None)
            if water_top is not None:
                water_columns[x] = water_top
                for tx, ty in ((x - 1, water_top), (x + 1, water_top)):
                    if (0 <= tx < self.width
                            and self.tiles[tx][ty] in ("grass", "dirt")):
                        self.tiles[tx][ty] = "sand"

        for x, water_top in water_columns.items():
            for direction in (-1, 1):
                for distance in range(1, 4):
                    bank_x = x + direction * distance
                    if not 0 <= bank_x < self.width:
                        break
                    if bank_x in water_columns:
                        continue
                    ground_y = ground_surface[bank_x]
                    if (abs(ground_y - water_top) <= 5
                            and self.tiles[bank_x][ground_y] in ("grass", "dirt")):
                        self.tiles[bank_x][ground_y] = "sand"
                        break

    def _flatten_water_shores(self, ground_surface):
        water_tops = {
            x: next((y for y, tile in enumerate(column) if tile in WATER_TILES), None)
            for x, column in enumerate(self.tiles)
        }
        bank_heights = {}
        for x, water_top in water_tops.items():
            if water_top is None:
                continue
            for bank_x in (x - 1, x + 1):
                if 0 <= bank_x < self.width and water_tops[bank_x] is None:
                    bank_heights[bank_x] = max(
                        bank_heights.get(bank_x, 0), water_top - 1)

        for x, target_y in bank_heights.items():
            ground_y = ground_surface[x]
            if not 0 <= ground_y < WORLD_H - 1 or target_y >= WORLD_H - 1:
                continue
            clear_start = max(0, min(ground_y, target_y) - 8)
            for y in range(clear_start, target_y):
                tile = self.get(x, y)
                if tile in SOLID_TILES or tile == "leaf":
                    if ground_y < target_y or tile in ("wood", "leaf"):
                        self.set(x, y, None)
            support_y = next(
                (y for y in range(target_y + 1, WORLD_H)
                 if self.get(x, y) in SOLID_TILES),
                WORLD_H - 1,
            )
            for y in range(target_y, support_y):
                self.set(x, y, "sand" if y == target_y else "dirt")
            self.set(x, target_y, "sand")
            self.surface[x] = target_y

    def _generate_caves(self, surface):
        for segment in range((self.width + 299) // 300):
            start = segment * 300
            end = min(self.width, start + 300)
            if end - start < 5:
                continue
            rng = random.Random(self.seed + 510019 + segment * 104729)
            for _ in range((end - start) // 6):
                x = rng.randrange(start + 2, end - 2)
                y = rng.randrange(30, WORLD_H - 7)
                steps = rng.randrange(12, 45)
                for _ in range(steps):
                    radius = rng.choice((1, 1, 2))
                    for ox in range(-radius, radius + 1):
                        for oy in range(-radius, radius + 1):
                            tx, ty = x + ox, y + oy
                            if (0 <= tx < self.width
                                    and surface[tx] + 6 < ty < WORLD_H - 2
                                    and ox * ox + oy * oy <= radius * radius + 1):
                                self.tiles[tx][ty] = None
                    x = max(1, x + rng.choice((-1, 0, 1)))
                    y = clamp(y + rng.choice((-1, 0, 1)), 29, WORLD_H - 3)

    def _generate_lava(self, surface, rng):
        for _ in range(max(4, self.width // 45)):
            center_x = rng.randrange(4, self.width - 4)
            center_y = rng.randrange(43, WORLD_H - 6)
            radius_x = rng.randrange(3, 7)
            radius_y = rng.randrange(2, 4)
            for x in range(center_x - radius_x, center_x + radius_x + 1):
                for y in range(center_y - radius_y, center_y + radius_y + 1):
                    if (0 <= x < self.width and surface[x] + 12 < y < WORLD_H - 1
                            and ((x - center_x) / radius_x) ** 2
                            + ((y - center_y) / radius_y) ** 2 <= 1):
                        if y >= center_y:
                            self.tiles[x][y] = "lava"
                        else:
                            self.tiles[x][y] = None
        self._place_lava_vent(surface)

    def _place_lava_vent(self, surface=None):
        surface = surface or self.surface
        center_x = self.width // 2
        center_y = min(WORLD_H - 8, max(36, surface[center_x] + 11))
        existing_lava = sum(
            self.get(x, y) in LAVA_TILES
            for x in range(max(0, center_x - 5), min(self.width, center_x + 6))
            for y in range(center_y - 3, center_y + 4)
        )
        if existing_lava >= 8:
            return
        for x in range(max(0, center_x - 5), min(self.width, center_x + 6)):
            for y in range(center_y - 3, center_y + 4):
                inside_pool = (
                    ((x - center_x) / 5) ** 2
                    + ((y - center_y) / 3) ** 2 <= 1
                )
                if (inside_pool and y > surface[x] + 8 and y < WORLD_H - 1):
                    self.tiles[x][y] = "lava" if y >= center_y else None

    def _migrate_lava(self):
        rng = random.Random(self.seed + 481516)
        candidates = [
            (x, y)
            for x in range(3, self.width - 3)
            for y in range(max(0, self.surface[x] + 13), WORLD_H - 4)
            if self.tiles[x][y] is None
        ]
        rng.shuffle(candidates)
        pools_added = 0
        target_pools = max(4, self.width // 45)
        for center_x, center_y in candidates:
            if pools_added >= target_pools:
                break
            if any(
                self.get(x, y) in LAVA_TILES
                for x in range(max(0, center_x - 8), min(self.width, center_x + 9))
                for y in range(max(0, center_y - 4), min(WORLD_H, center_y + 5))
            ):
                continue
            radius_x = rng.randrange(2, 5)
            radius_y = rng.randrange(1, 3)
            placed = 0
            for x in range(center_x - radius_x, center_x + radius_x + 1):
                for y in range(center_y, center_y + radius_y + 1):
                    if (0 <= x < self.width and y < WORLD_H - 1
                            and self.tiles[x][y] is None
                            and ((x - center_x) / radius_x) ** 2
                            + ((y - center_y) / radius_y) ** 2 <= 1):
                        self.tiles[x][y] = "lava"
                        placed += 1
            if placed:
                pools_added += 1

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
            previous = self.tiles[tx][ty]
            self.tiles[tx][ty] = tile
            if previous == "leaf" and tile != "leaf":
                self.leaf_decay.pop((tx, ty), None)
            if previous == "wood" and tile != "wood":
                self._schedule_unsupported_leaves(tx, ty)
            if tile != "flowing_water":
                self.water_flow.pop((tx, ty), None)
            if tile != "flowing_lava":
                self.lava_flow.pop((tx, ty), None)

    def _has_leaf_support(self, tx, ty):
        for x in range(max(0, tx - LEAF_SUPPORT_RADIUS),
                       min(self.width, tx + LEAF_SUPPORT_RADIUS + 1)):
            for y in range(max(0, ty - LEAF_SUPPORT_RADIUS),
                           min(WORLD_H, ty + LEAF_SUPPORT_RADIUS + 1)):
                if self.get(x, y) == "wood":
                    return True
        return False

    def _schedule_unsupported_leaves(self, tx, ty):
        candidates = []
        radius = LEAF_SUPPORT_RADIUS + 1
        for x in range(max(0, tx - radius), min(self.width, tx + radius + 1)):
            for y in range(max(0, ty - radius), min(WORLD_H, ty + radius + 1)):
                if (self.get(x, y) == "leaf" and (x, y) not in self.leaf_decay
                        and not self._has_leaf_support(x, y)):
                    candidates.append((y, x))
        for index, (y, x) in enumerate(sorted(candidates)):
            self.leaf_decay[(x, y)] = LEAF_DECAY_SECONDS + index * LEAF_DECAY_STAGGER

    def schedule_unsupported_leaves(self):
        for (x, y) in list(self.leaf_decay):
            if self.get(x, y) != "leaf" or self._has_leaf_support(x, y):
                self.leaf_decay.pop((x, y), None)
        for x, column in enumerate(self.tiles):
            for y, tile in enumerate(column):
                if tile == "leaf" and not self._has_leaf_support(x, y):
                    self.leaf_decay.setdefault((x, y), LEAF_DECAY_SECONDS)

    def update_leaf_decay(self, dt):
        expired = []
        for (x, y), remaining in list(self.leaf_decay.items()):
            if self.get(x, y) != "leaf" or self._has_leaf_support(x, y):
                self.leaf_decay.pop((x, y), None)
                continue
            remaining = max(0.0, remaining - dt)
            self.leaf_decay[(x, y)] = remaining
            if remaining <= 0:
                expired.append((remaining, y, x))
        if expired:
            _, y, x = min(expired)
            self.set(x, y, None)

    def update_sand(self):
        sand_cells = [
            (x, y)
            for x in range(self.width)
            for y in range(WORLD_H - 1)
            if self.get(x, y) == "sand"
        ]
        for x, y in sorted(sand_cells, key=lambda cell: cell[1], reverse=True):
            below = self.get(x, y + 1)
            if below is None or below in ("leaf", "torch"):
                self.set(x, y, None)
                self.set(x, y + 1, "sand")

    def _update_fluid(self, source_tile, flowing_tile, flow_map,
                      max_fall, max_spread):
        fluid_cells = [
            (x, y)
            for x in range(self.width)
            for y in range(WORLD_H - 1)
            if self.tiles[x][y] in (source_tile, flowing_tile)
        ]
        for x, y in sorted(fluid_cells, key=lambda cell: cell[1], reverse=True):
            tile = self.tiles[x][y]
            fall, spread = flow_map.get((x, y), (0, 0))
            if tile == source_tile:
                fall, spread = 0, 0

            if (fall < max_fall and self.get(x, y + 1) is None
                    and y + 1 < WORLD_H - 1):
                self.set(x, y + 1, flowing_tile)
                flow_map[(x, y + 1)] = (fall + 1, spread)
                continue

            if spread < max_spread:
                for next_x in (x - 1, x + 1):
                    if (0 <= next_x < self.width and self.get(next_x, y) is None):
                        self.set(next_x, y, flowing_tile)
                        flow_map[(next_x, y)] = (fall, spread + 1)

    def update_water(self):
        self._update_fluid("water", "flowing_water", self.water_flow,
                           MAX_WATER_FALL, MAX_WATER_SPREAD)

    def update_lava(self):
        self._update_fluid("lava", "flowing_lava", self.lava_flow,
                           MAX_LAVA_FALL, MAX_LAVA_SPREAD)

    def extend_to(self, width):
        if width <= self.width:
            return
        previous_width = self.width
        previous_tiles = self.tiles
        previous_surface = self.surface
        previous_biomes = self.biomes
        previous_backgrounds = self.backgrounds.copy()
        previous_water_flow = self.water_flow.copy()
        previous_lava_flow = self.lava_flow.copy()
        previous_leaf_decay = self.leaf_decay.copy()
        self.generate(width)
        self.tiles[:previous_width] = previous_tiles
        self.surface[:previous_width] = previous_surface
        self.biomes[:previous_width] = previous_biomes
        self.backgrounds.update(previous_backgrounds)
        self.water_flow.update(previous_water_flow)
        self.lava_flow.update(previous_lava_flow)
        self.leaf_decay.update(previous_leaf_decay)
        self._blend_surface_seam(previous_width)

    def extend_left(self, columns):
        if columns <= 0:
            return
        segment_seed = self.seed + self.width * 1009
        segment = World(self.name, self.difficulty, self.hunger, segment_seed,
                        self.keep_inventory)
        segment.generate(columns)
        self.tiles = segment.tiles + self.tiles
        self.surface = segment.surface + self.surface
        self.biomes = segment.biomes + self.biomes
        self.backgrounds = segment.backgrounds | {
            (x + columns, y): background
            for (x, y), background in self.backgrounds.items()
        }
        self.water_flow = segment.water_flow | {
            (x + columns, y): flow for (x, y), flow in self.water_flow.items()
        }
        self.lava_flow = segment.lava_flow | {
            (x + columns, y): flow for (x, y), flow in self.lava_flow.items()
        }
        self.leaf_decay = segment.leaf_decay | {
            (x + columns, y): remaining
            for (x, y), remaining in self.leaf_decay.items()
        }
        self.width += columns
        self._blend_surface_seam(columns, generated_left=True)
        for spawn in (self.spawn, self.default_spawn):
            if spawn:
                spawn[0] += columns

    def _blend_surface_seam(self, boundary, generated_left=False):
        blend = 20
        if generated_left:
            start = max(0, boundary - blend)
            end = boundary
            start_y = self.surface[start]
            end_y = self.surface[end]
            span = max(1, end - start)
            columns = range(start, end)
        else:
            start = boundary - 1
            end = min(self.width - 1, boundary + blend)
            start_y = self.surface[start]
            end_y = self.surface[end]
            span = max(1, end - start)
            columns = range(boundary, end + 1)

        for x in columns:
            fraction = (x - start) / span
            target_y = round(start_y + (end_y - start_y) * fraction)
            current_y = self.surface[x]
            if target_y < current_y:
                for y in range(target_y, current_y):
                    self.set(x, y, "grass" if y == target_y else "dirt")
            elif target_y > current_y:
                for y in range(max(0, current_y - 8), current_y):
                    if self.get(x, y) == "wood":
                        self.set(x, y, None)
                for y in range(current_y, target_y):
                    self.set(x, y, None)
                self.set(x, target_y, "grass")
            self.surface[x] = target_y

    def save(self, player=None):
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(c for c in self.name if c.isalnum() or c in " -_").strip()
        safe_name = safe_name or "Untitled"
        path = SAVE_DIR / f"{safe_name}.json"
        data = {
            "name": self.name,
            "difficulty": self.difficulty,
            "hunger": self.hunger,
            "keep_inventory": self.keep_inventory,
            "seed": self.seed,
            "width": self.width,
            "tiles": self.tiles,
            "surface": self.surface,
            "biomes": self.biomes,
            "backgrounds": [
                [x, y, background]
                for (x, y), background in self.backgrounds.items()
            ],
            "water_flow": [
                [x, y, fall, spread]
                for (x, y), (fall, spread) in self.water_flow.items()
            ],
            "lava_flow": [
                [x, y, fall, spread]
                for (x, y), (fall, spread) in self.lava_flow.items()
            ],
            "leaf_decay": [
                [x, y, remaining]
                for (x, y), remaining in self.leaf_decay.items()
            ],
            "lava_generation_version": LAVA_GENERATION_VERSION,
            "day_time": self.day_time,
            "weather": self.weather,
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
                "regeneration_timer": player.regeneration_timer,
                "underwater_timer": player.underwater_timer,
                "lava_timer": player.lava_timer,
                "armor": player.armor,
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
        world = cls(data["name"], data["difficulty"], data["hunger"], data["seed"],
                    data.get("keep_inventory", False))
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
            for x, column in enumerate(saved_tiles):
                water_top = next((y for y, tile in enumerate(column)
                                  if tile in WATER_TILES), None)
                if water_top is not None:
                    world.surface[x] = water_top - 1
        else:
            for x, column in enumerate(saved_tiles[:world.width]):
                for y, tile in enumerate(column[:WORLD_H - 1]):
                    world.tiles[x][y] = tile
            for x in range(world.width):
                world.tiles[x][WORLD_H - 1] = "bedrock"
        saved_biomes = data.get("biomes")
        if (isinstance(saved_biomes, list) and len(saved_biomes) == world.width
                and all(biome in BIOMES for biome in saved_biomes)):
            world.biomes = saved_biomes
        else:
            # Saves from before biomes: explored terrain stays plains.
            explored = min(len(saved_tiles), world.width)
            world.biomes[:explored] = ["plains"] * explored
        world.backgrounds = {}
        for entry in data.get("backgrounds", []):
            if (isinstance(entry, list) and len(entry) == 3
                    and isinstance(entry[0], int) and isinstance(entry[1], int)
                    and entry[2] in ("dirt", "cave")
                    and 0 <= entry[0] < world.width
                    and 0 <= entry[1] < WORLD_H):
                world.backgrounds[(entry[0], entry[1])] = entry[2]
        if data.get("lava_generation_version", 0) < LAVA_GENERATION_VERSION:
            if not any(tile in LAVA_TILES for col in world.tiles for tile in col):
                world._migrate_lava()
            world._place_lava_vent()
        world.water_flow = {}
        world.lava_flow = {}
        for entry, tile, flow_map, max_fall, max_spread in (
            (data.get("water_flow", []), "flowing_water", world.water_flow,
             MAX_WATER_FALL, MAX_WATER_SPREAD),
            (data.get("lava_flow", []), "flowing_lava", world.lava_flow,
             MAX_LAVA_FALL, MAX_LAVA_SPREAD),
        ):
            for values in entry:
                if (isinstance(values, list) and len(values) == 4
                        and all(isinstance(value, int) for value in values)):
                    x, y, fall, spread = values
                    if (0 <= x < world.width and 0 <= y < WORLD_H - 1
                            and world.get(x, y) == tile):
                        flow_map[(x, y)] = (
                            clamp(fall, 0, max_fall),
                            clamp(spread, 0, max_spread),
                        )
        world.leaf_decay = {}
        for values in data.get("leaf_decay", []):
            if (isinstance(values, list) and len(values) == 3
                    and isinstance(values[0], int) and isinstance(values[1], int)
                    and isinstance(values[2], (int, float))
                    and not isinstance(values[2], bool)
                    and math.isfinite(values[2])):
                x, y, remaining = values
                if (0 <= x < world.width and 0 <= y < WORLD_H
                        and world.get(x, y) == "leaf"):
                    world.leaf_decay[(x, y)] = max(0.0, min(120.0, remaining))
        world.schedule_unsupported_leaves()
        world.day_time = max(0.0, data.get("day_time", 0.0))
        weather = data.get("weather", "clear")
        world.weather = weather if weather in ("clear", "rain", "thunderstorm") else "clear"
        world.spawn = data.get("spawn")
        world.default_spawn = data.get("default_spawn")
        world.player_data = data.get("player")
        return world


def move_ground_mob(mob, world, dt, gravity=950):
    previous_x = mob.x
    mob.x += mob.vx * dt
    rect = mob.rect()
    blocked = False
    for ty in range(max(0, rect.top // TILE),
                    min(WORLD_H, (rect.bottom - 1) // TILE + 1)):
        for tx in range(max(0, rect.left // TILE),
                        min(world.width, (rect.right - 1) // TILE + 1)):
            if (world.get(tx, ty) in SOLID_TILES
                    and rect.colliderect(pygame.Rect(tx * TILE, ty * TILE, TILE, TILE))):
                mob.x = previous_x
                blocked = True
                break
        if blocked:
            break
    if blocked and mob.on_ground:
        mob.vy = -320
        mob.on_ground = False

    mob.vy = min(650, mob.vy + gravity * dt)
    mob.y += mob.vy * dt
    rect = mob.rect()
    mob.on_ground = False
    for ty in range(max(0, rect.top // TILE),
                    min(WORLD_H, (rect.bottom - 1) // TILE + 1)):
        for tx in range(max(0, rect.left // TILE),
                        min(world.width, (rect.right - 1) // TILE + 1)):
            tile_rect = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
            if world.get(tx, ty) in SOLID_TILES and rect.colliderect(tile_rect):
                if mob.vy >= 0:
                    mob.y = tile_rect.top - rect.height
                    mob.on_ground = True
                else:
                    mob.y = tile_rect.bottom
                mob.vy = 0
                break
        if mob.vy == 0:
            break
    mob.x = clamp(mob.x, mob.rect().width / 2,
                  world.width * TILE - mob.rect().width / 2)


class Slime:
    def __init__(self, x, y, difficulty):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0
        self.vy = 0
        self.max_health = random.choice((3, 4))
        self.health = self.max_health
        self.jump_timer = random.uniform(0.5, 2.0)
        self.on_ground = False
        self.attack_timer = 0

    def rect(self):
        return pygame.Rect(int(self.x - 13), int(self.y), 26, 22)

    def update(self, world, player, dt):
        direction = 1 if player.x > self.x else -1
        if self.on_ground:
            self.jump_timer -= dt
            if self.jump_timer <= 0:
                self.vx = direction * 90
                self.vy = -340
                self.jump_timer = random.uniform(0.7, 1.4)
                self.on_ground = False
        move_ground_mob(self, world, dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.take_damage(8)
            self.attack_timer = 1.0


class Zombie:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0
        self.vy = 0
        self.max_health = random.choice((4, 5))
        self.health = self.max_health
        self.attack_timer = 0
        self.jump_timer = random.uniform(0.8, 1.8)
        self.on_ground = False

    def rect(self):
        return pygame.Rect(int(self.x - 12), int(self.y), 24, 46)

    def update(self, world, player, dt):
        dx = player.x - self.x
        self.vx = (1 if dx > 0 else -1) * min(abs(dx), 58)
        if self.on_ground and abs(dx) > 40:
            self.jump_timer -= dt
            if self.jump_timer <= 0:
                self.vy = -300
                self.jump_timer = random.uniform(0.8, 1.8)
                self.on_ground = False
        move_ground_mob(self, world, dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.take_damage(10)
            self.attack_timer = 1.1


class Spider:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0
        self.vy = 0
        self.max_health = 5
        self.health = self.max_health
        self.kind = "spider"
        self.loot = None
        self.attack_timer = 0
        self.jump_timer = random.uniform(0.7, 1.5)
        self.on_ground = False
        self.direction = 1

    def rect(self):
        return pygame.Rect(int(self.x - 15), int(self.y), 30, 20)

    def update(self, world, player, dt):
        dx = player.x - self.x
        if dx:
            self.direction = 1 if dx > 0 else -1
        self.vx = (1 if dx > 0 else -1) * min(abs(dx), 76)
        if self.on_ground and abs(dx) > 40:
            self.jump_timer -= dt
            if self.jump_timer <= 0:
                self.vy = -340
                self.jump_timer = random.uniform(0.7, 1.5)
                self.on_ground = False
        move_ground_mob(self, world, dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        if self.rect().colliderect(player.rect()) and self.attack_timer == 0:
            player.take_damage(10)
            self.attack_timer = 1.1


class FluidMob:
    def __init__(self, kind, x, y):
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.max_health = 5 if kind == "larom" else 2
        self.health = self.max_health
        self.loot = kind
        self.direction = random.choice((-1, 1))
        self.turn_timer = random.uniform(1, 3)
        self.attack_timer = 0
        self.w = 26 if kind == "squid" else 20
        self.h = 22 if kind == "squid" else 14

    def rect(self):
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2),
                           self.w, self.h)

    def update(self, world, player, dt):
        self.turn_timer -= dt
        if self.turn_timer <= 0:
            self.direction = random.choice((-1, 1))
            self.turn_timer = random.uniform(1, 3)

        speed = 42 if self.kind == "larom" else 24
        if self.kind == "larom" and abs(player.x - self.x) < 180:
            self.direction = 1 if player.x > self.x else -1
        vertical_speed = math.sin(pygame.time.get_ticks() / 700 + self.x) * speed * 0.35
        next_x = self.x + self.direction * speed * dt
        next_y = self.y + vertical_speed * dt
        fluid = LAVA_TILES if self.kind == "larom" else WATER_TILES
        if world.get(int(next_x // TILE), int(self.y // TILE)) in fluid:
            self.x = next_x
        else:
            self.direction *= -1
        if world.get(int(self.x // TILE), int(next_y // TILE)) in fluid:
            self.y = next_y

        self.attack_timer = max(0, self.attack_timer - dt)
        if (self.kind == "larom" and self.rect().inflate(8, 8).colliderect(player.rect())
                and self.attack_timer == 0):
            player.take_damage(10)
            self.attack_timer = 1.0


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
        self.fall_distance = 0
        self.regeneration_timer = 0
        self.underwater_timer = 0
        self.lava_timer = 0
        self.armor = None
        self.inventory = {item: 0 for item in ITEMS}
        self.hotbar = [""] * HOTBAR_SIZE
        self.selected_slot = 0
        self.selected = None
        self.attack_cooldown = 0
        self.attack_animation_timer = 0
        self.attack_animation_duration = 0.24
        self.attack_direction = 1
        self.walk_time = 0.0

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
                if world.get(tx, ty) in WATER_TILES:
                    return True
        return False

    def in_lava(self, world):
        rect = self.rect()
        for ty in range(max(0, rect.top // TILE), min(WORLD_H, rect.bottom // TILE + 1)):
            for tx in range(max(0, rect.left // TILE), min(world.width, rect.right // TILE + 1)):
                if world.get(tx, ty) in LAVA_TILES:
                    return True
        return False

    def take_damage(self, amount):
        protection = ARMOR_PROTECTION.get(self.armor, 0)
        self.health = max(0, self.health - amount * (1 - protection))

    def update_attack_animation(self, dt):
        self.attack_animation_timer = max(0, self.attack_animation_timer - dt)

    def is_underwater(self, world):
        head_x = int(self.x // TILE)
        head_y = int((self.y + 10) // TILE)
        return world.get(head_x, head_y) in WATER_TILES

    def fluid_in_fall_path(self, world, next_y):
        rect = self.rect()
        left = max(0, rect.left // TILE)
        right = min(world.width, (rect.right - 1) // TILE + 1)
        top = max(0, int(self.y // TILE))
        bottom = min(WORLD_H, int((next_y + self.h - 1) // TILE) + 1)
        return any(
            world.get(tx, ty) in FLUID_TILES
            for tx in range(left, right)
            for ty in range(top, bottom)
        )

    def near_fluid_shore(self, world):
        rect = self.rect()
        start_x = max(0, (rect.left - TILE) // TILE)
        end_x = min(world.width, (rect.right + TILE) // TILE + 1)
        start_y = max(0, (rect.bottom - int(1.5 * TILE)) // TILE)
        end_y = min(WORLD_H, (rect.bottom + TILE) // TILE + 1)
        for tx in range(start_x, end_x):
            block_left = tx * TILE
            horizontal_gap = max(block_left - rect.right,
                                 rect.left - (block_left + TILE), 0)
            if horizontal_gap > TILE:
                continue
            for ty in range(start_y, end_y):
                if world.get(tx, ty) not in SOLID_TILES:
                    continue
                vertical_gap = ty * TILE - rect.bottom
                if -1.5 * TILE <= vertical_gap <= TILE:
                    return True
        return False

    def update(self, world, keys, dt, world_name):
        left = keys[pygame.K_a] or keys[pygame.K_LEFT]
        right = keys[pygame.K_d] or keys[pygame.K_RIGHT]
        down = keys[pygame.K_s] or keys[pygame.K_DOWN]
        move = (1 if right else 0) - (1 if left else 0)
        if move:
            self.facing = move
            self.walk_time += dt * 9
        self.vx = move * 210 * self.character["speed"]
        swimming = self.in_water(world) or self.in_lava(world)
        in_lava = self.in_lava(world)
        diving = swimming and down
        shore_jump = swimming and self.near_fluid_shore(world)
        if ((keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE])
                and (self.on_ground or swimming)):
            self.vy = (
                    -SHORE_LAVA_JUMP_SPEED if in_lava else -SHORE_WATER_JUMP_SPEED
            ) if shore_jump else (-240 if in_lava else -430)

        self.x += self.vx * dt
        if self.collides(world):
            self.x -= self.vx * dt
            self.vx = 0

        gravity = (650 if in_lava else 700) if diving else (
            180 if in_lava else 350 if swimming else 1100)
        self.vy = min(700, self.vy + gravity * dt)
        if swimming:
            swim_rise_limit = (
                (-SHORE_LAVA_JUMP_SPEED if in_lava else -SHORE_WATER_JUMP_SPEED)
                if shore_jump
                else (-65 if in_lava else -150)
            )
            self.vy = max(self.vy, swim_rise_limit)
            self.vy = min(
                self.vy,
                (320 if not in_lava else 300) if diving
                else (115 if not in_lava else 165),
            )
        next_y = self.y + self.vy * dt
        fell_into_fluid = self.in_water(world) or self.in_lava(world) or (
            self.vy > 0 and self.fluid_in_fall_path(world, next_y)
        )
        if self.vy > 0 and not fell_into_fluid:
            self.fall_distance += self.vy * dt
        self.y = next_y
        if self.collides(world):
            self.y -= self.vy * dt
            if self.vy > 0:
                self.on_ground = True
                if self.fall_distance >= 12 * TILE and not fell_into_fluid:
                    blocks_fallen = self.fall_distance / TILE
                    damage = min(75, max(5, int((blocks_fallen - 11) * 5)))
                    self.take_damage(damage)
                    self.fall_speed = self.vy
                self.fall_distance = 0
            self.vy = 0
        else:
            self.on_ground = False
        if fell_into_fluid:
            self.fall_distance = 0

        self.x = clamp(self.x, self.w / 2, world.width * TILE - self.w / 2)



class Game:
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

    def setup_buttons(self):
        cx = WIDTH // 2
        if self.state == "menu":
            self.buttons = [
                Button((cx - 150, 205, 300, 50), "Create World", "create"),
                Button((cx - 150, 270, 300, 50), "Load World", "load"),
                Button((cx - 150, 335, 300, 50), "Settings", "settings"),
                Button((cx - 150, 400, 300, 50), "Exit", "quit"),
            ]
        elif self.state == "settings":
            self.buttons = [
                Button((145, 190, 200, 48), "Left View", "view_left",
                       self.view_mode == "left"),
                Button((380, 190, 200, 48), "Normal View", "view_normal",
                       self.view_mode == "normal"),
                Button((615, 190, 200, 48), "Right View", "view_right",
                       self.view_mode == "right"),
                Button((245, 305, 190, 48), "Zoom Out", "zoom_out"),
                Button((525, 305, 190, 48), "Zoom In", "zoom_in"),
                Button((cx - 125, 360, 250, 44),
                       f"Clouds: {'On' if self.clouds_enabled else 'Off'}",
                       "toggle_clouds", self.clouds_enabled),
                Button((cx - 100, 420, 200, 44), "Back", "settings_back"),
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
                Button((515, 290, 190, 42),
                       f"Keep: {'On' if self.edit_keep_inventory else 'Off'}",
                       "toggle_edit_keep_inventory", self.edit_keep_inventory),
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
                Button((cx - 150, 125, 300, 36), "Resume", "resume"),
                Button((cx - 150, 170, 300, 36), "Save World", "pause_save"),
                Button((cx - 150, 215, 300, 36), "Edit World", "pause_edit"),
                Button((cx - 150, 260, 300, 36), "Load World", "pause_load"),
                Button((cx - 150, 305, 300, 36), "Save & Main Menu", "pause_menu"),
                Button((cx - 150, 350, 300, 36), "Settings", "pause_settings"),
                Button((cx - 150, 395, 300, 36), "Save & Exit", "pause_exit"),
                Button((cx - 150, 440, 300, 36), "Exit", "quit"),
            ]

    def world_files(self):
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        return sorted(SAVE_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)

    def world_list_label(self, path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            seed = data.get("seed", "unknown")
            return f"{data.get('name', path.stem)}  â€¢  Seed {seed}"
        except (OSError, json.JSONDecodeError):
            return f"{path.stem}  â€¢  unreadable save"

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

    def init_music(self):
        self.music_volume = 0.0
        self.music_track = None
        self.music_paths = {k: find_asset(v) for k, v in PLAINS_MUSIC.items()}
        try:
            if any(self.music_paths.values()) and not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            self.music_paths = {}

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

    def update_music(self, dt):
        """Play the song for the current screen or place in the world, looping; when it changes, the old
        song fades out and the new one fades in."""
        if not any(self.music_paths.values()):
            return
        track, target = ("worlds" if self.state in WORLD_SCREENS else "menu"), 1.0
        if self.state == "settings":  # also when opened from the pause menu
            track = "settings"
        elif self.in_world():
            track, target = plains_music_mix(self.world_tick, self.world.weather,
                                             self.player_underground())
        if self.music_track and self.music_track != track:
            target = 0.0  # fade the old song out before the next one starts
        step = MUSIC_FADE_SPEED * dt
        self.music_volume += clamp(target - self.music_volume, -step, step)
        if self.music_track and self.music_volume <= 0 and target <= 0:
            pygame.mixer.music.stop()
            self.music_track = None
        if not self.music_track and track and target > 0 and self.music_paths.get(track):
            try:
                pygame.mixer.music.load(str(self.music_paths[track]))
                pygame.mixer.music.play(loops=-1)
                self.music_track = track
            except pygame.error:
                self.music_paths[track] = None
        pygame.mixer.music.set_volume(self.music_volume)

    def is_night(self):
        return self.world_tick % DAY_CYCLE_LENGTH >= NIGHT_START

    def mobs(self):
        return (
            self.slimes, self.zombies, self.spiders,
            self.fish, self.squids, self.laroms,
        )

    def update_weather(self, dt):
        if self.state != "playing":
            return
        self.world.advance_time(dt)
        self.world_tick += dt
        self.lightning_flash = max(0, self.lightning_flash - dt)
        if self.world.weather != "thunderstorm":
            self.lightning_flash = 0
            self.lightning_bolt = []
            self.lightning_timer = random.uniform(3, 8)
            return
        self.lightning_timer -= dt
        if self.lightning_timer <= 0:
            radius = WIDTH // (2 * TILE)
            center = int(self.player.x // TILE)
            tx = random.randint(max(0, center - radius),
                                min(self.world.width - 1, center + radius))
            self.strike_lightning(tx)
            self.lightning_timer = random.uniform(3, 8)

    def strike_lightning(self, tx):
        if self.state != "playing" or self.world.weather != "thunderstorm":
            return
        tx = int(clamp(tx, 0, self.world.width - 1))
        x = tx * TILE + TILE // 2
        y = self.world.sky_surface(tx) * TILE
        self.lightning_bolt = [(x, 0)]
        for bolt_y in range(48, y, 48):
            self.lightning_bolt.append((x + random.randint(-12, 12), bolt_y))
        self.lightning_bolt.append((x, y))
        self.lightning_flash = 0.18

        def in_range(entity):
            rect = entity.rect()
            dx = max(rect.left - x, 0, x - rect.right)
            dy = max(rect.top - y, 0, y - rect.bottom)
            return math.hypot(dx, dy) <= TILE

        if in_range(self.player):
            self.player.take_damage(30)
        for group in self.mobs():
            for mob in list(group):
                if in_range(mob):
                    self.hurt_mob(group, mob, 30)

    def draw_weather(self):
        # Menu worlds stay clear; never leak a gameplay bolt or flash into menus.
        if self.state != "playing" or self.world.weather == "clear":
            return
        if self.world.weather == "thunderstorm":
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((13, 22, 43, 90))
            self.screen.blit(shade, (0, 0))
        # Whatever falls as rain elsewhere falls as snow in the snow biome.
        first = max(0, int(self.camera_x // TILE))
        last = min(self.world.width, int((self.camera_x + WIDTH) // TILE) + 1)
        for tx in range(first, last):
            ground = self.world.sky_surface(tx) * TILE - self.camera_y
            limit = min(HEIGHT, int(ground))
            if limit <= 0:
                continue
            if self.world.is_snowy(tx):
                self.draw_snow_column(tx, limit)
                continue
            for drop in range(3):
                x = int(tx * TILE + 4 + drop * 10 - self.camera_x)
                offset = int(self.world_tick * 560 + tx * 37 + drop * 71) % 96
                for y in range(offset - 96, limit, 96):
                    top, bottom = max(0, y), min(limit - 1, y + 15)
                    if bottom >= top:
                        pygame.draw.line(self.screen, (148, 192, 224),
                                         (x, top), (x, bottom))
        if self.lightning_flash > 0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((225, 237, 255, int(100 * self.lightning_flash / 0.18)))
            self.screen.blit(flash, (0, 0))
            points = [(int(x - self.camera_x), int(y - self.camera_y))
                      for x, y in self.lightning_bolt]
            if len(points) > 1:
                pygame.draw.lines(self.screen, (159, 196, 255), False, points, 5)
                pygame.draw.lines(self.screen, (248, 252, 255), False, points, 2)

    def draw_snow_column(self, tx, limit):
        for flake in range(3):
            phase = random.Random(tx * 3 + flake).randrange(9600)  # scattered, but steady
            sway = round(math.sin(self.world_tick * 1.5 + phase) * 3)
            x = int(tx * TILE + 4 + flake * 10 + sway - self.camera_x)
            size = 2 + (tx + flake) % 3
            speed = 55 + flake * 15
            offset = int(self.world_tick * speed + phase - self.camera_y) % 96
            for y in range(offset - 96, limit, 96):
                top, bottom = max(0, y), min(limit, y + size)
                if bottom > top:
                    pygame.draw.rect(self.screen, (244, 249, 255),
                                     (x, top, size, bottom - top))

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
                elif action in ("view_left", "view_normal", "view_right"):
                    self.view_mode = action.removeprefix("view_")
                    self.look_offset = {"left": -300, "normal": 0, "right": 300}[
                        self.view_mode]
                elif action == "zoom_out":
                    self.zoom_index = max(0, self.zoom_index - 1)
                elif action == "zoom_in":
                    self.zoom_index = min(len(self.zoom_levels) - 1,
                                          self.zoom_index + 1)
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
                    rng = random.Random(self.world.seed + 23)
                    for _ in range(7 if self.difficulty == "Normal" else 12):
                        tx = rng.randrange(12, self.world.width - 12)
                        ground_y = next((y for y in range(WORLD_H)
                                         if self.world.get(tx, y) in SURFACE_TILES), 24)
                        self.slimes.append(Slime(tx * TILE + 16, ground_y * TILE - 22,
                                                 self.difficulty))
            self.message = f"Saved settings for {name}"
            self.message_timer = 3
        except (OSError, json.JSONDecodeError) as exc:
            self.message = f"Could not save world settings: {exc}"
            self.message_timer = 5
        self.setup_buttons()

    def init_menu_world(self):
        self.menu_world = World("MenuBg", difficulty="Normal", hunger=False)
        self.menu_slimes = []
        self.menu_zombies = []
        self.menu_spiders = []
        self.menu_fish = []
        self.menu_squids = []
        self.menu_laroms = []

        rng = random.Random(self.menu_world.seed + 7)
        for _ in range(3):
            tx = rng.randrange(15, self.menu_world.width - 15)
            ground_y = next((y for y in range(WORLD_H) if self.menu_world.get(tx, y) in SURFACE_TILES), 24)
            self.menu_slimes.append(Slime(tx * TILE + 16, ground_y * TILE - 22, "Normal"))

        for _ in range(4):
            tx = rng.randrange(15, self.menu_world.width - 15)
            ground_y = next((y for y in range(WORLD_H) if self.menu_world.get(tx, y) in SURFACE_TILES), 24)

        for _ in range(3):
            tx = rng.randrange(15, self.menu_world.width - 15)
            cave_y = next((y for y in range(self.menu_world.surface[tx] + 7, WORLD_H - 2) if self.menu_world.get(tx, y) in SOLID_TILES and self.menu_world.get(tx, y - 1) is None), None)
            if cave_y:
                self.menu_spiders.append(Spider(tx * TILE + 16, cave_y * TILE - 20))

        water_tiles = [(x, y) for x in range(10, self.menu_world.width - 10) for y in range(WORLD_H) if self.menu_world.get(x, y) in WATER_TILES]
        if water_tiles:
            for _ in range(6):
                tx, ty = rng.choice(water_tiles)
                self.menu_fish.append(FluidMob("fish", tx * TILE + 16, ty * TILE + 16))
            for _ in range(3):
                tx, ty = rng.choice(water_tiles)
                self.menu_squids.append(FluidMob("squid", tx * TILE + 16, ty * TILE + 16))

        lava_tiles = [(x, y) for x in range(10, self.menu_world.width - 10) for y in range(WORLD_H) if self.menu_world.get(x, y) in LAVA_TILES]
        if lava_tiles:
            for _ in range(3):
                tx, ty = rng.choice(lava_tiles)
                self.menu_laroms.append(FluidMob("larom", tx * TILE + 16, ty * TILE + 16))

        self.menu_cam_x = (self.menu_world.width * TILE) / 2 - WIDTH / 2
        self.menu_cam_dir = 1

    def draw_menu(self):
        dt = 0.016
        self.menu_cam_x += self.menu_cam_dir * 28 * dt
        max_x = self.menu_world.width * TILE - WIDTH - 64
        if self.menu_cam_x <= 64:
            self.menu_cam_x = 64
            self.menu_cam_dir = 1
        elif self.menu_cam_x >= max_x:
            self.menu_cam_x = max_x
            self.menu_cam_dir = -1

        if not getattr(self, "_menu_dummy", None):
            self._menu_dummy = Player(self.menu_world, CHARACTERS[0])
        self._menu_dummy.x = -9999
        self._menu_dummy.y = -9999

        for slime in self.menu_slimes:
            if slime.on_ground:
                slime.jump_timer -= dt
                if slime.jump_timer <= 0:
                    slime.vx = random.choice((-1, 1)) * 90
                    slime.vy = -340
                    slime.jump_timer = random.uniform(0.7, 1.5)
                    slime.on_ground = False
            move_ground_mob(slime, self.menu_world, dt)

        for mob in self.menu_zombies + self.menu_spiders:
            if mob.on_ground:
                mob.jump_timer -= dt
                if mob.jump_timer <= 0:
                    mob.vx = random.choice((-1, 1)) * (58 if isinstance(mob, Zombie) else 76)
                    if hasattr(mob, "direction"):
                        mob.direction = 1 if mob.vx > 0 else -1
                    mob.vy = -300 if isinstance(mob, Zombie) else -340
                    mob.jump_timer = random.uniform(1.0, 2.2)
                    mob.on_ground = False
            move_ground_mob(mob, self.menu_world, dt)

        for mob in self.menu_fish + self.menu_squids + self.menu_laroms:
            mob.update(self.menu_world, self._menu_dummy, dt)

        real_state = (self.world, self.player, self.slimes, self.zombies, self.spiders,
                      self.fish, self.squids, self.laroms, self.inventory_open,
                      self.camera_x, self.camera_y)

        self.camera_x = self.menu_cam_x
        vis = self.menu_world.surface[max(0, int(self.menu_cam_x // TILE)):min(self.menu_world.width, int((self.menu_cam_x + WIDTH) // TILE) + 1)]; self.camera_y = (sum(vis) / len(vis)) * TILE - (HEIGHT - 48)

        self.world = self.menu_world
        self.player = self._menu_dummy
        self.slimes = self.menu_slimes
        self.zombies = self.menu_zombies
        self.spiders = self.menu_spiders
        self.fish = self.menu_fish
        self.squids = self.menu_squids
        self.laroms = self.menu_laroms
        self.inventory_open = False
        self.draw_world()

        (self.world, self.player, self.slimes, self.zombies, self.spiders,
         self.fish, self.squids, self.laroms, self.inventory_open,
         self.camera_x, self.camera_y) = real_state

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
    def draw_settings(self):
        self.screen.fill((30, 47, 57))
        pygame.draw.rect(self.screen, (25, 38, 42),
                         (WIDTH // 2 - 340, 65, 680, 410))
        pygame.draw.rect(self.screen, (145, 178, 132),
                         (WIDTH // 2 - 340, 65, 680, 410), 3)
        title = self.title_font.render("SETTINGS", True, (232, 210, 145))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))
        self.screen.blit(self.small.render("View", True, (220, 228, 220)),
                         (WIDTH // 2 - 28, 160))
        zoom_label = self.small.render(
            f"Zoom  {self.zoom_levels[self.zoom_index]:.2f}x", True,
            (220, 228, 220))
        self.screen.blit(zoom_label, zoom_label.get_rect(center=(WIDTH // 2, 277)))
        self.screen.blit(self.small.render(
            "Toggle clouds in the world view", True, (205, 218, 207)),
            (WIDTH // 2 - 115, 337))
        for button in self.buttons:
            button.draw(self.screen, self.font)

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
        self.screen.fill((30, 47, 57))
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
        self.screen.blit(self.small.render("Keep inventory on death", True, (220, 228, 220)),
                         (515, 262))
        self.screen.blit(self.small.render(
            "Changing these settings keeps the current terrain, items, and spawn point.",
            True, (206, 218, 207)), (105, 355))
        for button in self.buttons:
            button.draw(self.screen, self.font)
        if self.message_timer > 0:
            message = self.small.render(self.message, True, (255, 195, 175))
            self.screen.blit(message, message.get_rect(center=(WIDTH // 2, 475)))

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

    def world_to_screen(self, tx, ty):
        return int(tx * TILE - self.camera_x), int(ty * TILE - self.camera_y)

    def screen_to_canvas(self, pos):
        zoom = self.zoom_levels[self.zoom_index]
        offset_x = (WIDTH - WIDTH * zoom) / 2
        offset_y = (HEIGHT - HEIGHT * zoom) / 2
        return ((pos[0] - offset_x) / zoom, (pos[1] - offset_y) / zoom)

    def draw_world(self):
        display = self.screen
        self.screen = self.scene_surface
        cycle_phase = self.world_tick % DAY_CYCLE_LENGTH
        night_strength = night_strength_at(cycle_phase)
        night_sky = (18, 27, 55)
        weather = self.world.weather if self.state == "playing" else "clear"
        day_sky = WEATHER_SKY.get(weather, SKY)
        sky = tuple(int(day * (1 - night_strength) + night * night_strength)
                    for day, night in zip(day_sky, night_sky))
        self.screen.fill(sky)
        # Rain and storm clouds hide the sun.
        if weather == "clear" and (cycle_phase < DAY_LENGTH or cycle_phase >= DAY_CYCLE_LENGTH - 8):
            progress = cycle_phase / DAY_LENGTH if cycle_phase < DAY_LENGTH else 0
            celestial_x = int(80 + progress * (WIDTH - 160))
            celestial_y = int(98 + math.sin(progress * math.pi) * 55)
            opacity = 1 - night_strength
            sun = tuple(int(day * opacity + background * (1 - opacity))
                        for day, background in zip((255, 228, 115), sky))
            pygame.draw.rect(self.screen, sun, (celestial_x - 20, celestial_y - 20, 40, 40))
        if cycle_phase >= DAY_LENGTH:
            progress = (cycle_phase - DAY_LENGTH) / NIGHT_LENGTH
            celestial_x = int(80 + progress * (WIDTH - 160))
            celestial_y = int(98 + math.sin(progress * math.pi) * 55)
            opacity = night_strength
            moon = tuple(int(light * opacity + background * (1 - opacity))
                         for light, background in zip((234, 239, 222), sky))
            pygame.draw.rect(self.screen, moon, (celestial_x - 16, celestial_y - 16, 32, 32))
            pygame.draw.rect(self.screen, sky, (celestial_x + 2, celestial_y - 18, 19, 19))
            star = tuple(int(light * night_strength + background * (1 - night_strength))
                         for light, background in zip((221, 229, 239), sky))
            for index in range(24):
                star_x = (index * 197 + 31) % WIDTH
                star_y = (index * 83 + 17) % 175
                pygame.draw.circle(self.screen, star,
                                   (star_x, star_y), 1 if index % 3 else 2)
        if self.clouds_enabled:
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
                if tile is None:
                    background = self.world.backgrounds.get((tx, ty))
                    if background == "dirt":
                        pygame.draw.rect(self.screen, (76, 51, 37), rect)
                        pygame.draw.line(self.screen, (97, 66, 45),
                                         (sx + 5, sy + 9), (sx + 26, sy + 9), 2)
                        pygame.draw.circle(self.screen, (54, 41, 34),
                                           (sx + 10, sy + 22), 2)
                        pygame.draw.rect(self.screen, (48, 39, 34), rect, 1)
                    elif (background == "cave"
                          or ty >= self.world.surface[tx] + CAVE_BACKGROUND_DEPTH):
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
                elif tile == "snow":
                    pygame.draw.rect(self.screen, (250, 253, 255), (sx, sy, TILE, 8))
                    pygame.draw.rect(self.screen, (201, 216, 230), (sx + 6, sy + 15, 5, 4))
                    pygame.draw.rect(self.screen, (201, 216, 230), (sx + 19, sy + 22, 6, 4))
                elif tile == "ice":
                    pygame.draw.rect(self.screen, (196, 231, 248), (sx, sy, TILE, 5))
                    pygame.draw.line(self.screen, (222, 244, 254),
                                     (sx + 6, sy + 19), (sx + 14, sy + 11), 2)
                    pygame.draw.line(self.screen, (110, 172, 212),
                                     (sx + 17, sy + 26), (sx + 26, sy + 17), 2)
                elif tile == "dirt":
                    pygame.draw.rect(self.screen, (95, 63, 38), (sx + 7, sy + 9, 5, 5))
                elif tile == "stone":
                    pygame.draw.rect(self.screen, (145, 149, 151), (sx + 5, sy + 7, 7, 4))
                elif tile == "wood":
                    pygame.draw.line(self.screen, (92, 59, 34), (sx + 8, sy), (sx + 8, sy + TILE), 3)
                elif tile == "leaf":
                    pygame.draw.circle(self.screen, (76, 145, 67), (sx + 16, sy + 16), 7)
                    if self.world.is_snowy(tx) and self.world.get(tx, ty - 1) is None:
                        pygame.draw.rect(self.screen, (250, 253, 255), (sx, sy, TILE, 8))
                elif tile in ORE_TILES:
                    for ox, oy in ((8, 9), (21, 21), (15, 13)):
                        pygame.draw.circle(self.screen, COLORS[tile], (sx + ox, sy + oy), 4)
                elif tile == "deepslate":
                    pygame.draw.line(self.screen, (87, 94, 103), (sx + 5, sy + 9), (sx + 25, sy + 7), 2)
                    pygame.draw.line(self.screen, (46, 52, 60), (sx + 8, sy + 23), (sx + 27, sy + 20), 2)
                elif tile in FLUID_TILES:
                    fluid_phase = int(self.world_tick * 10 + tx * 3 + ty * 5) % TILE
                    if tile in ("flowing_water", "flowing_lava"):
                        streak_color = ((155, 221, 241) if tile == "flowing_water"
                                        else (255, 204, 76))
                        for offset in (fluid_phase, (fluid_phase + TILE // 2) % TILE):
                            streak_y = sy + offset
                            if streak_y < sy + TILE:
                                pygame.draw.line(self.screen, streak_color,
                                                 (sx + 7, streak_y), (sx + 14, streak_y), 3)
                            else:
                                pygame.draw.line(self.screen, streak_color,
                                                 (sx + 7, sy), (sx + 14, sy), 3)
                    else:
                        ripple_y = sy + 7 + fluid_phase % 18
                        ripple_color = ((121, 205, 235) if tile == "water"
                                        else (255, 188, 71))
                        pygame.draw.line(self.screen, ripple_color,
                                         (sx + 4, ripple_y), (sx + 14, ripple_y), 2)
                        shadow_color = ((31, 102, 166) if tile == "water"
                                        else (161, 52, 18))
                        pygame.draw.line(self.screen, shadow_color,
                                         (sx + 18, sy + (fluid_phase + 10) % TILE),
                                         (sx + 27, sy + (fluid_phase + 10) % TILE), 2)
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
                if self.mining_target == (tx, ty) and self.mining_duration:
                    progress = clamp(self.mining_elapsed / self.mining_duration, 0, 1)
                    cracks = (
                        ((sx + 15, sy + 1), (sx + 13, sy + 10), (sx + 19, sy + 15),
                         (sx + 16, sy + 22)),
                        ((sx + 13, sy + 10), (sx + 5, sy + 14), (sx + 3, sy + 21)),
                        ((sx + 19, sy + 15), (sx + 26, sy + 13), (sx + 29, sy + 20)),
                        ((sx + 16, sy + 22), (sx + 11, sy + 29)),
                        ((sx + 19, sy + 15), (sx + 21, sy + 25), (sx + 27, sy + 29)),
                    )
                    crack_count = min(len(cracks), 1 + int(progress * len(cracks)))
                    for crack in cracks[:crack_count]:
                        pygame.draw.lines(self.screen, (35, 36, 34), False, crack, 2)
                        highlight = [(x + 1, y + 1) for x, y in crack]
                        pygame.draw.lines(self.screen, (205, 200, 180), False,
                                          highlight, 1)
                pygame.draw.rect(self.screen, (0, 0, 0), rect, 1)

        for particle in self.mining_particles:
            sx = int(particle["x"] - self.camera_x)
            sy = int(particle["y"] - self.camera_y)
            size = max(2, min(5, int(2 + particle["life"] * 5)))
            pygame.draw.rect(self.screen, particle["color"], (sx, sy, size, size))
            pygame.draw.rect(self.screen, (35, 38, 38), (sx, sy, size, size), 1)

        self.draw_decorations()

        px = int(self.player.x - self.camera_x)
        walk = math.sin(self.player.walk_time) if abs(self.player.vx) > 0 else 0
        bob = abs(walk) * 2
        py = int(self.player.y - self.camera_y - bob)
        char = self.player.character
        pygame.draw.rect(self.screen, (60, 67, 55), (px - 17, py + 42, 34, 7))
        leg_swing = int(walk * 4)
        pygame.draw.rect(self.screen, (52, 65, 81),
                         (px - 10 + leg_swing, py + 35, 8, 12))
        pygame.draw.rect(self.screen, (52, 65, 81),
                         (px + 2 - leg_swing, py + 35, 8, 12))
        pygame.draw.rect(self.screen, char["color"], (px - 12, py + 13, 24, 24))
        pygame.draw.rect(self.screen, tuple(max(0, c - 28) for c in char["color"]),
                         (px + 6, py + 13, 6, 24))
        if self.player.armor:
            pygame.draw.rect(self.screen, COLORS[self.player.armor],
                             (px - 13, py + 17, 26, 19))
        if self.player.attack_animation_timer > 0:
            progress = 1 - self.player.attack_animation_timer / self.player.attack_animation_duration
            swing = -1.1 + progress * 2.2
            direction = self.player.attack_direction
            shoulder = (px + direction * 8, py + 25)
            hand = (int(shoulder[0] + direction * math.cos(swing) * 28),
                    int(shoulder[1] + math.sin(swing) * 23))
            pygame.draw.line(self.screen, (76, 52, 39), shoulder, hand, 10)
            pygame.draw.line(self.screen, (221, 178, 135), shoulder, hand, 7)
            blade_end = (hand[0] + direction * 16, hand[1] - 4)
            pygame.draw.line(self.screen, (216, 224, 214), hand, blade_end, 4)
            arc_rect = pygame.Rect(px + 4, py + 2, 52, 48)
            if direction < 0:
                arc_rect.x = px - 56
                arc_start = math.pi - (swing + 0.85)
                arc_end = math.pi - swing
            else:
                arc_start = swing
                arc_end = swing + 0.85
            pygame.draw.arc(self.screen, (255, 229, 143), arc_rect,
                            arc_start, arc_end, 4)
        else:
            pygame.draw.rect(self.screen, (221, 178, 135),
                             (px + (10 if self.player.facing > 0 else -13),
                              py + 19 + leg_swing, 6, 14))
        pygame.draw.rect(self.screen, (221, 178, 135), (px - 10, py + 1, 20, 12))
        pygame.draw.rect(self.screen, (79, 53, 38), (px - 11, py, 22, 4))
        eye_x = px + (4 if self.player.facing > 0 else -4)
        pygame.draw.rect(self.screen, (48, 53, 60), (eye_x, py + 7, 3, 3))

        for slime in self.slimes:
            sx = int(slime.x - self.camera_x)
            sy = int(slime.y - self.camera_y)
            pygame.draw.rect(self.screen, (44, 104, 57), (sx - 15, sy + 15, 30, 7))
            pygame.draw.rect(self.screen, (73, 185, 97), (sx - 13, sy + 2, 26, 19))
            pygame.draw.rect(self.screen, (137, 230, 143), (sx - 8, sy + 5, 8, 4))
            pygame.draw.rect(self.screen, (35, 73, 46), (sx - 5, sy + 11, 3, 3))
            pygame.draw.rect(self.screen, (35, 73, 46), (sx + 3, sy + 11, 3, 3))
        for zombie in self.zombies:
            zx = int(zombie.x - self.camera_x)
            zy = int(zombie.y - self.camera_y)
            pygame.draw.rect(self.screen, (55, 62, 49), (zx - 14, zy + 42, 28, 8))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx - 9, zy + 2, 18, 19))
            pygame.draw.rect(self.screen, (69, 106, 66), (zx - 11, zy + 19, 22, 18))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx - 16, zy + 20, 6, 16))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx + 10, zy + 20, 6, 16))
            pygame.draw.rect(self.screen, (57, 78, 60), (zx - 9, zy + 37, 7, 8))
            pygame.draw.rect(self.screen, (57, 78, 60), (zx + 2, zy + 37, 7, 8))
            pygame.draw.rect(self.screen, (192, 217, 171), (zx - 5, zy + 9, 3, 3))
            pygame.draw.rect(self.screen, (192, 217, 171), (zx + 3, zy + 9, 3, 3))

        for spider in self.spiders:
            sx = int(spider.x - self.camera_x)
            sy = int(spider.y - self.camera_y)
            for side in (-1, 1):
                for leg in range(4):
                    anchor = (sx + side * 7, sy + 8)
                    knee = (sx + side * (13 + leg * 2),
                            sy + 3 + leg * 4)
                    foot = (sx + side * (20 + leg * 3),
                            sy + 1 + leg * 6)
                    pygame.draw.line(self.screen, (48, 37, 35),
                                     anchor, knee, 3)
                    pygame.draw.line(self.screen, (48, 37, 35),
                                     knee, foot, 3)
            pygame.draw.rect(self.screen, (37, 30, 32),
                             (sx - 10, sy + 5, 20, 12))
            head_x = sx + spider.direction * 9
            pygame.draw.rect(self.screen, (55, 42, 43),
                             (head_x - 5, sy + 3, 10, 10))
            eye_x = head_x + spider.direction * 2
            pygame.draw.rect(self.screen, (238, 76, 62),
                             (eye_x - 3, sy + 6, 2, 2))
            pygame.draw.rect(self.screen, (238, 76, 62),
                             (eye_x + 2, sy + 6, 2, 2))

        for group in (self.fish, self.squids, self.laroms):
            for mob in group:
                mx = int(mob.x - self.camera_x)
                my = int(mob.y - self.camera_y)
                if mob.kind == "fish":
                    pygame.draw.rect(self.screen, (236, 150, 73), (mx - 10, my - 6, 18, 12))
                    pygame.draw.rect(self.screen, (218, 112, 62), (mx + 7, my - 3, 8, 7))
                    pygame.draw.rect(self.screen, (34, 43, 48), (mx - 4, my - 2, 3, 3))
                elif mob.kind == "squid":
                    pygame.draw.rect(self.screen, (134, 128, 200), (mx - 10, my - 9, 20, 15))
                    for tentacle in range(-2, 3):
                        pygame.draw.rect(self.screen, (169, 158, 220),
                                         (mx + tentacle * 3, my + 5, 3, 8))
                    pygame.draw.rect(self.screen, (241, 238, 221), (mx - 5, my - 3, 3, 3))
                    pygame.draw.rect(self.screen, (241, 238, 221), (mx + 2, my - 3, 3, 3))
                else:
                    pygame.draw.rect(self.screen, (201, 67, 38), (mx - 11, my - 8, 22, 17))
                    pygame.draw.rect(self.screen, (238, 126, 46), (mx - 6, my - 13, 7, 6))
                    pygame.draw.rect(self.screen, (255, 222, 113), (mx - 5, my - 3, 3, 3))
                    pygame.draw.rect(self.screen, (255, 222, 113), (mx + 2, my - 3, 3, 3))

        for group in self.mobs():
            for mob in group:
                self.draw_mob_health_bar(mob)

        if night_strength:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((8, 13, 35, int(130 * night_strength)))
            self.screen.blit(shade, (0, 0))
        self.draw_weather()
        self.draw_hud()
        if self.inventory_open:
            self.draw_inventory()
        scene = self.screen
        self.screen = display
        zoom = self.zoom_levels[self.zoom_index]
        if zoom == 1:
            self.screen.blit(scene, (0, 0))
        else:
            self.screen.fill((18, 27, 35))
            scaled_size = (max(1, int(WIDTH * zoom)), max(1, int(HEIGHT * zoom)))
            scaled = pygame.transform.scale(scene, scaled_size)
            self.screen.blit(scaled, ((WIDTH - scaled_size[0]) // 2,
                                      (HEIGHT - scaled_size[1]) // 2))

    def draw_mob_health_bar(self, mob):
        if mob.health >= mob.max_health:
            return
        rect = mob.rect()
        width, height = max(30, rect.width + 8), 5
        x = int(rect.centerx - self.camera_x - width / 2)
        y = int(rect.top - self.camera_y - height - 4)
        ratio = clamp(mob.health / mob.max_health, 0, 1)
        color = (80, 196, 91) if ratio > 0.6 else (
            (230, 183, 62) if ratio > 0.3 else (216, 65, 58)
        )
        pygame.draw.rect(self.screen, (25, 30, 31),
                         (x - 1, y - 1, width + 2, height + 2))
        if ratio > 0:
            pygame.draw.rect(self.screen, color,
                             (x, y, int(width * ratio), height))
        pygame.draw.rect(self.screen, (225, 230, 224),
                         (x - 1, y - 1, width + 2, height + 2), 1)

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
                pygame.draw.rect(self.screen, (48, 113, 48),
                                 (base_x - 3, base_y - 12, 3, 12))
                petal = (238, 216, 111) if tx % 2 else (226, 130, 123)
                pygame.draw.rect(self.screen, petal, (base_x - 6, base_y - 18, 8, 7))
                pygame.draw.rect(self.screen, (248, 231, 173),
                                 (base_x - 3, base_y - 16, 3, 3))
            elif detail < 9:
                pygame.draw.rect(self.screen, (67, 151, 59), (sx + 3, sy - 7, 13, 8))
                pygame.draw.rect(self.screen, (83, 171, 69), (sx + 15, sy - 5, 14, 7))
            elif detail == 10:
                pygame.draw.rect(self.screen, (133, 115, 87), (sx + 6, sy - 5, 20, 7))
                pygame.draw.rect(self.screen, (162, 146, 111), (sx + 10, sy - 7, 11, 6))

    def item_icon(self, item, rect, muted=False):
        if not item:
            return
        color = COLORS.get(item, (210, 210, 210))
        if muted:
            color = tuple(max(48, channel // 3) for channel in color)
        icon = pygame.Rect(rect.x + 13, rect.y + 10, 25, 25)
        pygame.draw.rect(self.screen, color, icon, border_radius=4)
        pygame.draw.rect(self.screen, tuple(max(0, c - 35) for c in color),
                         icon, 2, border_radius=4)
        detail = tuple(min(255, channel + 45) for channel in color)
        shadow = tuple(max(0, channel - 50) for channel in color)
        if item in PICKAXE_TIERS:
            pygame.draw.line(self.screen, (104, 73, 48),
                             (icon.left + 6, icon.bottom - 4),
                             (icon.right - 5, icon.top + 6), 4)
            pygame.draw.line(self.screen, detail,
                             (icon.left + 4, icon.top + 8),
                             (icon.right - 3, icon.top + 5), 5)
        elif item in ARMOR_PROTECTION:
            pygame.draw.polygon(self.screen, detail, (
                (icon.centerx, icon.top + 4), (icon.right - 4, icon.top + 8),
                (icon.right - 6, icon.bottom - 7), (icon.centerx, icon.bottom - 3),
                (icon.left + 6, icon.bottom - 7), (icon.left + 4, icon.top + 8),
            ))
            pygame.draw.line(self.screen, shadow,
                             (icon.centerx, icon.top + 7),
                             (icon.centerx, icon.bottom - 6), 2)
        elif item in ("fish", "squid", "larom"):
            pygame.draw.ellipse(self.screen, detail,
                                (icon.left + 4, icon.top + 7, 16, 11))
            pygame.draw.polygon(self.screen, shadow, (
                (icon.right - 6, icon.centery),
                (icon.right - 2, icon.top + 6),
                (icon.right - 2, icon.bottom - 6),
            ))
            pygame.draw.circle(self.screen, (245, 240, 218),
                               (icon.left + 9, icon.centery), 2)
        elif item == "apple":
            pygame.draw.circle(self.screen, detail, (icon.centerx, icon.centery + 2), 8)
            pygame.draw.line(self.screen, shadow, (icon.centerx, icon.top + 7),
                             (icon.centerx + 2, icon.top + 3), 2)
            pygame.draw.ellipse(self.screen, (113, 180, 83),
                                (icon.centerx + 1, icon.top + 3, 8, 4))
        elif item in ("wood", "planks", "workbench"):
            for offset in (7, 14, 21):
                pygame.draw.line(self.screen, shadow,
                                 (icon.left + 3, icon.top + offset),
                                 (icon.right - 3, icon.top + offset), 2)
        elif item == "leaf":
            for point in ((8, 8), (17, 7), (11, 16), (19, 17)):
                pygame.draw.circle(self.screen, detail,
                                   (icon.left + point[0], icon.top + point[1]), 3)
        elif item == "torch":
            pygame.draw.line(self.screen, shadow,
                             (icon.centerx, icon.bottom - 4),
                             (icon.centerx, icon.top + 9), 4)
            pygame.draw.polygon(self.screen, (255, 224, 112), (
                (icon.centerx, icon.top + 2), (icon.centerx + 5, icon.top + 10),
                (icon.centerx, icon.top + 13), (icon.centerx - 4, icon.top + 9),
            ))
        elif item == "stick":
            pygame.draw.line(self.screen, detail,
                             (icon.left + 6, icon.bottom - 5),
                             (icon.right - 5, icon.top + 5), 4)
        elif item in ORE_TILES or item == "coal":
            for ox, oy in ((8, 8), (17, 10), (12, 17), (19, 19)):
                pygame.draw.circle(self.screen, detail,
                                   (icon.left + ox, icon.top + oy), 2)
        elif item in ("stone", "deepslate", "dirt", "sand", "snow", "ice"):
            pygame.draw.line(self.screen, detail, (icon.left + 5, icon.top + 8),
                             (icon.right - 5, icon.top + 8), 2)
            pygame.draw.line(self.screen, shadow, (icon.left + 5, icon.bottom - 8),
                             (icon.right - 5, icon.bottom - 8), 2)
        elif item == "bed":
            pygame.draw.rect(self.screen, detail,
                             (icon.left + 4, icon.centery, 17, 6), border_radius=2)
            pygame.draw.rect(self.screen, (240, 220, 184),
                             (icon.left + 5, icon.centery - 4, 7, 5), border_radius=2)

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
        if self.state != "playing":
            return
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
        if self.player.regeneration_timer > 0:
            effect = pygame.Rect(WIDTH - 222, 14, 208, 52)
            pygame.draw.rect(self.screen, (30, 48, 42), effect, border_radius=8)
            pygame.draw.rect(self.screen, (124, 191, 131), effect, 2, border_radius=8)
            level = self.small.render("1", True, (255, 255, 255))
            pygame.draw.circle(self.screen, (85, 151, 94), (effect.x + 24, effect.y + 26), 15)
            self.screen.blit(level, level.get_rect(center=(effect.x + 24, effect.y + 26)))
            name = self.small.render("Regeneration", True, (231, 245, 220))
            detail = self.small.render(
                f"+{int(FOOD_REGEN_RATE)} HP/s  "
                f"{math.ceil(self.player.regeneration_timer)}s",
                True, (190, 219, 190))
            self.screen.blit(name, (effect.x + 48, effect.y + 7))
            self.screen.blit(detail, (effect.x + 48, effect.y + 28))
        if self.player.underwater_timer > 0:
            effect = pygame.Rect(WIDTH - 222, 72, 208, 52)
            drowning = self.player.underwater_timer >= DROWNING_GRACE_PERIOD
            pygame.draw.rect(self.screen, (48, 39, 43) if drowning else (34, 48, 56),
                             effect, border_radius=8)
            pygame.draw.rect(self.screen, (199, 101, 100) if drowning else (111, 174, 202),
                             effect, 2, border_radius=8)
            if drowning:
                count = int(self.player.underwater_timer - DROWNING_GRACE_PERIOD) + 1
                name_text = "Drowning"
                detail_text = f"-{int(DROWNING_DAMAGE_RATE)} HP/s"
            else:
                count = math.ceil(DROWNING_GRACE_PERIOD - self.player.underwater_timer)
                name_text = "Underwater"
                detail_text = f"Drown in {count}s"
            badge = self.small.render(str(count), True, (255, 255, 255))
            badge_color = (164, 73, 77) if drowning else (69, 117, 139)
            pygame.draw.circle(self.screen, badge_color, (effect.x + 24, effect.y + 26), 15)
            self.screen.blit(badge, badge.get_rect(center=(effect.x + 24, effect.y + 26)))
            name = self.small.render(name_text, True, (245, 231, 228))
            detail = self.small.render(detail_text, True, (222, 200, 197))
            self.screen.blit(name, (effect.x + 48, effect.y + 7))
            self.screen.blit(detail, (effect.x + 48, effect.y + 28))
        if self.player.lava_timer > 0:
            effect = pygame.Rect(WIDTH - 222, 130, 208, 52)
            pygame.draw.rect(self.screen, (67, 37, 28), effect, border_radius=8)
            pygame.draw.rect(self.screen, (235, 119, 54), effect, 2, border_radius=8)
            count = int(self.player.lava_timer) + 1
            pygame.draw.circle(self.screen, (186, 72, 39),
                               (effect.x + 24, effect.y + 26), 15)
            badge = self.small.render(str(count), True, (255, 255, 255))
            self.screen.blit(badge, badge.get_rect(center=(effect.x + 24, effect.y + 26)))
            self.screen.blit(self.small.render("Lava", True, (255, 224, 207)),
                             (effect.x + 48, effect.y + 7))
            self.screen.blit(self.small.render(f"-{int(LAVA_DAMAGE_RATE)} HP/s",
                                               True, (246, 184, 145)),
                             (effect.x + 48, effect.y + 28))
        status = pygame.Rect(14, 89, 190, 30)
        pygame.draw.rect(self.screen, (30, 38, 44), status, border_radius=7)
        is_night = self.is_night()
        indicator = (232, 224, 167) if is_night else (255, 219, 102)
        pygame.draw.circle(self.screen, indicator, (29, 104), 7)
        if is_night:
            pygame.draw.circle(self.screen, (30, 38, 44), (33, 101), 6)
        status_text = "Night" if is_night else "Day"
        if self.player.armor:
            status_text += f"  â€¢  {self.player.armor.replace('_', ' ').title()}"
        self.screen.blit(self.small.render(status_text, True, (242, 240, 218)),
                         (43, 95))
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
        hint = self.small.render(
            "Fixed item slots â€¢ hover for names â€¢ Enter near a workbench to craft",
                                 True, (210, 218, 207))
        self.screen.blit(hint, (100, 83))

        self.screen.blit(self.small.render("ITEM SLOTS", True, (219, 228, 213)), (100, 119))
        slot_size, column_gap, row_gap, columns = 52, 8, 4, 6
        mouse_pos = tuple(map(int, self.screen_to_canvas(pygame.mouse.get_pos())))
        hovered_item = None
        for index, item in enumerate(ITEMS):
            x = 100 + (index % columns) * (slot_size + column_gap)
            y = 145 + (index // columns) * (slot_size + row_gap)
            rect = pygame.Rect(x, y, slot_size, slot_size)
            pygame.draw.rect(self.screen, (57, 68, 68), rect, border_radius=5)
            pygame.draw.rect(self.screen, (123, 137, 125), rect, 2, border_radius=5)
            count = self.player.inventory.get(item, 0)
            self.item_icon(item, rect, muted=not count)
            if count:
                count_label = self.small.render(str(count), True, (255, 255, 255))
                count_rect = count_label.get_rect(topright=(rect.right - 3, rect.top + 2))
                pygame.draw.rect(self.screen, (30, 37, 37), count_rect.inflate(4, 2),
                                 border_radius=4)
                self.screen.blit(count_label, count_rect)
            if rect.collidepoint(mouse_pos):
                hovered_item = item

        details_panel = pygame.Rect(100, 422, 352, 72)
        pygame.draw.rect(self.screen, (34, 43, 44), details_panel)
        pygame.draw.rect(self.screen, (123, 137, 125), details_panel, 1)
        details_item = hovered_item or self.inventory_selected_item
        self.screen.blit(self.tiny.render("ITEM DETAILS", True, (219, 228, 213)),
                         (108, 426))
        if details_item:
            item_name = ITEM_SLOT_LABELS.get(details_item, details_item.title())
            count = self.player.inventory.get(details_item, 0)
            self.screen.blit(self.small.render(
                f"{item_name} â€¢ {count} IN PACK", True, (248, 241, 216)),
                (108, 438))
            description = ITEM_DESCRIPTIONS.get(
                details_item, "A useful item for survival and crafting.")
            self.screen.blit(self.tiny.render(description, True, (210, 218, 207)),
                             (108, 456))
        else:
            self.screen.blit(self.tiny.render(
                "HOVER OVER OR SELECT AN ITEM", True, (176, 190, 178)),
                (108, 450))
        if self.inventory_message:
            self.screen.blit(self.tiny.render(
                self.inventory_message, True, (242, 235, 205)), (108, 477))
        pygame.draw.line(self.screen, (112, 124, 112), (490, 116), (490, 475), 2)
        crafting_title = "WORKBENCH" if self.workbench_open else "HAND CRAFTING"
        self.screen.blit(self.small.render(crafting_title, True, (219, 228, 213)),
                         (515, 119))
        for row, (index, (name, output, costs, amount)) in enumerate(
                self.visible_recipes()):
            rect = pygame.Rect(515, 145 + row * CRAFTING_ROW_HEIGHT, 340, 36)
            can_make = all(self.player.inventory[item] >= count for item, count in costs.items())
            color = (72, 111, 77) if can_make else (54, 61, 61)
            pygame.draw.rect(self.screen, color, rect, border_radius=6)
            pygame.draw.rect(self.screen, (121, 139, 119), rect, 1, border_radius=6)
            self.item_icon(output, pygame.Rect(rect.x + 2, rect.y + 1, 34, 34))
            text = self.small.render(f"{name}  ({self.recipe_costs(costs)})",
                                      True, (244, 241, 221) if can_make else (154, 163, 153))
            self.screen.blit(text, (rect.x + 44, rect.y + 11))
        recipe_count = len(RECIPES) if self.workbench_open else len(HANDCRAFT_OUTPUTS)
        if recipe_count > CRAFTING_VISIBLE_ROWS:
            first = self.crafting_scroll + 1
            last = min(recipe_count, first + CRAFTING_VISIBLE_ROWS - 1)
            self.screen.blit(self.tiny.render(
                f"WHEEL TO SCROLL {first}-{last}/{recipe_count}", True,
                (183, 197, 182)), (515, 466))
        if not self.workbench_open:
            note = self.small.render("Place a workbench, then press Enter.",
                                     True, (224, 206, 145))
            self.screen.blit(note, (515, 481))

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

    def recipe_costs(self, costs):
        return " + ".join(f"{count} {item.replace('_', ' ')}" for item, count in costs.items())

    def draw_tooltip(self, text, pos):
        label = self.small.render(text, True, (255, 250, 225))
        rect = label.get_rect(topleft=(min(pos[0] + 12, WIDTH - label.get_width() - 16),
                                       min(pos[1] + 12, HEIGHT - label.get_height() - 14)))
        pygame.draw.rect(self.screen, (24, 29, 30), rect.inflate(12, 8), border_radius=4)
        pygame.draw.rect(self.screen, (207, 198, 155), rect.inflate(12, 8), 1, border_radius=4)
        self.screen.blit(label, rect)

    def visible_recipes(self):
        recipes = [
            (index, recipe)
            for index, recipe in enumerate(RECIPES)
            if self.workbench_open or recipe[1] in HANDCRAFT_OUTPUTS
        ]
        maximum_scroll = max(0, len(recipes) - CRAFTING_VISIBLE_ROWS)
        self.crafting_scroll = clamp(self.crafting_scroll, 0, maximum_scroll)
        return recipes[self.crafting_scroll:
                       self.crafting_scroll + CRAFTING_VISIBLE_ROWS]

    def craft(self, recipe_index):
        name, output, costs, amount = RECIPES[recipe_index]
        if output not in HANDCRAFT_OUTPUTS and not self.workbench_open:
            self.message = "Use a placed workbench to craft this"
            self.message_timer = 2
            return
        if not all(self.player.inventory[item] >= count for item, count in costs.items()):
            self.message = "Not enough materials"
            self.message_timer = 2
            return
        for item, count in costs.items():
            self.player.inventory[item] -= count
        self.player.inventory[output] += amount
        if output not in ARMOR_PROTECTION:
            self.assign_hotbar(output)
        self.message = f"Crafted {name}"
        self.inventory_message = self.message
        self.message_timer = 2

    def nearby_workbench(self):
        center_x = int(self.player.x // TILE)
        center_y = int((self.player.y + self.player.h / 2) // TILE)
        workbenches = []
        for tx in range(max(0, center_x - 3), min(self.world.width, center_x + 4)):
            for ty in range(max(0, center_y - 3), min(WORLD_H, center_y + 4)):
                if self.world.get(tx, ty) != "workbench":
                    continue
                distance = math.hypot(
                    tx * TILE + TILE / 2 - self.player.x,
                    ty * TILE + TILE / 2 - (self.player.y + self.player.h / 2),
                )
                if distance <= 3 * TILE and not self.blocking_tile_on_path(tx, ty):
                    workbenches.append((distance, tx, ty))
        return min(workbenches)[1:] if workbenches else None

    def interact_with_workbench(self):
        if self.workbench_open:
            self.workbench_open = False
            self.inventory_open = False
            self.crafting_scroll = 0
            return
        if not self.nearby_workbench():
            self.message = "Place a workbench nearby to craft advanced items"
            self.message_timer = 2
            return
        self.workbench_open = True
        self.inventory_open = True
        self.crafting_scroll = 0
        self.inventory_message = "Workbench open; press Enter to close"

    def assign_hotbar(self, item):
        if item not in self.player.hotbar:
            for index, existing in enumerate(self.player.hotbar):
                if not existing:
                    self.player.hotbar[index] = item
                    if index == self.player.selected_slot:
                        self.player.selected = item
                    break

    def refresh_hotbar(self):
        for index, item in enumerate(self.player.hotbar):
            if item and self.player.inventory.get(item, 0) <= 0:
                self.player.hotbar[index] = ""
        self.player.selected = self.player.hotbar[self.player.selected_slot] or None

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

    def mine_or_place(self, world_mouse, place):
        tx = int(world_mouse[0] // TILE)
        ty = int(world_mouse[1] // TILE)
        if not (0 <= tx < self.world.width and 0 <= ty < WORLD_H):
            return
        if not place:
            tile = self.world.get(tx, ty)
            if tile and tile != "bedrock" and tile not in FLUID_TILES:
                target = self.reachable_mining_block(tx, ty)
                if not target:
                    self.message = "A wall blocks your reach"
                    self.message_timer = 1.5
                    return
                tx, ty = target
        if not place and not self.within_mining_reach(tx, ty):
            self.message = "Too far away"
            self.message_timer = 1.5
            return
        if place and math.hypot(
                tx * TILE + TILE / 2 - self.player.x,
                ty * TILE + TILE / 2 - (self.player.y + self.player.h / 2),
        ) > 5 * TILE:
            self.message = "Too far away"
            self.message_timer = 1.5
            return
        if place:
            tile = self.player.selected
            placeable = {"dirt", "stone", "deepslate", "wood", "leaf", "sand", "snow", "ice",
                         "planks", "workbench", "torch", "bed"}
            destination = self.world.get(tx, ty)
            if (tile in placeable and self.player.inventory[tile] > 0
                    and (destination is None or destination in FLUID_TILES)):
                target = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
                if not target.colliderect(self.player.rect()):
                    self.world.set(tx, ty, tile)
                    self.player.inventory[tile] -= 1
        else:
            tile = self.world.get(tx, ty)
            if tile == "bedrock":
                self.message = "Bedrock blocks your reach"
                self.message_timer = 1.5
                return
            if tile and tile != "bedrock" and tile not in FLUID_TILES:
                required = MINING_REQUIREMENTS.get(tile)
                can_collect = (
                    not required
                    or PICKAXE_TIERS.get(self.player.selected, 0)
                    >= PICKAXE_TIERS[required]
                )
                self.spawn_mining_particles(tx, ty, tile)
                if tile == "bed" and self.world.spawn == [tx, ty]:
                    self.world.spawn = None
                self.world.set(tx, ty, None)
                background = MINED_BACKGROUNDS.get(tile)
                if background:
                    self.world.backgrounds[(tx, ty)] = background
                drop = "dirt" if tile == "grass" else tile
                if can_collect and drop in self.player.inventory:
                    self.player.inventory[drop] += 1
                    self.assign_hotbar(drop)
                    self.message = f"+1 {drop.replace('_', ' ')}"
                    self.message_timer = 1.2
                elif required:
                    self.message = (
                        f"Needs a {required.replace('_', ' ')} to collect "
                        f"{drop.replace('_', ' ')}"
                    )
                    self.message_timer = 2
                if tile == "leaf" and random.random() < 0.06:
                    self.player.inventory["apple"] += 1
                    self.assign_hotbar("apple")

    def within_mining_reach(self, tx, ty):
        center_x = tx * TILE + TILE / 2
        center_y = ty * TILE + TILE / 2
        player_center_y = self.player.y + self.player.h / 2
        return math.hypot(center_x - self.player.x,
                          center_y - player_center_y) <= 5 * TILE

    def mining_time(self, tile):
        hardness = {
            "grass": 0.32, "dirt": 0.32, "sand": 0.24, "leaf": 0,
            "snow": 0.24, "ice": 0.6,
            "wood": 1.0, "planks": 0.55, "workbench": 0.75, "bed": 0.45,
            "stone": 1.35, "deepslate": 2.2, "coal": 1.4, "copper": 1.75,
            "iron": 1.85, "diamond": 2.6, "torch": 0.1,
        }.get(tile, 0.5)
        tier = PICKAXE_TIERS.get(self.player.selected, 0)
        if tier:
            hardness *= max(0.45, 1 - tier * 0.16)
        return hardness

    def begin_mining(self, world_mouse):
        tx, ty = int(world_mouse[0] // TILE), int(world_mouse[1] // TILE)
        tile = self.world.get(tx, ty)
        if not tile or tile == "bedrock" or tile in FLUID_TILES:
            self.reset_mining()
            return
        target = self.reachable_mining_block(tx, ty)
        if target:
            tx, ty = target
            tile = self.world.get(tx, ty)
        else:
            self.message = "A wall blocks your reach"
            self.message_timer = 1.5
            self.mining_blocked_until_release = True
            self.reset_mining()
            return
        if tile == "bedrock":
            self.message = "Bedrock blocks your reach"
            self.message_timer = 1.5
            self.mining_blocked_until_release = True
            self.reset_mining()
            return
        if not self.within_mining_reach(tx, ty):
            self.message = "Too far away"
            self.message_timer = 1.5
            self.reset_mining()
            return
        if self.mining_target != (tx, ty) or self.mining_tool != self.player.selected:
            self.mining_target = (tx, ty)
            self.mining_elapsed = 0
            self.mining_duration = self.mining_time(tile)
            self.mining_tool = self.player.selected

    def blocking_tile_on_path(self, tx, ty):
        start_x = self.player.x
        start_y = self.player.y + self.player.h / 2
        end_x = tx * TILE + TILE / 2
        end_y = ty * TILE + TILE / 2
        distance = math.hypot(end_x - start_x, end_y - start_y)
        steps = max(1, math.ceil(distance / (TILE / 8)))
        for step in range(1, steps):
            fraction = step / steps
            x = int((start_x + (end_x - start_x) * fraction) // TILE)
            y = int((start_y + (end_y - start_y) * fraction) // TILE)
            if (x, y) != (tx, ty) and self.world.get(x, y) in SOLID_TILES:
                return x, y
        return None

    def reachable_mining_block(self, tx, ty):
        visited = set()
        while True:
            blocker = self.blocking_tile_on_path(tx, ty)
            if not blocker:
                return tx, ty
            if blocker in visited:
                return None
            visited.add(blocker)
            tx, ty = blocker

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
        mx, my = pygame.mouse.get_pos()
        world_mouse = (mx + self.camera_x, my + self.camera_y)
        self.begin_mining(world_mouse)
        if not self.mining_target:
            return
        if self.mining_duration <= 0:
            tx, ty = self.mining_target
            block_center = (tx * TILE + TILE / 2, ty * TILE + TILE / 2)
            self.mine_or_place(block_center, False)
            self.reset_mining()
            return
        self.mining_elapsed += dt
        if self.mining_elapsed >= self.mining_duration:
            tx, ty = self.mining_target
            block_center = (tx * TILE + TILE / 2, ty * TILE + TILE / 2)
            self.mine_or_place(block_center, False)
            self.reset_mining()

    def spawn_mining_particles(self, tx, ty, tile):
        base = COLORS.get(tile, (175, 175, 175))
        for _ in range(9):
            color = tuple(clamp(channel + random.randint(-24, 24), 0, 255)
                          for channel in base)
            self.mining_particles.append({
                "x": tx * TILE + random.uniform(7, TILE - 7),
                "y": ty * TILE + random.uniform(7, TILE - 7),
                "vx": random.uniform(-95, 95),
                "vy": random.uniform(-150, -35),
                "life": random.uniform(0.25, 0.55),
                "color": color,
            })

    def update_mining_particles(self, dt):
        for particle in self.mining_particles:
            particle["life"] -= dt
            particle["vy"] += 360 * dt
            particle["x"] += particle["vx"] * dt
            particle["y"] += particle["vy"] * dt
        self.mining_particles = [
            particle for particle in self.mining_particles if particle["life"] > 0
        ]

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

    def handle_inventory_click(self, pos):
        slot_size, column_gap, row_gap, columns = 52, 8, 4, 6
        for index, item in enumerate(ITEMS):
            rect = pygame.Rect(100 + (index % columns) * (slot_size + column_gap),
                               145 + (index // columns) * (slot_size + row_gap),
                               slot_size, slot_size)
            if rect.collidepoint(pos):
                self.inventory_selected_item = item
                if self.player.inventory.get(item, 0) > 0:
                    if item in ARMOR_PROTECTION:
                        self.player.inventory[item] -= 1
                        if self.player.armor:
                            self.player.inventory[self.player.armor] += 1
                        self.player.armor = item
                        self.message = f"Equipped {ITEM_SLOT_LABELS[item]}"
                        self.inventory_message = self.message
                        self.message_timer = 1.5
                    else:
                        self.player.hotbar[self.player.selected_slot] = item
                        self.player.selected = item
                        self.inventory_message = f"Selected {ITEM_SLOT_LABELS[item]}"
                else:
                    self.message = f"{item.replace('_', ' ').title()} (0)"
                    self.inventory_message = self.message
                    self.message_timer = 1.5
                return
        for row, (index, _) in enumerate(self.visible_recipes()):
            rect = pygame.Rect(515, 145 + row * CRAFTING_ROW_HEIGHT, 340, 36)
            if rect.collidepoint(pos):
                self.craft(index)
                return

    def open_window(self):
        # SCALED keeps the game 960x540 inside, RESIZABLE turns on the maximize button,
        # and one window is kept for fullscreen too, so F4 never closes and reopens it.
        try:
            self.scaled = True
            return pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:
            # No renderer (headless test runs): a plain fixed window, no fullscreen.
            self.scaled = False
            pygame.display.quit()
            pygame.display.init()
            pygame.display.set_caption("Wildern")
            return pygame.display.set_mode((WIDTH, HEIGHT))

    def toggle_fullscreen(self):
        if self.scaled:
            # Same window, just switched; set_mode here would close and reopen it.
            pygame.display.toggle_fullscreen()
            self.screen = pygame.display.get_surface()
            self.fullscreen = bool(self.screen.get_flags() & pygame.FULLSCREEN)
        else:
            self.message = "Fullscreen is not available"
            self.message_timer = 2

    def handle_global_key(self, event):
        # F4 (Fn+F4 on most laptops) toggles fullscreen; Alt+F4 still closes the window.
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_F4
                and not event.mod & pygame.KMOD_ALT):
            self.toggle_fullscreen()
            return True
        return False

    def handle_playing_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.inventory_open = False
                self.workbench_open = False
                self.reset_mining()
                self.state = "paused"
                self.setup_buttons()
            elif event.key == pygame.K_i:
                self.inventory_open = not self.inventory_open
                if not self.inventory_open:
                    self.workbench_open = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.nearby_workbench():
                    self.interact_with_workbench()
                else:
                    self.eat_apple()
            elif self.inventory_open:
                return
            elif event.key == pygame.K_q:
                self.look_offset = -300
                self.view_mode = "left"
                if event.mod & pygame.KMOD_SHIFT:
                    self.look_offset = 0
                    self.view_mode = "normal"
            elif event.key == pygame.K_e:
                self.look_offset = 300
                self.view_mode = "right"
                if event.mod & pygame.KMOD_SHIFT:
                    self.look_offset = 0
                    self.view_mode = "normal"
            elif event.key == pygame.K_F5:
                self.world.save(self.player)
                self.message = "World saved"
                self.message_timer = 2
            elif event.key == pygame.K_f:
                self.attack()
            elif event.key == pygame.K_r:
                self.eat_apple()
            elif pygame.K_1 <= event.key <= pygame.K_9:
                self.player.selected_slot = event.key - pygame.K_1
                self.player.selected = self.player.hotbar[self.player.selected_slot] or None
        elif event.type == pygame.MOUSEWHEEL and self.inventory_open:
            pointer = self.screen_to_canvas(
                getattr(event, "pos", pygame.mouse.get_pos()))
            recipe_area = pygame.Rect(510, 145, 355, 322)
            if recipe_area.collidepoint(pointer):
                recipe_count = len(RECIPES) if self.workbench_open else len(HANDCRAFT_OUTPUTS)
                self.crafting_scroll = clamp(
                    self.crafting_scroll - event.y,
                    0,
                    max(0, recipe_count - CRAFTING_VISIBLE_ROWS),
                )
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = map(int, self.screen_to_canvas(event.pos))
            if self.inventory_open:
                self.mining_blocked_until_release = event.button == 1
                self.handle_inventory_click((mx, my))
            else:
                slot_size, gap = 48, 6
                x0 = (WIDTH - (HOTBAR_SIZE * slot_size + (HOTBAR_SIZE - 1) * gap + 20)) // 2 + 10
                y0 = HEIGHT - slot_size - 13
                for index in range(HOTBAR_SIZE):
                    rect = pygame.Rect(x0 + index * (slot_size + gap), y0, slot_size, slot_size)
                    if rect.collidepoint((mx, my)):
                        self.mining_blocked_until_release = event.button == 1
                        self.player.selected_slot = index
                        self.player.selected = self.player.hotbar[index] or None
                        return
                world_mouse = (mx + self.camera_x, my + self.camera_y)
                tx, ty = int(world_mouse[0] // TILE), int(world_mouse[1] // TILE)
                bed_distance = math.hypot(tx * TILE + 16 - self.player.x,
                                          ty * TILE + 16 - self.player.y)
                if event.button == 1 and self.world.get(tx, ty) == "bed" and bed_distance <= 160:
                    self.mining_blocked_until_release = True
                    self.world.spawn = [tx, ty]
                    self.reset_mining()
                    if NIGHT_START <= self.world_tick % DAY_CYCLE_LENGTH:
                        self.world_tick = DAY_CYCLE_LENGTH - 8
                        self.world.day_time = self.world_tick
                        self.message = "You sleep until sunrise"
                    else:
                        self.message = "Spawn point set at this bed"
                    self.message_timer = 2
                elif event.button == 1 and any(
                    mob.rect().inflate(34, 30).collidepoint(world_mouse)
                    for group in self.mobs() for mob in group
                ):
                    self.mining_blocked_until_release = True
                    self.reset_mining()
                    self.attack(world_mouse)
                elif event.button == 1:
                    self.mining_blocked_until_release = False
                    self.begin_mining(world_mouse)
                elif event.button == 3:
                    self.reset_mining()
                    self.mine_or_place(world_mouse, event.button == 3)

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


if __name__ == "__main__":
    Game().run()















































