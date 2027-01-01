"""The colour of the daylight, and soft round lights in the dark."""
from functools import lru_cache

import pygame

from topdown.game import CYCLE_SECONDS, DAY_SECONDS

CAVE_COLOR = (51, 51, 77)
_NIGHT, _DUSK, _DAY = (66, 77, 133), (255, 184, 140), (255, 255, 255)
_STOPS = ((0, _DUSK), (20, _DAY), (DAY_SECONDS - 40, _DAY), (DAY_SECONDS, _DUSK),
          (DAY_SECONDS + 25, _NIGHT), (CYCLE_SECONDS - 25, _NIGHT), (CYCLE_SECONDS, _DUSK))


def sky_color(time):
    """What everything outdoors is tinted with; time runs from sunrise, in seconds."""
    time %= CYCLE_SECONDS
    for (start, before), (end, after) in zip(_STOPS, _STOPS[1:]):
        if time <= end:
            part = (time - start) / (end - start)
            return tuple(round(a + (b - a) * part) for a, b in zip(before, after))
    return _DUSK


def strength(tint):
    """How strongly lights show under a tint: not at all in full daylight."""
    brightness = (0.2126 * tint[0] + 0.7152 * tint[1] + 0.0722 * tint[2]) / 255
    return max(0.0, min(1.0, round((1 - brightness) * 1.6, 3)))


def shine(canvas, tint, lights):
    """Darkens the canvas to the tint, except around the lights: (x, y, radius, color)."""
    power = round(strength(tint) * 20) / 20  # In steps, so that few lights are made
    if tint == _DAY:
        return
    light_map = pygame.Surface(canvas.get_size())
    light_map.fill(tint)
    if power:
        for x, y, radius, color in lights:
            light_map.blit(_light(radius, tuple(round(c * power) for c in color)),
                           (x - radius, y - radius), special_flags=pygame.BLEND_RGB_ADD)
    canvas.blit(light_map, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


@lru_cache(maxsize=64)
def _light(radius, color):
    surface = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -1):
        part = 1 - r / radius
        pygame.draw.circle(surface, [round(c * part) for c in color], (radius, radius), r)
    return surface
