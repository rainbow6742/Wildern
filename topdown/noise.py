"""Smooth random landscapes: gradient noise in three octaves, about -1 to 1."""
import math
import random


class Noise:
    def __init__(self, seed, frequency):
        rng = random.Random(seed)
        self.frequency = frequency
        order = list(range(256))
        rng.shuffle(order)
        self._order = order * 2
        angles = [rng.random() * math.tau for _ in range(256)]
        self._slopes = [(math.cos(a), math.sin(a)) for a in angles]

    def at(self, x, y):
        total, size, frequency = 0.0, 1.0, self.frequency
        for octave in range(3):
            # Moved apart, or all octaves would be zero at the same whole numbers.
            total += size * self._octave(x * frequency + octave * 17.3,
                                         y * frequency + octave * 31.7)
            size /= 2
            frequency *= 2
        return total

    def _octave(self, x, y):
        left, top = math.floor(x), math.floor(y)
        x, y = x - left, y - top
        order, slopes = self._order, self._slopes
        a, b = order[left & 255], order[(left + 1) & 255]
        row = top & 255
        g00, g10 = slopes[order[a + row]], slopes[order[b + row]]
        g01, g11 = slopes[order[a + row + 1]], slopes[order[b + row + 1]]
        u = x * x * x * (x * (x * 6 - 15) + 10)
        v = y * y * y * (y * (y * 6 - 15) + 10)
        upper = (g00[0] * x + g00[1] * y) * (1 - u) + (g10[0] * (x - 1) + g10[1] * y) * u
        lower = ((g01[0] * x + g01[1] * (y - 1)) * (1 - u)
                 + (g11[0] * (x - 1) + g11[1] * (y - 1)) * u)
        return upper * (1 - v) + lower * v
