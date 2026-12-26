"""The sky and what falls from it: sun, moon, stars, clouds, rain, snow and lightning."""

import math

import numpy as np

from wildern.blocks import BLOCKS, FLUID_TILES, SOLID_TILES, block_ids
from wildern.render.boxes import NO_BOXES, make_boxes
from wildern.settings import (
    DAY_CYCLE_LENGTH, DAY_LENGTH, NIGHT_LENGTH, SKY, TILE, WEATHER_SKY, WORLD_D, WORLD_H,
)
from wildern.utils import night_strength_at

NIGHT_SKY = (18, 27, 55)
SUN, MOON, STAR = (255, 228, 115), (234, 239, 222), (221, 229, 239)
RAIN, SNOW = (148, 192, 224), (244, 249, 255)
CLOUD = (237, 246, 246)
NIGHT_LIGHT = np.array((0.42, 0.47, 0.62))
WEATHER_LIGHT = {"clear": 1.0, "rain": 0.85, "thunderstorm": 0.68}

SKY_RADIUS = 150  # how far away sun, moon and stars are drawn, in blocks
CLOUD_HEIGHT, CLOUD_SPACING, CLOUD_RANGE = 12, 26, 5
CLOUD_SPEED = 0.6  # blocks per second
CLOUD_PUFFS = ((0, 0, 9, 7), (7, 2, 8, 6), (-6, 3, 7, 5), (2, 6, 8, 5))
PRECIPITATION_RADIUS = 9
DROP_SPACING = 3  # blocks between drops above each other
DROPS_PER_COLUMN = 2

_STAR_RNG = np.random.default_rng(11)
_STAR_DIRECTIONS = _STAR_RNG.normal(size=(160, 3))
_STAR_DIRECTIONS[:, 1] = np.abs(_STAR_DIRECTIONS[:, 1])
_STAR_DIRECTIONS /= np.linalg.norm(_STAR_DIRECTIONS, axis=1, keepdims=True)
_STAR_SIZES = _STAR_RNG.choice((0.5, 0.5, 0.9), (160, 1))
STOPS_RAIN = np.isin(np.arange(len(BLOCKS)), block_ids(*SOLID_TILES, *FLUID_TILES))


def _blend(color, other, share):
    return tuple(a * (1 - share) + b * share for a, b in zip(color, other))


def sky_color(world, time):
    day = WEATHER_SKY.get(world.weather, SKY)
    return tuple(int(value) for value in _blend(day, NIGHT_SKY, night_strength_at(time)))


def light_color(world, time):
    """What everything outside is multiplied with: white by day, dim and blue at night."""
    night = night_strength_at(time)
    return (1 - night + NIGHT_LIGHT * night) * WEATHER_LIGHT[world.weather]


def _arc(progress):
    """Where the sun or moon stands between rising (0) and setting (1)."""
    angle = math.pi * progress
    return np.array((math.cos(angle), math.sin(angle), 0.3))


def sky_boxes(world, time):
    """Sun, moon and stars, around a viewer at the origin."""
    phase = time % DAY_CYCLE_LENGTH
    night = night_strength_at(phase)
    background = sky_color(world, time)

    def shining(directions, sizes, color, strength):
        return make_boxes(directions * SKY_RADIUS, sizes, _blend(background, color, strength),
                          grain=0, lit=0, fogged=0)

    boxes = [NO_BOXES]
    # Rain and storm clouds hide the sun.
    if world.weather == "clear" and night < 1:
        progress = phase / DAY_LENGTH if phase < DAY_LENGTH else 0
        boxes.append(shining(_arc(progress), 20, SUN, 1 - night))
    if night > 0:
        boxes.append(shining(_STAR_DIRECTIONS, _STAR_SIZES, STAR, night))
        progress = max(0, phase - DAY_LENGTH) / NIGHT_LENGTH
        moon = _arc(progress)
        boxes.append(shining(moon, 14, MOON, night))
        craters = moon * 0.95 + np.array(((0.02, 0, 0.015), (-0.015, 0.02, -0.02)))
        boxes.append(shining(craters, 4, (196, 202, 188), night))
    return np.concatenate(boxes)


