"""Where the scene is seen from."""

import math
from dataclasses import dataclass

import numpy as np

from wildern.blocks import SOLID_TILES
from wildern.entities.physics import Box, touches
from wildern.settings import (
    FIELD_OF_VIEW, HEIGHT, THIRD_PERSON_DISTANCE, THIRD_PERSON_PERSPECTIVE, TILE, WIDTH, WORLD_D,
)
from wildern.utils import clamp

NEAR, FAR = 0.08, 400  # blocks


def field_of_view(perspective):
    """Vertical angle in radians. Lower perspective values see more at once; third person
    is wide enough by standing further back."""
    if perspective <= THIRD_PERSON_PERSPECTIVE:
        perspective = 1.0
    return 2 * math.atan(math.tan(math.radians(FIELD_OF_VIEW) / 2) / perspective)


@dataclass
class Camera:
    """A position in world pixels, and the same yaw and pitch as the player's."""
    x: float
    y: float
    z: float
    yaw: float = 0.0
    pitch: float = 0.0
    fov: float = math.radians(FIELD_OF_VIEW)

    @classmethod
    def for_player(cls, player, world, perspective):
        x, y, z = player.eye()
        if perspective <= THIRD_PERSON_PERSPECTIVE:
            x, y, z = cls._behind(player, world)
        return cls(x, y, z, player.yaw, player.pitch, field_of_view(perspective))

    @staticmethod
    def _behind(player, world):
        """The third-person position: straight back, but in front of any wall there."""
        eye, direction = player.eye(), player.look_direction()
        position = eye
        for distance in range(4, int(THIRD_PERSON_DISTANCE) + 1, 4):
            x, y, z = (e - d * distance for e, d in zip(eye, direction))
            if touches(Box.around(x, y - 6, z, 12, 12), world, SOLID_TILES):
                break
            position = (clamp(x, 0, world.width * TILE), y, clamp(z, 0, WORLD_D * TILE))
        return position

    def position(self):
        """In blocks, with y pointing up: the space everything is drawn in."""
        return np.array((self.x / TILE, -self.y / TILE, self.z / TILE))

    def cell(self):
        return tuple(math.floor(value / TILE) for value in (self.x, self.y, self.z))

    def axes(self):
        """Unit vectors to the right, up and forward."""
        flat, rise = math.cos(self.pitch), math.sin(self.pitch)
        ahead_x, ahead_z = math.cos(self.yaw), math.sin(self.yaw)
        return (np.array((-ahead_z, 0.0, ahead_x)),
                np.array((-rise * ahead_x, flat, -rise * ahead_z)),
                np.array((flat * ahead_x, rise, flat * ahead_z)))

    def matrix(self):
        """World to clip space. Upside down, since image rows start at the top."""
        right, up, forward = self.axes()
        position = self.position()
        view = np.eye(4)
        for row, axis in enumerate((right, up, -forward)):
            view[row, :3] = axis
            view[row, 3] = -axis @ position
        scale = 1 / math.tan(self.fov / 2)
        projection = np.array((
            (scale * HEIGHT / WIDTH, 0, 0, 0),
            (0, -scale, 0, 0),
            (0, 0, (FAR + NEAR) / (NEAR - FAR), 2 * FAR * NEAR / (NEAR - FAR)),
            (0, 0, -1, 0),
        ))
        return projection @ view
