"""The game's data tables: what can stand on the map, what can be carried, and what the
ground is made of."""

TILE = 16

# Things that stand on a map cell.
#   sheet, region  where the picture is (x, y, width, height); its bottom middle sits on the cell
#   frames         animation frames, side by side in the sheet
#   body           size of the solid part, centred on the cell (left out: walk through)
#   seconds        time to mine (left out: cannot be mined)
#   drop, amount   what mining gives
#   light          colour of the light it gives off
#   leads          levels up (-1) or down (1) that it takes the player
#   color          how it looks on the flat map
OBJECTS = {
    "tree": {"sheet": "trees", "region": (0, 0, 32, 48), "body": (10, 10),
             "seconds": 1.2, "drop": "wood", "amount": 3, "color": (62, 134, 62)},
    "tree_light": {"sheet": "trees", "region": (32, 0, 32, 48), "body": (10, 10),
                   "seconds": 1.2, "drop": "wood", "amount": 3, "color": (84, 146, 58)},
    "stone": {"sheet": "blocks", "region": (0, 0, 16, 28), "body": (16, 16),
              "seconds": 0.7, "drop": "stone", "amount": 1, "color": (126, 130, 137)},
    "coal": {"sheet": "blocks", "region": (16, 0, 16, 28), "body": (16, 16),
             "seconds": 1.0, "drop": "coal", "amount": 1, "color": (47, 48, 51)},
    "copper": {"sheet": "blocks", "region": (32, 0, 16, 28), "body": (16, 16),
               "seconds": 1.2, "drop": "copper", "amount": 1, "color": (192, 111, 66)},
    "iron": {"sheet": "blocks", "region": (48, 0, 16, 28), "body": (16, 16),
             "seconds": 1.4, "drop": "iron", "amount": 1, "color": (226, 184, 152)},
    "planks": {"sheet": "blocks", "region": (64, 0, 16, 28), "body": (16, 16),
               "seconds": 0.5, "drop": "planks", "amount": 1, "color": (187, 139, 77)},
    "wood": {"sheet": "blocks", "region": (80, 0, 16, 28), "body": (16, 16),
             "seconds": 0.6, "drop": "wood", "amount": 1, "color": (142, 96, 52)},
    "bedrock": {"sheet": "blocks", "region": (96, 0, 16, 28), "body": (16, 16),
                "color": (62, 60, 72)},
    "torch": {"sheet": "torch", "region": (0, 0, 16, 28), "frames": 4, "seconds": 0.1,
              "drop": "torch", "amount": 1, "light": (255, 184, 102), "color": (246, 190, 74)},
    "cave_mouth": {"sheet": "cave_mouth", "region": (0, 0, 48, 40), "body": (48, 16),
                   "leads": 1, "color": (34, 30, 42)},
    "ladder": {"sheet": "blocks", "region": (112, 0, 16, 28), "leads": -1,
               "color": (190, 142, 82)},
    "dirt": {"sheet": "blocks", "region": (128, 0, 16, 28), "body": (16, 16),
             "seconds": 0.32, "drop": "dirt", "amount": 1, "color": (125, 83, 48)},
    "sand": {"sheet": "blocks", "region": (144, 0, 16, 28), "body": (16, 16),
             "seconds": 0.24, "drop": "sand", "amount": 1, "color": (222, 201, 134)},
}

# Items in hotbar order; the order is also their column in items.png.
# "places" names the object that a right click puts down.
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
STARTER_ITEMS = {"planks": 20, "torch": 10}


def is_tree(name):
    """Trees are taller than the rest: they can be clicked on their leaves, and fade when
    they hide the player. Also takes None, for an empty cell."""
    return name is not None and name.startswith("tree")
