"""What there is to see in one frame, independent of how it is drawn."""

from dataclasses import dataclass, field

import numpy as np

from wildern.blocks import LAVA_TILES, WATER_TILES
from wildern.render import models, sky
from wildern.render.boxes import NO_BOXES, ORIGIN, make_boxes
from wildern.render.camera import Camera
from wildern.settings import TILE, VIEW_DISTANCE

OUTLINE_COLOR = (20, 22, 24)


@dataclass
class Scene:
    world: object
    camera: Camera
    time: float
    clouds: bool = True
    mobs: list = field(default_factory=list)
    player: object = None
    first_person: bool = True
    particles: list = field(default_factory=list)
    bolt: list = field(default_factory=list)
    target: tuple = None  # the block under the crosshair
    mining_progress: float = None  # from 0 to 1 while breaking the target

    def surroundings(self):
        """The colour of the distance, and where fog starts and ends in blocks."""
        block = self.world.get(*self.camera.cell())
        if block in WATER_TILES:
            return (24, 74, 124), (0, 14)
        if block in LAVA_TILES:
            return (196, 74, 22), (0, 2.5)
        return sky.sky_color(self.world, self.time), (VIEW_DISTANCE * 0.6, VIEW_DISTANCE)

    def light(self):
        return sky.light_color(self.world, self.time)

    def sky_boxes(self):
        boxes = sky.sky_boxes(self.world, self.time)
        boxes[:, ORIGIN] = self.camera.position()
        if self.clouds:
            clouds = sky.cloud_boxes(self.world, self.time, self.camera.position())
            boxes = np.concatenate((boxes, clouds))
        return boxes

    def world_boxes(self):
        """Everything in the world that is not a block."""
        boxes = [NO_BOXES, sky.lightning_boxes(self.bolt),
                 sky.precipitation_boxes(self.world, self.time, self.camera)]
        for mob in self.mobs:
            boxes.append(models.mob_boxes(mob))
            boxes.append(models.health_bar_boxes(mob, self.camera))
        if self.player and not self.first_person:
            boxes.append(models.player_boxes(self.player))
        if self.particles:
            boxes.append(make_boxes(
                [np.array(p["position"]) / TILE * (1, -1, 1) for p in self.particles],
                [[0.05 + p["life"] * 0.12] * 3 for p in self.particles],
                [p["color"] for p in self.particles]))
        if self.target:
            boxes.append(_outline(self.target))
        return np.concatenate(boxes)

    def hand_boxes(self):
        """What is held in front of the camera, relative to it."""
        if not self.player or not self.first_person:
            return NO_BOXES
        return models.hand_boxes(self.player, self.time, self.mining_progress is not None)


def _outline(cell):
    """Thin lines along the twelve edges of a block."""
    x, y, z = cell
    line, length = 0.014, 1.014
    centers, sizes = [], []
    for axis in range(3):
        for a in (-0.5, 0.5):
            for b in (-0.5, 0.5):
                offset, size = [a, b], [line, line]
                offset.insert(axis, 0)
                size.insert(axis, length)
                centers.append(np.array((x + 0.5, -y - 0.5, z + 0.5)) + offset)
                sizes.append(size)
    return make_boxes(centers, sizes, OUTLINE_COLOR, grain=0, lit=0)
