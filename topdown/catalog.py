"""The game's data tables: what can stand on the map, what can be carried, and what the
ground is made of."""

TILE = 16
BLOCK_HEIGHT = 12  # Pixels of the front of a block, at a tilt

# Things that stand on a map cell.
#   sheet, region  where the picture is (x, y, width, height); its bottom middle sits on the cell
#   frames         animation frames, side by side in the sheet
#   body           size of the solid part, centred on the cell (left out: walk through)
#   seconds        time to mine (left out: cannot be mined)
#   drop, amount   what mining gives
#   light          colour of the light it gives off
#   ripe           for plants: what a grown one gives; the frames are how far it has grown
#   leads          levels up (-1) or down (1) that it takes the player
OBJECTS = {
    "tree": {"sheet": "trees", "region": (0, 0, 32, 48), "body": (10, 10),
             "seconds": 1.2, "drop": "wood", "amount": 3},
    "tree_light": {"sheet": "trees", "region": (32, 0, 32, 48), "body": (10, 10),
                   "seconds": 1.2, "drop": "wood", "amount": 3},
    "stone": {"sheet": "blocks", "region": (0, 0, 16, 28), "body": (16, 16),
              "seconds": 0.7, "drop": "stone", "amount": 1},
    "coal": {"sheet": "blocks", "region": (16, 0, 16, 28), "body": (16, 16),
             "seconds": 1.0, "drop": "coal", "amount": 1},
    "copper": {"sheet": "blocks", "region": (32, 0, 16, 28), "body": (16, 16),
               "seconds": 1.2, "drop": "copper", "amount": 1},
    "iron": {"sheet": "blocks", "region": (48, 0, 16, 28), "body": (16, 16),
             "seconds": 1.4, "drop": "iron", "amount": 1},
    "planks": {"sheet": "blocks", "region": (64, 0, 16, 28), "body": (16, 16),
               "seconds": 0.5, "drop": "planks", "amount": 1},
    "wood": {"sheet": "blocks", "region": (80, 0, 16, 28), "body": (16, 16),
             "seconds": 0.6, "drop": "wood", "amount": 1},
    "bedrock": {"sheet": "blocks", "region": (96, 0, 16, 28), "body": (16, 16)},
    "torch": {"sheet": "torch", "region": (0, 0, 16, 28), "frames": 4, "seconds": 0.1,
              "drop": "torch", "amount": 1, "light": (255, 184, 102)},
    "cave_mouth": {"sheet": "cave_mouth", "region": (0, 0, 48, 40), "body": (48, 16),
                   "leads": 1},
    "ladder": {"sheet": "blocks", "region": (112, 0, 16, 28), "leads": -1},
    "dirt": {"sheet": "blocks", "region": (128, 0, 16, 28), "body": (16, 16),
             "seconds": 0.32, "drop": "dirt", "amount": 1},
    "sand": {"sheet": "blocks", "region": (144, 0, 16, 28), "body": (16, 16),
             "seconds": 0.24, "drop": "sand", "amount": 1},
    "lettuce_crop": {"sheet": "crops", "region": (0, 0, 16, 28), "frames": 4, "seconds": 0.2,
                     "drop": "lettuce_seeds", "amount": 1, "ripe": "lettuce"},
    "tomato_crop": {"sheet": "crops", "region": (64, 0, 16, 28), "frames": 4, "seconds": 0.2,
                    "drop": "tomato_seeds", "amount": 1, "ripe": "tomato"},
}

# Items in hotbar order; the order is also their column in items.png.
# "places" names the object that a right click puts down, "heals" is the health from eating it.
ITEMS = {
    "wood": {"label": "Wood", "color": (142, 96, 52), "places": "wood"},
    "stone": {"label": "Stone", "color": (126, 130, 137), "places": "stone"},
    "coal": {"label": "Coal", "color": (47, 48, 51)},
    "copper": {"label": "Copper", "color": (192, 111, 66)},
    "iron": {"label": "Iron", "color": (226, 184, 152)},
    "planks": {"label": "Planks", "color": (187, 139, 77), "places": "planks"},
    "torch": {"label": "Torch", "color": (246, 190, 74), "places": "torch"},
    "dirt": {"label": "Dirt", "color": (125, 83, 48), "places": "dirt"},
    "sand": {"label": "Sand", "color": (222, 201, 134), "places": "sand"},
    "lettuce_seeds": {"label": "Lettuce seeds", "color": (150, 196, 92),
                      "places": "lettuce_crop"},
    "tomato_seeds": {"label": "Tomato seeds", "color": (232, 200, 120),
                     "places": "tomato_crop"},
    "lettuce": {"label": "Lettuce", "color": (118, 186, 72), "heals": 10},
    "tomato": {"label": "Tomato", "color": (214, 62, 48), "heals": 15},
}

# What digging gives, from the top layer down. Below the last one is the next cave, so the
# same spot can be dug for ever. Ground that is not listed (water) cannot be dug.
LAYERS = {
    "grass": ("dirt", "dirt", "stone", "stone"),
    "sand": ("sand", "sand", "stone", "stone"),
    "cave": ("stone", "stone", "stone", "stone"),
}
DIG_SECONDS = {"dirt": 0.32, "sand": 0.24, "stone": 0.7}

# Crafting does not exist yet, so the player starts with something to build with.
STARTER_ITEMS = {"planks": 20, "torch": 10, "lettuce_seeds": 3, "tomato_seeds": 3}

# Seeds found when digging up wild plants, by the column in decor.png.
WILD_SEEDS = {0: "tomato_seeds", 1: "tomato_seeds", 2: "lettuce_seeds"}
GROW_SECONDS = 120.0
RIPE_AMOUNT = 2  # Of both the vegetable and its seeds


def is_block(name):
    """Blocks fill their cell. They can be stood on and stacked. Also takes None."""
    return OBJECTS.get(name, {}).get("body") == (TILE, TILE)


def is_tree(name):
    """Trees are taller than the rest: they can be clicked on their leaves, and fade when
    they hide the player. Also takes None, for an empty cell."""
    return name is not None and name.startswith("tree")