def cloud_boxes(world, time, viewer):
    """Clouds drifting along x, in blocks relative to the world."""
    drift = time * CLOUD_SPEED
    first_x = math.floor((viewer[0] - drift) / CLOUD_SPACING)
    first_z = math.floor(viewer[2] / CLOUD_SPACING)
    centers, sizes = [], []
    for cloud_x in range(first_x - CLOUD_RANGE, first_x + CLOUD_RANGE + 1):
        for cloud_z in range(first_z - CLOUD_RANGE, first_z + CLOUD_RANGE + 1):
            roll = (cloud_x * 7919 + cloud_z * 104729) % 97
            if roll % 3 == 0:
                continue
            x = cloud_x * CLOUD_SPACING + drift + roll % 11
            z = cloud_z * CLOUD_SPACING + roll % 13
            for px, pz, width, depth in CLOUD_PUFFS:
                centers.append((x + px, CLOUD_HEIGHT + roll % 5, z + pz))
                sizes.append((width, 2.5, depth))
    centers = np.array(centers)
    # Distant clouds melt into the sky.
    distance = np.hypot(centers[:, 0] - viewer[0], centers[:, 2] - viewer[2])
    share = np.clip(distance / (CLOUD_SPACING * CLOUD_RANGE), 0, 1)[:, None] ** 2
    light = light_color(world, time)
    colors = np.array(CLOUD) * light * (1 - share) + np.array(sky_color(world, time)) * share
    return make_boxes(centers, sizes, colors, grain=0, lit=0, fogged=0)


def precipitation_boxes(world, time, camera):
    """Rain around the camera, or snow where the biome is snowy, down to the first block."""
    if world.weather == "clear":
        return NO_BOXES
    cx, cy, cz = camera.cell()
    x0, x1 = max(0, cx - PRECIPITATION_RADIUS), min(world.width, cx + PRECIPITATION_RADIUS + 1)
    z0, z1 = max(0, cz - PRECIPITATION_RADIUS), min(WORLD_D, cz + PRECIPITATION_RADIUS + 1)
    if x0 >= x1 or z0 >= z1:
        return NO_BOXES
    stops = STOPS_RAIN[world.tiles[x0:x1, :, z0:z1]]
    ground = np.where(stops.any(axis=1), stops.argmax(axis=1), WORLD_H)
    x, z, drop, row = (axis.ravel() for axis in np.meshgrid(
        np.arange(x0, x1), np.arange(z0, z1), np.arange(DROPS_PER_COLUMN),
        np.arange(-3, 3), indexing="ij"))
    snowy = (np.array(world.biomes[x0:x1]) == "snow")[x - x0]
    scatter = (x * 12.9898 + z * 78.233 + drop * 37.719) % 1.0
    speed = np.where(snowy, 1.7 + drop * 0.5, 17.5)
    first_row = cy // DROP_SPACING
    y = (first_row + row + (time * speed / DROP_SPACING + scatter * 7) % 1) * DROP_SPACING
    sway = np.where(snowy, np.sin(time * 1.5 + scatter * 40) * 0.12, 0)
    length = np.where(snowy, 0.08, 0.5)
    falling = y + length / 2 < ground[x - x0, z - z0]
    centers = np.stack((x + 0.15 + scatter * 0.7 + sway, -y,
                        z + 0.15 + (scatter * 13 % 1) * 0.7), axis=1)
    width = np.where(snowy, 0.08, 0.025)
    sizes = np.stack((width, length, width), axis=1)
    colors = np.where(snowy[:, None], SNOW, RAIN)
    return make_boxes(centers[falling], sizes[falling], colors[falling], grain=0)


def lightning_boxes(bolt):
    """A jagged bolt: an upright box per section, joined by flat ones where it jumps."""
    if len(bolt) < 2:
        return NO_BOXES
    points = np.array(bolt) / TILE * (1, -1, 1)
    upper, lower = points[:-1], points[1:]
    upright = np.abs(upper - lower) * (0, 1, 0) + 0.12
    joints = np.abs(upper - lower) * (1, 0, 1) + 0.12
    middle = (upper + lower) / 2
    beams = np.column_stack((upper[:, 0], middle[:, 1], upper[:, 2]))
    links = np.column_stack((middle[:, 0], lower[:, 1], middle[:, 2]))
    return make_boxes(np.concatenate((beams, links)), np.concatenate((upright, joints)),
                      (248, 252, 255), grain=0, lit=0, fogged=0)
