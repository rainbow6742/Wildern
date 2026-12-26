"""Turning blocks into triangles.

Everything is built from square faces with four corners each. A corner is a row of
FLOATS_PER_CORNER numbers: x, y, z (in blocks, y up), u, v, texture layer, shade, flow speed.
"""

import numpy as np

from wildern.blocks import BLOCK_ID, BLOCKS, FLUID_TILES, LAVA_TILES, WATER_TILES, block_ids
from wildern.render.textures import BLOCK_FACES, CRACK_STAGES, LAYERS, SNOWY_LEAF_FACES
from wildern.settings import WORLD_D, WORLD_H

CHUNK = 16  # columns per side
FLOATS_PER_CORNER = 8

# Per face: the way it points (y up), its corners, and how much light it gets. Corners run
# counterclockwise seen from outside, starting at the texture's bottom left.
FACES = (
    ((0, 1, 0), ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)), 1.0),
    ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), 0.5),
    ((1, 0, 0), ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)), 0.8),
    ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), 0.8),
    ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), 0.66),
    ((0, 0, -1), ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)), 0.66),
)
CORNER_UV = np.array(((0, 1), (1, 1), (1, 0), (0, 0)), np.float32)
FLUID_TOP = 0.875  # the surface of a fluid lies a bit lower than a full block
FLOW_SPEEDS = {"water": 0.12, "flowing_water": 1.1, "lava": 0.05, "flowing_lava": 0.4}
GLOW = 2.0  # a shade above 1 keeps its full brightness at night
COVERED_SHADE = 0.05  # how much darker it gets per block below the open sky
MAX_COVERED = 9

IS_THIN = np.isin(np.arange(len(BLOCKS)), block_ids("torch"))
IS_FLUID = np.isin(np.arange(len(BLOCKS)), block_ids(*FLUID_TILES))
IS_WATER = np.isin(np.arange(len(BLOCKS)), block_ids(*WATER_TILES))
IS_GLOWING = np.isin(np.arange(len(BLOCKS)), block_ids(*LAVA_TILES))
IS_CUBE = ~(IS_THIN | IS_FLUID)
IS_CUBE[BLOCK_ID[None]] = False
FLOW = np.array([FLOW_SPEEDS.get(block, 0) for block in BLOCKS], np.float32)


def _face_layers():
    """Texture layers indexed [face, block]."""
    layers = np.zeros((len(FACES), len(BLOCKS)), np.float32)
    for block, (top, side, bottom) in BLOCK_FACES.items():
        layers[:, BLOCK_ID[block]] = [LAYERS[name] for name in (top, bottom, *[side] * 4)]
    return layers


FACE_LAYERS = _face_layers()
SNOWY_LEAF_LAYERS = [LAYERS[SNOWY_LEAF_FACES[index]] for index in (0, 2, 1, 1, 1, 1)]


def box_corners(low, high, layer, shade=1.0):
    """The six faces of a box that is smaller than a block, all with the same texture."""
    low, high = np.array(low), np.array(high)
    faces = np.zeros((len(FACES), 4, FLOATS_PER_CORNER), np.float32)
    for index, (_, corners, light) in enumerate(FACES):
        faces[index, :, :3] = low + np.array(corners) * (high - low)
        faces[index, :, 3:5] = CORNER_UV
        faces[index, :, 5] = layer
        faces[index, :, 6] = light * shade
    return faces


TORCH_BOXES = (((0.44, 0, 0.44), (0.56, 0.55, 0.56), "torch"),
               ((0.42, 0.55, 0.42), (0.58, 0.7, 0.58), "torch_flame"))
TORCH_BOUNDS = (0.42, 0, 0.42), (0.58, 0.7, 0.58)


def _model(boxes):
    return np.concatenate([box_corners(low, high, LAYERS[name]) for low, high, name in boxes])


def _flower(petal):
    """A stem with four petals around a heart: one fifth of a block tall and wide."""
    pixel = 0.2 / 8

    def box(x, y, z, width, height, name):
        half = width * pixel / 2
        cx, cz = 0.5 + x * pixel, 0.5 + z * pixel
        return ((cx - half, y * pixel, cz - half),
                (cx + half, (y + height) * pixel, cz + half), name)

    return _model([box(0, 0, 0, 1, 6, "stem"), box(0, 6, 0, 2, 2, "flower_heart"),
                   *(box(x, 6, z, 2, 1.5, petal)
                     for x, z in ((2, 0), (-2, 0), (0, 2), (0, -2)))])


TORCH = _model(TORCH_BOXES)
TORCH[len(FACES):, :, 6] = GLOW  # the flame
# What grows on grass, with how many of 100 columns have it
DECORATIONS = (
    (_flower("yellow_petal"), 5),
    (_flower("pink_petal"), 5),
    (_model([((0.2, 0, 0.3), (0.26, 0.28, 0.36), "grass_blade"),
             ((0.38, 0, 0.5), (0.44, 0.36, 0.56), "grass_blade"),
             ((0.58, 0, 0.34), (0.64, 0.24, 0.4), "grass_blade"),
             ((0.66, 0, 0.62), (0.72, 0.32, 0.68), "grass_blade")]), 9),
    (_model([((0.3, 0, 0.35), (0.62, 0.12, 0.65), "pebble"),
             ((0.42, 0.12, 0.42), (0.58, 0.2, 0.58), "pebble")]), 1),
)


