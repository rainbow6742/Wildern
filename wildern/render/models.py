"""The shapes of the player and the mobs, built from boxes like pixel-art figures.

Models are measured in pixels (32 per block) from the point between the feet. They face
along +x, with +z to their right.
"""

import math
from typing import NamedTuple

import numpy as np

from wildern.blocks import ARMOR_PROTECTION, COLORS, PICKAXE_TIERS, PLACEABLE_ITEMS
from wildern.entities.player import CHARACTERS
from wildern.render.boxes import (
    CENTER, NO_BOXES, ORIGIN, PIVOT, SIZE, SWING, YAW, make_boxes,
)
from wildern.settings import TILE
from wildern.utils import clamp

SKIN, HAIR, TROUSERS = (221, 178, 135), (79, 53, 38), (52, 65, 81)
HANDLE = (104, 73, 48)
HELD_SCALE = 0.7  # in the first-person view
WALK_SWING = 0.7  # radians


class Part(NamedTuple):
    color: tuple
    center: tuple
    size: tuple
    joint: str = ""  # parts with the same joint turn together
    pivot: tuple = (0, 0, 0)


class Model:
    def __init__(self, *parts, glowing=False):
        self.boxes = make_boxes([np.array(part.center) / TILE for part in parts],
                                [np.array(part.size) / TILE for part in parts],
                                [part.color for part in parts], lit=0 if glowing else 1)
        self.boxes[:, PIVOT] = [np.array(part.pivot) / TILE for part in parts]
        self.joints = [part.joint for part in parts]

    def posed(self, position, yaw, angles):
        """The model's boxes standing at a position, with an angle for each joint."""
        boxes = self.boxes.copy()
        boxes[:, ORIGIN] = position
        boxes[:, YAW] = yaw
        boxes[:, SWING] = [angles.get(joint, 0) for joint in self.joints]
        return boxes


def _mirrored(color, center, size, joints, pivot):
    """A left and a right limb."""
    (x, y, z), (px, py, pz) = center, pivot
    return [Part(color, (x, y, side * z), size, joint, (px, py, side * pz))
            for side, joint in zip((-1, 1), joints)]


def _eyes(color, x, y, z, joint="", pivot=(0, 0, 0)):
    return _mirrored(color, (x, y, z), (1, 3, 3), (joint, joint), pivot)


def _player_model(shirt, armor):
    neck, shoulder, hip = (0, 36, 0), (0, 34, 14), (0, 13, 5)
    arms = _mirrored(shirt, (0, 31, 14), (8, 8, 6), ("left", "arm"), shoulder)
    hands = _mirrored(SKIN, (0, 21, 14), (7, 12, 5), ("left", "arm"), shoulder)
    parts = [
        *_mirrored(TROUSERS, (0, 6.5, 5), (9, 13, 9), ("right", "left"), hip),
        Part(shirt, (0, 24.5, 0), (12, 23, 22)),
        *arms, *hands,
        Part(SKIN, (0, 41, 0), (16, 11, 16), "head", neck),
        Part(HAIR, (-1, 46.5, 0), (18, 3, 18), "head", neck),
        Part(HAIR, (-8, 42, 0), (3, 8, 18), "head", neck),
        *_eyes((48, 53, 60), 8, 41, 4, "head", neck),
    ]
    if armor:
        parts.append(Part(COLORS[armor], (0, 26, 0), (15, 17, 24)))
    return Model(*parts)


def _spider_legs():
    dark = (48, 37, 35)
    for row in range(4):
        x = 7 - row * 5
        joints = ("left", "right") if row % 2 else ("right", "left")
        yield from _mirrored(dark, (x, 10, 13), (3, 3, 14), joints, (x, 10, 6))
        yield from _mirrored(dark, (x, 5, 19), (3, 11, 3), joints, (x, 10, 6))


PLAYER_MODELS = {
    (character["name"], armor): _player_model(character["color"], armor)
    for character in CHARACTERS for armor in (None, *ARMOR_PROTECTION)
}
MOB_MODELS = {
    "slime": Model(
        Part((73, 185, 97), (0, 10, 0), (26, 20, 26)),
        Part((137, 230, 143), (0, 20, 0), (18, 3, 18)),
        *_eyes((35, 73, 46), 13, 12, 6),
        Part((35, 73, 46), (13, 5, 0), (1, 2, 8))),
    "zombie": Model(
        *_mirrored((57, 78, 60), (0, 6, 5), (8, 12, 8), ("left", "right"), (0, 12, 5)),
        Part((69, 106, 66), (0, 21, 0), (11, 18, 20)),
        *_mirrored((72, 131, 76), (9, 27, 13), (20, 6, 6), ("right", "left"), (0, 27, 13)),
        Part((72, 131, 76), (0, 38, 0), (16, 16, 17)),
        *_eyes((192, 217, 171), 8, 39, 4),
        Part((46, 88, 50), (8, 33, 0), (1, 2, 7))),
    "spider": Model(
        Part((37, 30, 32), (-8, 11, 0), (18, 12, 16)),
        Part((55, 42, 43), (6, 10, 0), (12, 10, 12)),
        *_eyes((238, 76, 62), 12, 11, 3),
        *_spider_legs()),
    "fish": Model(
        Part((236, 150, 73), (1, 7, 0), (18, 11, 7)),
        Part((248, 184, 110), (1, 3, 0), (14, 3, 5)),
        Part((218, 112, 62), (-11, 7, 0), (7, 9, 2), "left", (-8, 7, 0)),
        Part((218, 112, 62), (0, 14, 0), (8, 4, 2)),
        *_mirrored((34, 43, 48), (7, 8, 3.5), (3, 3, 1), ("", ""), (0, 0, 0))),
    "squid": Model(
        Part((134, 128, 200), (0, 15, 0), (19, 15, 19)),
        *_eyes((241, 238, 221), 10, 14, 5),
        *(Part((169, 158, 220), (x, 4, z), (3, 9, 3), "left" if x * z > 0 else "right",
               (x, 8, z)) for x in (-6, 0, 6) for z in (-6, 6))),
    "larom": Model(
        Part((201, 67, 38), (0, 9, 0), (22, 17, 20)),
        Part((238, 126, 46), (-3, 19, 0), (6, 6, 6)),
        Part((238, 126, 46), (-10, 13, 0), (6, 6, 6), "left", (-8, 12, 0)),
        Part((161, 52, 18), (0, 2, 0), (16, 4, 14)),
        *_eyes((255, 222, 113), 11, 11, 5), glowing=True),
}


