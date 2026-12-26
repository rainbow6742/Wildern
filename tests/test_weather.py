"""Weather and time of day: python -m pytest tests/test_weather.py."""
import json
import random
from collections import Counter
from unittest.mock import patch

import numpy as np
import pygame
from helpers import GROUND, X, Z, flat_game, new_game

from wildern import paths
from wildern.entities.mobs import Slime, Spider
from wildern.render import Camera
from wildern.render.boxes import CENTER
from wildern.render.sky import precipitation_boxes
from wildern.settings import (
    DAY_CYCLE_LENGTH, DAY_LENGTH, SKY, TILE, WEATHER_SKY, WORLD_H,
)
from wildern.world import World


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


def test_save_compatibility(tmp_path):
    world = World("Weather", seed=123)
    with patch.object(paths, "SAVE_DIR", tmp_path):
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
    g = new_game()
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
    g = flat_game()
    x, y, z = (X + 0.5) * TILE, GROUND * TILE, (Z + 0.5) * TILE
    near = Slime(x + 20, y - 22, z)
    far = Slime(x, y - 22, z + 100)
    cave = Spider(x, y + 100, z)
    near.health = far.health = cave.health = 100
    g.slimes = [near, far]
    g.spiders = [cave]
    before = g.world.tiles.copy()
    g.world.weather = "thunderstorm"
    g.strike_lightning(X, Z)
    assert g.player.health == 70
    assert near.health == 70 and far.health == 100 and cave.health == 100
    assert (g.world.tiles == before).all()
    assert g.lightning_bolt[-1] == (x, y, z) and g.lightning_flash > 0
    # Existing player armor path is honored, rather than bypassed.
    g.player.armor = "iron_armor"
    g.strike_lightning(X, Z)
    assert g.player.health == 50.5
    # Reuse the normal mob removal/loot path on a lethal hit.
    near.health = 3
    g.strike_lightning(X, Z)
    assert near not in g.slimes
    assert g.player.inventory["slime"] == 1
    for state in ("menu", "paused"):
        g.state = state
        hp = g.player.health
        g.strike_lightning(X, Z)
        g.update_weather(10)
        assert g.player.health == hp
    g.state = "playing"
    g.world.weather = "rain"
    g.strike_lightning(X, Z)
    assert far.health == 100


def test_rain_stops_at_the_highest_block():
    world = flat_game().world
    world.weather = "rain"
    world.set(X, 15, Z, "planks")
    assert world.sky_surface(X, Z) == 15 and world.sky_surface(X, Z + 1) == GROUND
    world.tiles[X + 1, :, Z] = 0
    assert world.sky_surface(X + 1, Z) == WORLD_H
    camera = Camera((X + 0.5) * TILE, (GROUND - 2) * TILE, (Z + 0.5) * TILE)
    for time in np.arange(0, 1, 0.05):
        drops = precipitation_boxes(world, time, camera)[:, CENTER]
        column = (np.floor(drops[:, [0, 2]]) == (X, Z)).all(axis=1)
        assert (drops[column, 1] > -15).all() and (drops[~column, 1] > -WORLD_H).all()
        assert (drops[~column, 1] < -15).any()


def test_headless_gameplay_600_frames():
    g = new_game()
    g.world.weather = "thunderstorm"
    g.lightning_timer = 0.01
    frames = 0
    strikes = 0
    original_strike = g.strike_lightning

    def strike(tx, tz):
        nonlocal strikes
        strikes += 1
        original_strike(tx, tz)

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


def scene(g):
    return pygame.surfarray.array3d(g.renderer.draw(g.player_scene()))


def test_weather_sky_hides_sun():
    g = flat_game()
    g.clouds_enabled = False
    g.world_tick = g.world.day_time = DAY_LENGTH / 2
    g.player.turn(np.pi / 2, 1.28)  # up to where the sun is at noon

    def colours():
        return {tuple(color) for color in scene(g)[::4, ::4].reshape(-1, 3).tolist()}

    sun = (255, 228, 115)
    assert sun in colours() and SKY in colours()
    for weather in ("rain", "thunderstorm"):
        g.world.weather = weather
        seen = colours()
        assert sun not in seen and SKY not in seen, weather
        assert WEATHER_SKY[weather] in seen, weather
    g.world.weather = "clear"
    g.world_tick = DAY_LENGTH + 100
    assert sun not in colours()


def test_pause_screen_keeps_weather():
    g = flat_game()
    for weather in ("clear", "rain", "thunderstorm"):
        g.world.weather = weather
        g.state = "playing"
        playing = scene(g)
        g.state = "paused"
        assert (scene(g) == playing).all(), weather
    g.setup_buttons()
    g.draw_pause()
    assert g.menu_world.weather == "clear"  # the main menu stays sunny
    g.state = "menu"
    g.setup_buttons()
    g.draw_menu()