def _stamp(model, cells):
    """Copies of a model in each of the cells, given as (x, y, z) block positions."""
    copies = np.repeat(model[None], len(cells), axis=0)
    copies[..., :3] += (cells * (1, -1, 1) - (0, 1, 0))[:, None, None]
    return copies.reshape(-1, 4, FLOATS_PER_CORNER)


def _padded_blocks(world, x0, x1, z0, z1):
    """The chunk's blocks with one more on every side. Beyond the world is bedrock, so that
    its outer walls are not drawn, with open sky on top."""
    blocks = np.full((x1 - x0 + 2, WORLD_H + 2, z1 - z0 + 2), BLOCK_ID["bedrock"], np.uint8)
    blocks[:, 0] = BLOCK_ID[None]
    left, right = max(0, x0 - 1), min(world.width, x1 + 1)
    near, far = max(0, z0 - 1), min(WORLD_D, z1 + 1)
    blocks[left - x0 + 1:right - x0 + 1, 1:-1, near - z0 + 1:far - z0 + 1] = (
        world.tiles[left:right, :, near:far])
    return blocks


def build_chunk(world, chunk_x, chunk_z):
    """The faces of a chunk, as one array for solid things and one for see-through water."""
    x0, z0 = chunk_x * CHUNK, chunk_z * CHUNK
    x1, z1 = min(world.width, x0 + CHUNK), min(WORLD_D, z0 + CHUNK)
    padded = _padded_blocks(world, x0, x1, z0, z1)
    blocks = padded[1:-1, 1:-1, 1:-1]
    origin = np.array((x0, 0, z0))
    cube = IS_CUBE[padded]
    # The first cube below the sky per column: whatever is lower is in its shadow.
    sky = np.where(cube.any(axis=1), cube.argmax(axis=1), WORLD_H + 1)
    snowy = np.array(world.biomes[x0:x1]) == "snow"

    solid, water = [], []
    for face, ((dx, dy, dz), corners, light) in enumerate(FACES):
        beside = tuple(slice(1 + d, size - 1 + d)
                       for d, size in zip((dx, -dy, dz), padded.shape))
        neighbour = padded[beside]
        open_side = ~IS_CUBE[neighbour]
        # Fluids only have a face where they end.
        shown = open_side & (IS_CUBE[blocks] | (IS_FLUID[blocks] & ~IS_FLUID[neighbour]))
        cells = np.argwhere(shown)
        if not len(cells):
            continue
        x, y, z = cells.T
        block = blocks[x, y, z]
        layers = FACE_LAYERS[face][block]
        if snowy.any():
            capped = ((block == BLOCK_ID["leaf"]) & snowy[x]
                      & (padded[x + 1, y, z + 1] == BLOCK_ID[None]))
            layers = np.where(capped, SNOWY_LEAF_LAYERS[face], layers)
        depth = y - dy + 1 - sky[x + 1 + dx, z + 1 + dz]
        shade = light * (1 - COVERED_SHADE * np.clip(depth, 0, MAX_COVERED))
        shade[IS_GLOWING[block]] = GLOW

        faces = np.empty((len(cells), 4, FLOATS_PER_CORNER), np.float32)
        corners = np.array(corners, np.float32)
        faces[..., :3] = ((cells + origin) * (1, -1, 1) - (0, 1, 0))[:, None] + corners
        at_surface = IS_FLUID[block] & (padded[x + 1, y, z + 1] == BLOCK_ID[None])
        faces[..., 1] -= at_surface[:, None] * corners[:, 1] * (1 - FLUID_TOP)
        faces[..., 3:5] = CORNER_UV
        faces[..., 5] = layers[:, None]
        faces[..., 6] = shade[:, None]
        faces[..., 7] = FLOW[block][:, None]
        is_water = IS_WATER[block]
        solid.append(faces[~is_water])
        water.append(faces[is_water])

    torches = np.argwhere(blocks == BLOCK_ID["torch"])
    solid.append(_stamp(TORCH, torches + origin))
    solid.extend(_decorate(blocks, origin))
    water.append(np.empty((0, 4, FLOATS_PER_CORNER), np.float32))
    return np.concatenate(solid), np.concatenate(water)


def _decorate(blocks, origin):
    """Flowers, blades of grass and pebbles on open grass blocks."""
    open_grass = blocks[:, 1:] == BLOCK_ID["grass"]
    open_grass &= blocks[:, :-1] == BLOCK_ID[None]
    cells = np.argwhere(open_grass) + origin  # the cell above the grass
    # The world grows by 300 columns at a time; repeating at that interval keeps every
    # flower in place when columns are added on the left.
    x, z = cells[:, 0] % 300, cells[:, 2]
    roll = x * 374761393 + z * 668265263
    roll = ((roll ^ (roll >> 13)) * 1274126177 >> 16) % 100
    first = 0
    for model, share in DECORATIONS:
        yield _stamp(model, cells[(roll >= first) & (roll < first + share)])
        first += share


def crack_corners(world, cell, progress):
    """Cracks on all six sides of the block that is being broken."""
    stage = min(CRACK_STAGES - 1, int(progress * CRACK_STAGES))
    low, high = TORCH_BOUNDS if world.get(*cell) == "torch" else ((0, 0, 0), (1, 1, 1))
    margin = 0.003  # just outside the block's own faces
    model = box_corners(np.array(low) - margin, np.array(high) + margin,
                        LAYERS[f"crack{stage}"])
    return _stamp(model, np.array([cell]))
