"""Blocks, items, tools and crafting recipes: the game's data tables."""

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
# Every block that can be in the world. A world stores positions in this list, and saves
# carry a copy of it, so blocks may be added anywhere; None (air) must stay first.
BLOCKS = (
    None, "grass", "dirt", "stone", "deepslate", "bedrock", "sand", "snow", "ice",
    "wood", "leaf", "planks", "workbench", "torch", "bed",
    "coal", "copper", "iron", "diamond",
    "water", "flowing_water", "lava", "flowing_lava",
)
BLOCK_ID = {block: index for index, block in enumerate(BLOCKS)}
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
WATER_TILES = {"water", "flowing_water"}
LAVA_TILES = {"lava", "flowing_lava"}
FLUID_TILES = WATER_TILES | LAVA_TILES
ARMOR_PROTECTION = {
    "wood_armor": 0.10, "stone_armor": 0.20,
    "iron_armor": 0.35, "diamond_armor": 0.50,
}
SURFACE_TILES = ("grass", "sand", "snow", "ice")
SOLID_TILES = {
    "grass", "dirt", "stone", "deepslate", "sand", "snow", "ice", "bedrock",
    "coal", "iron", "copper", "diamond", "planks", "workbench", "bed", "wood", "leaf",
}
PLACEABLE_ITEMS = {
    "dirt", "stone", "deepslate", "wood", "leaf", "sand", "snow", "ice",
    "planks", "workbench", "torch", "bed",
}
ORE_TILES = ("coal", "iron", "copper", "diamond")
MINING_REQUIREMENTS = {
    "stone": "wood_pickaxe", "deepslate": "wood_pickaxe", "coal": "stone_pickaxe",
    "copper": "stone_pickaxe", "iron": "stone_pickaxe", "diamond": "iron_pickaxe",
}
# Seconds to mine by hand; blocks at 0 break instantly, without cracks
MINING_SECONDS = {
    "grass": 0.32, "dirt": 0.32, "sand": 0.24, "leaf": 0, "snow": 0.24, "ice": 0.6,
    "wood": 1.0, "planks": 0.55, "workbench": 0.75, "bed": 0.45,
    "stone": 1.35, "deepslate": 2.2, "coal": 1.4, "copper": 1.75,
    "iron": 1.85, "diamond": 2.6, "torch": 0.1,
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


def block_ids(*blocks):
    """The numbers a world stores for these blocks, for numpy lookups."""
    return [BLOCK_ID[block] for block in blocks]
