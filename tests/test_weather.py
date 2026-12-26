"""Headless weather regression tests: python tests/test_weather.py."""
import json
import os
import random
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pygame

from wildern import paths
from wildern.entities.mobs import Slime, Spider
from wildern.game import Game
from wildern.settings import (
    DAY_CYCLE_LENGTH, DAY_LENGTH, HEIGHT, SKY, TILE, WEATHER_SKY, WIDTH, WORLD_H,
)
from wildern.world import World


def game():
    random.seed(57)
    g = Game()
    g.difficulty = "Peaceful"
    g.hunger = False
    g.world_seed_text = "12345"
    g.start_world()
    return g


def test_roll_distribution():
    world = World("Weather", seed=123)
    random.seed(120)
    counts = Counter()
    for _ in range(32000):
        world.advance_time(DAY_CYCLE_LENGTH)
        counts[world.weather] += 1
    assert abs(counts["thunderstorm"] / 32000 - 1 / 16) < 0.006, counts
    assert abs(counts["rain"] / 32000 - 1 / 8) < 0.008, counts
    print("Seeded sunrise distribution:", dict(counts))


def test_save_compatibility():
    world = World("Weather", seed=123)
    with tempfile.TemporaryDirectory() as directory:
        with patch.object(paths, "SAVE_DIR", Path(directory)):
            for weather in ("clear", "rain", "thunderstorm"):
                world.weather = weather
                world.day_time = 301.25
                path = world.save()
                loaded = World.load(path)
                assert loaded.weather == weather
                assert loaded.day_time == 301.25
            data = json.loads(path.read_text())
            del data["weather"]
            path.write_text(json.dumps(data))
            assert World.load(path).weather == "clear"


def test_sunrise_and_sleep():
    g = game()
    with patch.object(g.world, "roll_weather") as roll:
        g.world.day_time = 200
        g.world_tick = 200
        g.update_weather(0.1)
        roll.assert_not_called()
        # Sleeping uses the existing skip-to-dawn clock values.
        g.world_tick = DAY_CYCLE_LENGTH - 8
        g.world.day_time = g.world_tick
        g.update_weather(7.99)
        roll.assert_not_called()
        g.update_weather(0.02)
        roll.assert_called_once()
        g.update_weather(100)
        roll.assert_called_once()
    with patch.object(g.world, "roll_weather") as roll:
        g.world.advance_time(DAY_CYCLE_LENGTH * 3)
        assert roll.call_count == 3


def test_lightning_damage_and_terrain():
    g = game()
    tx, ground = 300, 20
    # A flat, controlled surface with a cave below it.
    g.world.tiles[tx] = [None] * ground + ["stone"] + [None] * (WORLD_H - ground - 1)
    x, y = tx * TILE + 16, ground * TILE
    g.player.x, g.player.y = x, y - g.player.h
    near = Slime(x + 20, y - 22, "Normal")
    far = Slime(x + 100, y - 22, "Normal")
    cave = Spider(x, y + 100)
    near.health = far.health = cave.health = 100
    g.slimes = [near, far]
    g.spiders = [cave]
    before = [column[:] for column in g.world.tiles]
    g.world.weather = "thunderstorm"
    g.strike_lightning(tx)
    assert g.player.health == 70
    assert near.health == 70 and far.health == 100 and cave.health == 100
    assert g.world.tiles == before
    assert g.lightning_bolt[-1] == (x, y) and g.lightning_flash > 0
    # Existing player armor path is honored, rather than bypassed.
    g.player.armor = "iron_armor"
    g.strike_lightning(tx)
    assert g.player.health == 50.5
    # Reuse the normal mob removal/loot path on a lethal hit.
    near.health = 3
    g.strike_lightning(tx)
    assert near not in g.slimes
    assert g.player.inventory["slime"] == 1
    for state in ("menu", "paused"):
        g.state = state
        hp = g.player.health
        g.strike_lightning(tx)
        g.update_weather(10)
        assert g.player.health == hp
    g.state = "playing"
    g.world.weather = "rain"
    g.strike_lightning(tx)
    assert far.health == 100


def test_rain_clips_at_highest_solid():
    g = game()
    g.world.weather = "rain"
    tx = 300
    g.world.tiles[tx] = [None] * WORLD_H
    g.world.tiles[tx][5] = "planks"
    g.world.tiles[tx][20] = "stone"
    assert g.world.sky_surface(tx) == 5
    g.camera_x, g.camera_y = tx * TILE, 0
    g.screen.fill((0, 0, 0))
    g.draw_weather()
    for x in (4, 14, 24):
        assert any(g.screen.get_at((x, y))[:3] != (0, 0, 0) for y in range(160))
        assert all(g.screen.get_at((x, y))[:3] == (0, 0, 0) for y in range(160, HEIGHT))
    g.camera_y = 200
    g.screen.fill((0, 0, 0))
    g.draw_weather()
    assert all(g.screen.get_at((4, y))[:3] == (0, 0, 0) for y in range(HEIGHT))
    g.state = "menu"
    g.setup_buttons()
    g.draw_menu()  # HUD must still safely return without playing.


def test_headless_gameplay_600_frames():
    g = game()
    g.world.weather = "thunderstorm"
    g.lightning_timer = 0.01
    frames = 0
    strikes = 0
    original_strike = g.strike_lightning

    def strike(tx):
        nonlocal strikes
        strikes += 1
        original_strike(tx)

    class Finished(Exception):
        pass

    class Clock:
        def tick(self, fps):
            return 17

    def events():
        nonlocal frames
        if frames >= 600:
            raise Finished
        frames += 1
        return [pygame.event.Event(pygame.MOUSEMOTION, pos=(0, 0), rel=(0, 0), buttons=(0, 0, 0))]

    g.clock = Clock()
    with patch.object(pygame.event, "get", events), patch.object(g, "strike_lightning", strike):
        try:
            g.run()
        except Finished:
            pass
    assert frames == 600 and strikes >= 2, (frames, strikes)
    print(f"Gameplay: {frames} real update/draw frames, {strikes} lightning strikes; no exceptions.")


def test_weather_sky_hides_sun():
    g = game()
    g.world_tick = DAY_LENGTH // 2
    g.world.day_time = g.world_tick
    sun = (255, 228, 115)
    def colours():
        g.draw_world()
        surf = g.scene_surface
        return {tuple(surf.get_at((x, y)))[:3] for x in range(0, WIDTH, 4) for y in range(0, 200, 4)}
    g.world.weather = "clear"
    assert sun in colours()
    for weather in ("rain", "thunderstorm"):
        g.world.weather = weather
        g.lightning_flash = 0
        seen = colours()
        assert sun not in seen, weather
        assert tuple(SKY) not in seen, weather
    assert WEATHER_SKY["thunderstorm"] < WEATHER_SKY["rain"]


def test_pause_screen_keeps_weather():
    g = game()
    g.world_tick = DAY_LENGTH // 2
    g.lightning_flash = 0

    def scene():
        g.draw_world()
        surf = g.scene_surface
        # Below the hotbar and message, which are only shown while playing.
        return [surf.get_at((x, y))[:3] for x in range(0, WIDTH, 3) for y in range(120, 400, 3)]

    g.message_timer = 0
    for weather in ("clear", "rain", "thunderstorm"):
        g.world.weather = weather
        g.state = "playing"
        playing = scene()
        g.state = "paused"
        assert scene() == playing, weather
        g.state, g.exit_return_state = "confirm_exit", "paused"
        assert scene() == playing, weather
        g.state = "menu"
        if weather != "clear":
            assert scene() != playing  # the main menu stays sunny


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(name, "PASS")
    pygame.quit()
