"""Small helpers with no game state."""

from wildern.settings import DAY_CYCLE_LENGTH, DAY_LENGTH


def clamp(value, low, high):
    return max(low, min(high, value))


def night_strength_at(day_time):
    phase = day_time % DAY_CYCLE_LENGTH
    if phase < DAY_LENGTH - 8:
        return 0.0
    if phase < DAY_LENGTH:
        return (phase - (DAY_LENGTH - 8)) / 8
    if phase < DAY_CYCLE_LENGTH - 8:
        return 1.0
    return 1 - (phase - (DAY_CYCLE_LENGTH - 8)) / 8
