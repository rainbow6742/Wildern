"""Coloured boxes: what creatures, weather, the sky and small effects are made of.

An array of boxes has one row per box and is drawn with a single call. Sizes and positions
are in blocks with y pointing up. Each box turns by `SWING` around its `PIVOT` (like a leg
at the hip), then by `YAW` around its `ORIGIN` (like the whole creature).
"""

import numpy as np

ORIGIN = slice(0, 3)
YAW = 3
PIVOT = slice(4, 7)
SWING = 7
CENTER = slice(8, 11)
SIZE = slice(11, 14)
COLOR = slice(14, 17)
GRAIN = 17  # 1 for uneven pixels like the block textures, 0 for one flat colour
LIT = 18  # 1 to get dark at night, 0 to glow
FOGGED = 19  # 1 to fade into the distance
FLOATS_PER_BOX = 20

NO_BOXES = np.empty((0, FLOATS_PER_BOX), np.float32)


def make_boxes(centers, sizes, colors, grain=1, lit=1, fogged=1):
    """Boxes from lists or arrays of centers; one size or colour may do for all of them."""
    centers = np.asarray(centers, np.float32).reshape(-1, 3)
    boxes = np.zeros((len(centers), FLOATS_PER_BOX), np.float32)
    boxes[:, CENTER] = centers
    boxes[:, SIZE] = sizes
    boxes[:, COLOR] = np.asarray(colors, np.float32) / 255
    boxes[:, GRAIN], boxes[:, LIT], boxes[:, FOGGED] = grain, lit, fogged
    return boxes
