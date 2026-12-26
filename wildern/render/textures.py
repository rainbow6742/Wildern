"""The 16x16 pixel textures of all blocks, painted in code.

`BLOCK_FACES` names the textures on the top, sides and bottom of each block, and `LAYERS`
gives their position in the texture array on the graphics card.
"""

import random
import zlib

import numpy as np
import pygame

from wildern.blocks import BLOCKS, COLORS, ORE_TILES

SIZE = 16
CRACK_STAGES = 5
SNOW_CAP = (250, 253, 255)
STONE, DIRT = COLORS["stone"], COLORS["dirt"]
BARK = (92, 59, 34)

BLOCK_FACES = {
    **{block: (block, block, block) for block in BLOCKS if block},
    "grass": ("grass_top", "grass_side", "dirt"),
    "snow": ("snow", "snow_side", "dirt"),
    "wood": ("wood_top", "wood", "wood_top"),
    "workbench": ("workbench_top", "workbench", "planks"),
    "bed": ("bed_top", "bed", "planks"),
}
# Leaves with nothing on top of them in a snowy place
SNOWY_LEAF_FACES = ("snow", "snowy_leaf", "leaf")

# Base colour, how uneven the pixels are, and rectangles as (colour, x, y, width, height)
_PAINTINGS = {
    "grass_top": ((92, 158, 62), 16, ()),
    "grass_side": (DIRT, 12, (
        ((92, 158, 62), 0, 0, 16, 3), ((92, 158, 62), 1, 3, 2, 1), ((92, 158, 62), 5, 3, 1, 2),
        ((92, 158, 62), 8, 3, 3, 1), ((92, 158, 62), 13, 3, 2, 2))),
    "dirt": (DIRT, 14, (((95, 63, 38), 3, 4, 2, 2), ((95, 63, 38), 10, 9, 3, 2),
                        ((146, 101, 62), 7, 13, 2, 1), ((146, 101, 62), 12, 3, 2, 1))),
    "stone": (STONE, 10, (((145, 149, 151), 2, 3, 4, 2), ((145, 149, 151), 10, 11, 4, 1),
                          ((98, 102, 107), 8, 5, 5, 1), ((98, 102, 107), 3, 12, 4, 1))),
    "deepslate": (COLORS["deepslate"], 8, (
        ((87, 94, 103), 2, 4, 6, 1), ((87, 94, 103), 8, 3, 5, 1),
        ((46, 52, 60), 4, 11, 5, 1), ((46, 52, 60), 9, 10, 5, 1))),
    "bedrock": (COLORS["bedrock"], 16, (
        ((74, 77, 84), 1, 3, 5, 2), ((74, 77, 84), 10, 9, 4, 2), ((23, 25, 30), 7, 11, 5, 2))),
    "sand": (COLORS["sand"], 12, (((190, 168, 99), 3, 5, 2, 1), ((190, 168, 99), 10, 11, 3, 1))),
    "snow": (SNOW_CAP, 5, (((226, 236, 244), 3, 7, 2, 2), ((226, 236, 244), 10, 11, 3, 2))),
    "snow_side": (DIRT, 12, (
        (SNOW_CAP, 0, 0, 16, 5), (SNOW_CAP, 2, 5, 3, 1), (SNOW_CAP, 9, 5, 4, 2))),
    "ice": (COLORS["ice"], 5, (
        ((222, 244, 254), 3, 8, 1, 2), ((222, 244, 254), 4, 7, 1, 1),
        ((222, 244, 254), 5, 5, 1, 2), ((110, 172, 212), 9, 12, 2, 1),
        ((110, 172, 212), 11, 10, 1, 2), ((110, 172, 212), 12, 9, 1, 1))),
    "wood": (COLORS["wood"], 10, (
        (BARK, 1, 0, 1, 16), (BARK, 5, 0, 1, 9), (BARK, 8, 4, 1, 12), (BARK, 12, 0, 1, 16),
        (BARK, 15, 6, 1, 6))),
    "wood_top": ((186, 142, 88), 8, (
        (BARK, 0, 0, 16, 1), (BARK, 0, 15, 16, 1), (BARK, 0, 0, 1, 16), (BARK, 15, 0, 1, 16),
        ((150, 106, 60), 4, 4, 8, 1), ((150, 106, 60), 4, 11, 8, 1),
        ((150, 106, 60), 4, 4, 1, 8), ((150, 106, 60), 11, 4, 1, 8),
        ((150, 106, 60), 7, 7, 2, 2))),
    "leaf": (COLORS["leaf"], 24, (
        ((36, 92, 38), 2, 3, 2, 2), ((36, 92, 38), 9, 2, 3, 1), ((36, 92, 38), 6, 8, 2, 2),
        ((36, 92, 38), 12, 10, 2, 3), ((76, 145, 67), 4, 12, 3, 2), ((76, 145, 67), 11, 5, 2, 2),
        ((76, 145, 67), 1, 8, 2, 1))),
    "snowy_leaf": (COLORS["leaf"], 24, (
        (SNOW_CAP, 0, 0, 16, 4), (SNOW_CAP, 2, 4, 3, 2), (SNOW_CAP, 10, 4, 4, 1))),
    "planks": (COLORS["planks"], 8, tuple(
        ((139, 98, 51), 0, y, 16, 1) for y in (3, 7, 11, 15)) + (
        ((139, 98, 51), 4, 0, 1, 3), ((139, 98, 51), 11, 4, 1, 3),
        ((139, 98, 51), 6, 8, 1, 3), ((139, 98, 51), 13, 12, 1, 3))),
    "workbench_top": (COLORS["planks"], 8, (
        (BARK, 0, 0, 16, 1), (BARK, 0, 15, 16, 1), (BARK, 0, 0, 1, 16), (BARK, 15, 0, 1, 16),
        (BARK, 5, 1, 1, 14), (BARK, 10, 1, 1, 14), (BARK, 1, 5, 14, 1), (BARK, 1, 10, 14, 1))),
    "workbench": (COLORS["workbench"], 8, (
        (COLORS["planks"], 0, 0, 16, 3), (BARK, 0, 3, 16, 1), (BARK, 0, 4, 2, 12),
        (BARK, 14, 4, 2, 12), ((160, 166, 170), 4, 6, 4, 2), ((104, 73, 48), 5, 8, 1, 5),
        ((160, 166, 170), 10, 6, 1, 7))),
    "bed_top": ((187, 80, 83), 6, (
        ((236, 224, 200), 1, 1, 14, 4), ((205, 190, 162), 0, 5, 16, 1),
        ((150, 58, 62), 0, 11, 16, 1))),
    "bed": ((187, 80, 83), 6, (
        ((236, 224, 200), 0, 0, 16, 1), ((150, 58, 62), 0, 7, 16, 1),
        (COLORS["planks"], 0, 8, 16, 4), (BARK, 0, 12, 16, 4))),
    "torch": ((177, 127, 71), 10, ()),
    "torch_flame": (COLORS["torch"], 20, (((255, 236, 160), 5, 5, 6, 6),)),
    "water": (COLORS["water"], 8, (
        ((121, 205, 235), 2, 3, 5, 1), ((121, 205, 235), 10, 11, 4, 1),
        ((31, 102, 166), 8, 6, 5, 1), ((31, 102, 166), 1, 13, 4, 1))),
    "flowing_water": (COLORS["flowing_water"], 8, (
        ((155, 221, 241), 3, 0, 1, 6), ((155, 221, 241), 11, 7, 1, 6),
        ((155, 221, 241), 7, 11, 1, 4))),
    "lava": (COLORS["lava"], 20, (
        ((255, 188, 71), 2, 3, 5, 2), ((255, 188, 71), 10, 10, 4, 2),
        ((161, 52, 18), 8, 5, 5, 2), ((161, 52, 18), 1, 12, 5, 1))),
    "flowing_lava": (COLORS["flowing_lava"], 20, (
        ((255, 204, 76), 3, 0, 2, 6), ((255, 204, 76), 11, 7, 2, 6))),
    # Decorations on the grass
    "stem": ((48, 113, 48), 14, ()),
    "yellow_petal": ((238, 216, 111), 10, ()),
    "pink_petal": ((226, 130, 123), 10, ()),
    "flower_heart": ((248, 231, 173), 8, ()),
    "grass_blade": ((75, 161, 64), 18, ()),
    "pebble": ((148, 131, 99), 14, ()),
    **{ore: (STONE, 10, tuple(
        rect for x, y in ((3, 3), (10, 5), (5, 10), (12, 12))
        for rect in ((COLORS[ore], x - 1, y, 4, 2), (COLORS[ore], x, y - 1, 2, 4))))
       for ore in ORE_TILES},
}
_CRACKS = (
    ((7, 0), (6, 5), (9, 7), (8, 11)),
    ((6, 5), (2, 7), (1, 10)),
    ((9, 7), (13, 6), (14, 10)),
    ((8, 11), (5, 15)),
    ((9, 7), (10, 12), (13, 15)),
)

