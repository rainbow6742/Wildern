"""Tuning values shared across the game: sizes, timings, rates and sky colours."""

# Window and world size
WIDTH, HEIGHT = 960, 540
TILE = 32
WORLD_W, WORLD_H = 600, 64

# Sky colours
SKY = (112, 183, 224)
WEATHER_SKY = {"rain": (128, 136, 146), "thunderstorm": (84, 90, 99)}

# Inventory screen
HOTBAR_SIZE = 9
CRAFTING_VISIBLE_ROWS = 8
CRAFTING_ROW_HEIGHT = 40

# Fluids, falling sand and leaf decay (intervals in seconds)
MAX_WATER_FALL = 99999
MAX_WATER_SPREAD = 10
WATER_UPDATE_INTERVAL = 0.18
LAVA_UPDATE_INTERVAL = 0.36
MAX_LAVA_FALL = 14
MAX_LAVA_SPREAD = 3
SAND_UPDATE_INTERVAL = 0.12
LEAF_SUPPORT_RADIUS = 4
LEAF_DECAY_SECONDS = 45.0
LEAF_DECAY_STAGGER = 0.2

# Jumping out of water or lava at a shore
SHORE_WATER_JUMP_SPEED = 205
SHORE_LAVA_JUMP_SPEED = 145

# World generation
LAVA_GENERATION_VERSION = 2
BIOMES = ("plains", "snow")
CAVE_BACKGROUND_DEPTH = 5

# How fast the player gains and loses speed on ice, in pixels per second squared
ICE_ACCELERATION = 260

# Player health, in HP per second and seconds
NATURAL_REGEN_RATE = 1.0
FOOD_REGEN_RATE = 3.0
FOOD_REGEN_DURATION = 100.0
DROWNING_GRACE_PERIOD = 15.0
DROWNING_DAMAGE_RATE = 8.0
LAVA_DAMAGE_RATE = 15.0

# Day and night, in seconds
DAY_LENGTH = 240.0
NIGHT_LENGTH = 240.0
NIGHT_START = DAY_LENGTH
DAY_CYCLE_LENGTH = DAY_LENGTH + NIGHT_LENGTH
