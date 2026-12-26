"""Plains music tests: python -m pytest tests/test_music.py (dummy audio, no speakers needed)."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pygame
import pytest

from wildern.entities.player import CHARACTERS, Player
from wildern.game import Game
from wildern.game.music import MUSIC_FADE_SPEED, PLAINS_MUSIC, plains_music_mix
from wildern.paths import ROOT_DIR, find_asset
from wildern.settings import DAY_CYCLE_LENGTH, DAY_LENGTH, NIGHT_LENGTH, NIGHT_START, TILE, WORLD_H
from wildern.world import World

DT = 0.05


def step(game, seconds):
    log = []
    for _ in range(round(seconds / DT)):
        game.world_tick += DT
        game.update_music(DT)
        log.append((game.music_track, game.music_volume))
    return log


def in_world(at_tick):
    g = Game()
    g.world = World("music-test")
    g.world.weather = "clear"
    g.state = "playing"
    g.world_tick = at_tick
    return g


def test_both_songs_ship_in_assets():
    assets = ROOT_DIR / "assets"
    for name in PLAINS_MUSIC.values():
        assert find_asset(name) == assets / name


def test_mix_follows_day_and_night():
    assert plains_music_mix(10) == ("day", 1.0)
    assert plains_music_mix(DAY_LENGTH - 6)[0] == "day"
    assert plains_music_mix(DAY_LENGTH - 2)[0] == "night"
    assert plains_music_mix(NIGHT_START + 10) == ("night", 1.0)
    assert plains_music_mix(DAY_CYCLE_LENGTH + 10) == ("day", 1.0)


def test_day_song_plays_by_day():
    g = in_world(10)
    step(g, 3)
    assert g.music_track == "day" and pygame.mixer.music.get_busy()
    assert g.music_volume == pytest.approx(1.0)


def test_dusk_hands_over_to_night_song_smoothly():
    g = in_world(DAY_LENGTH - 12)
    step(g, 4)
    log = step(g, 12)
    tracks = [t for t, _ in log]
    assert tracks[0] == "day" and tracks[-1] == "night"
    assert all(abs(b[1] - a[1]) <= MUSIC_FADE_SPEED * DT + 1e-9 for a, b in zip(log, log[1:]))
    switch = next(i for i, (t, _) in enumerate(log) if t == "night")
    assert log[switch - 1][1] <= 0.05 and log[switch][1] <= 0.05  # silent at the swap
    assert log[-1][1] == pytest.approx(1.0)
    assert pygame.mixer.music.get_busy()


def test_dawn_hands_back_to_day_song():
    g = in_world(NIGHT_START + 20)
    step(g, 3)
    assert g.music_track == "night"
    step(g, NIGHT_LENGTH - 23 + 10)
    assert g.music_track == "day" and g.music_volume == pytest.approx(1.0)


def smooth(log):
    return all(abs(b[1] - a[1]) <= MUSIC_FADE_SPEED * DT + 1e-9 for a, b in zip(log, log[1:]))


@pytest.mark.parametrize("song, states", [
    ("menu", ("menu", "confirm_exit")),
    ("settings", ("settings",)),
    ("worlds", ("create", "load", "edit_world", "confirm_delete")),
])
def test_menu_screens_play_their_song(song, states):
    g = Game()
    for state in states:
        g.state = state
        log = step(g, 3)
        assert smooth(log)
        assert g.music_track == song and g.music_volume == pytest.approx(1.0)
        assert pygame.mixer.music.get_busy()


def test_create_and_load_screens_fade_from_the_menu_song_and_back():
    for state in ("create", "load"):
        g = Game()
        step(g, 3)
        for screen, song in ((state, "worlds"), ("menu", "menu")):
            g.state = screen
            log = step(g, 6)
            assert smooth(log)
            assert g.music_track == song and g.music_volume == pytest.approx(1.0)


def test_menu_song_fades_to_the_world_song_and_back():
    g = Game()
    step(g, 3)
    g.world = World("music-test")
    g.world.weather = "clear"
    g.world_tick = 10
    g.state = "playing"
    log = step(g, 6)
    assert smooth(log)
    assert g.music_track == "day" and g.music_volume == pytest.approx(1.0)
    g.state = "menu"
    log = step(g, 6)
    assert smooth(log)
    assert g.music_track == "menu" and g.music_volume == pytest.approx(1.0)


def test_world_song_keeps_playing_on_screens_opened_from_pause():
    g = in_world(10)
    step(g, 3)
    g.exit_return_state = "paused"
    g.edit_return_state = g.load_return_state = "paused"
    for state in ("paused", "confirm_exit", "edit_world", "load", "confirm_delete"):
        g.state = state
        step(g, 1)
        assert g.music_track == "day" and g.music_volume == pytest.approx(1.0)


def test_rain_song_fades_in_and_out_with_the_rain():
    g = in_world(50)
    step(g, 3)
    assert g.music_track == "day"
    g.world.weather = "rain"
    log = step(g, 6)
    assert all(abs(b[1] - a[1]) <= MUSIC_FADE_SPEED * DT + 1e-9 for a, b in zip(log, log[1:]))
    assert g.music_track == "rain" and g.music_volume == pytest.approx(1.0)
    step(g, NIGHT_START + 20 - g.world_tick)  # rain lasts into the night: same song
    assert g.music_track == "rain"
    g.world.weather = "clear"
    log = step(g, 6)
    assert all(abs(b[1] - a[1]) <= MUSIC_FADE_SPEED * DT + 1e-9 for a, b in zip(log, log[1:]))
    assert g.music_track == "night" and g.music_volume == pytest.approx(1.0)


def test_thunderstorm_song_fades_in_and_out_with_the_storm():
    g = in_world(50)
    step(g, 3)
    g.world.weather = "thunderstorm"
    log = step(g, 6)
    assert all(abs(b[1] - a[1]) <= MUSIC_FADE_SPEED * DT + 1e-9 for a, b in zip(log, log[1:]))
    assert g.music_track == "thunderstorm" and g.music_volume == pytest.approx(1.0)
    g.world.weather = "clear"
    step(g, 6)
    assert g.music_track == "day" and g.music_volume == pytest.approx(1.0)



def test_underground_is_below_ground_level():
    w = World("cave-test")
    tx = 300
    assert not w.is_underground(tx, w.surface[tx, 32] - 1, 32)  # standing on the grass
    assert w.is_underground(tx, w.surface[tx, 32] + 2, 32)  # in a hole or tunnel
    assert w.is_underground(tx, WORLD_H - 3, 32)  # deep caves


def test_cave_song_replaces_any_song_underground_and_hands_back():
    for weather, tick in (("clear", 50), ("rain", 50), ("thunderstorm", 50),
                          ("clear", NIGHT_START + 20)):
        g = in_world(tick)
        g.player = Player(g.world, CHARACTERS[0])
        g.world.weather = weather
        tx = 300
        g.player.x, g.player.y = tx * TILE + 16, (g.world.surface[tx, 32] - 1) * TILE + 8
        step(g, 3)
        before = g.music_track
        assert before != "cave"
        g.player.y = (g.world.surface[tx, 32] + 3) * TILE + 16
        log = step(g, 6)
        assert all(abs(b[1] - a[1]) <= MUSIC_FADE_SPEED * DT + 1e-9 for a, b in zip(log, log[1:]))
        assert g.music_track == "cave" and g.music_volume == pytest.approx(1.0)
        g.player.y = (g.world.surface[tx, 32] - 1) * TILE + 8
        step(g, 6)
        assert g.music_track == before and g.music_volume == pytest.approx(1.0)


def test_settings_song_plays_from_the_menu_and_from_pause():
    for start, song in (("menu", "menu"), ("paused", "day")):
        g = in_world(10)
        g.state = start
        step(g, 3)
        assert g.music_track == song
        g.settings_return_state = start
        for state, expected in (("settings", "settings"), (start, song)):
            g.state = state
            log = step(g, 6)
            assert smooth(log)
            assert g.music_track == expected and g.music_volume == pytest.approx(1.0)


def test_snow_song_plays_only_above_ground_in_the_snow_biome():
    for weather, tick, elsewhere in (("clear", 50, "day"), ("rain", 50, "rain"),
                                     ("thunderstorm", 50, "thunderstorm"),
                                     ("clear", NIGHT_START + 20, "night")):
        g = in_world(tick)
        g.player = Player(g.world, CHARACTERS[0])
        g.world.weather = weather
        plains, snow = g.world.width // 2, g.world.biomes.index("snow") + 5
        for tx, depth, song in ((plains, -1, elsewhere), (snow, -1, "snow"), (snow, 3, "cave"),
                                (snow, -1, "snow"), (plains, -1, elsewhere)):
            g.player.x = tx * TILE + 16
            g.player.y = (g.world.surface[tx, 32] + depth) * TILE + 8
            log = step(g, 6)
            assert smooth(log)
            assert g.music_track == song and g.music_volume == pytest.approx(1.0)
            assert pygame.mixer.music.get_busy()