LAYERS = {name: index for index, name in enumerate(
    (*_PAINTINGS, *(f"crack{stage}" for stage in range(CRACK_STAGES))))}


def _paint(name, base, grain, rects):
    surface = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    surface.fill(base)
    for color, *rect in rects:
        surface.fill(color, rect)
    pixels = pygame.surfarray.pixels3d(surface).swapaxes(0, 1).astype(int)
    rng = random.Random(zlib.crc32(name.encode()))
    shades = [[rng.randint(-grain, grain) for _ in range(SIZE)] for _ in range(SIZE)]
    pixels += np.array(shades)[:, :, None]
    opaque = np.full((SIZE, SIZE, 1), 255)
    return np.concatenate((pixels, opaque), axis=2).clip(0, 255).astype(np.uint8)


def _paint_cracks(count):
    """The first few cracks on a transparent background, each with a lighter edge."""
    surface = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    for offset, color in ((1, (205, 200, 180, 255)), (0, (25, 26, 24, 255))):
        for crack in _CRACKS[:count]:
            pygame.draw.lines(surface, color, False, [(x + offset, y) for x, y in crack])
    return np.frombuffer(pygame.image.tobytes(surface, "RGBA"), np.uint8).reshape(SIZE, SIZE, 4)


def paint_layers():
    """All textures as one array, indexed [layer, row, column, channel]."""
    return np.stack([_paint(name, *painting) for name, painting in _PAINTINGS.items()]
                    + [_paint_cracks(stage + 1) for stage in range(CRACK_STAGES)])