def _feet(body):
    return body.x / TILE, -(body.y + body.height) / TILE, body.z / TILE


def _stride(body):
    swing = math.sin(body.walk_time) * WALK_SWING
    return {"left": swing, "right": -swing}


def mob_boxes(mob):
    return MOB_MODELS[mob.kind].posed(_feet(mob), mob.yaw, _stride(mob))


def health_bar_boxes(mob, camera):
    """A bar above a hurt mob that is turned towards the camera."""
    if mob.health >= mob.max_health:
        return NO_BOXES
    share = clamp(mob.health / mob.max_health, 0, 1)
    color = (80, 196, 91) if share > 0.6 else (230, 183, 62) if share > 0.3 else (216, 65, 58)
    x, y, z = _feet(mob)
    boxes = make_boxes([(0, 0, 0), (-0.02, 0, (share - 1) / 2)],
                       [(0.02, 0.14, 1.06), (0.02, 0.09, share)],
                       [(25, 30, 31), color], grain=0, lit=0)
    boxes[:, ORIGIN] = x, y + mob.height / TILE + 0.3, z
    boxes[:, YAW] = camera.yaw
    return boxes


def _item_boxes(item):
    """An item as it is held, around the point where the hand grips it."""
    if not item:
        return NO_BOXES
    color = COLORS[item]
    if item in PICKAXE_TIERS:
        return make_boxes([(0, 0.18, 0), (0, 0.44, 0), (0.17, 0.38, 0), (-0.17, 0.38, 0)],
                          [(0.06, 0.56, 0.06), (0.3, 0.08, 0.08), (0.08, 0.1, 0.08),
                           (0.08, 0.1, 0.08)], [HANDLE, color, color, color])
    if item in ("torch", "stick"):
        tip = color if item == "torch" else COLORS["stick"]
        return make_boxes([(0, 0.12, 0), (0, 0.35, 0)], [(0.06, 0.4, 0.06), (0.09, 0.09, 0.09)],
                          [COLORS["stick"], tip])
    if item in PLACEABLE_ITEMS:
        return make_boxes([(0.05, 0.12, 0)], (0.3, 0.3, 0.3), color)
    return make_boxes([(0.05, 0.1, 0)], (0.2, 0.2, 0.08), color)


def player_boxes(player):
    """The whole player, for the third-person view."""
    moving = player.vx or player.vz
    angles = _stride(player) if moving else {}
    angles["head"] = player.pitch * 0.7
    angles["arm"] = angles.get("right", 0)
    if player.selected:
        angles["arm"] += 0.35
    if player.attack_animation_timer > 0:
        angles["arm"] = 2.2 - player.attack_progress() * 1.8
    model = PLAYER_MODELS[player.character["name"], player.armor]
    body = model.posed(_feet(player), player.yaw, angles)
    item = _item_boxes(player.selected)
    item[:, PIVOT] = np.array((0, 34, 14)) / TILE
    item[:, ORIGIN] = _feet(player)
    item[:, YAW] = player.yaw
    item[:, SWING] = angles["arm"]
    item[:, CENTER] += np.array((4, 17, 14)) / TILE
    return np.concatenate((body, item))


def hand_boxes(player, time, digging):
    """The arm and the held item in the first-person view, relative to the eyes."""
    shirt = player.character["color"]
    arm = make_boxes([(0.5, -0.44, 0.46), (0.8, -0.4, 0.46)],
                     [(0.3, 0.15, 0.14), (0.3, 0.12, 0.11)], [shirt, SKIN])
    item = _item_boxes(player.selected)
    item[:, CENTER] = item[:, CENTER] * HELD_SCALE + (0.92, -0.36, 0.46)
    item[:, SIZE] *= HELD_SCALE
    boxes = np.concatenate((arm, item))
    swing = 0.0
    if player.attack_animation_timer > 0:
        swing = math.sin(player.attack_progress() * math.pi) * 0.6
    elif digging:
        swing = abs(math.sin(time * 9)) * 0.5
    bob = math.sin(player.walk_time) * 0.015 if player.vx or player.vz else 0
    boxes[:, PIVOT] = 0.2, -0.5, 0.46
    boxes[:, SWING] = -swing
    boxes[:, ORIGIN] = 0, bob, 0
    return boxes
