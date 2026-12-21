"""Plains music tests: python -m pytest tests/test_music.py (dummy audio, no speakers needed)."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
import pytest
pygame = main.pygame


def run_for(game, seconds, dt=0.05):
    for _ in range(int(seconds / dt)):
        game.world_tick += dt
        game.update_music(dt)


def in_world(at_tick):
    g = main.Game()
    assert g.music_path is not None and g.music_path.name == "Wildern.mp3"
    g.state = "playing"
    g.world_tick = at_tick
    return g


def test_song_ships_in_assets():
    assert main.find_asset(main.PLAINS_MUSIC) == Path(main.__file__).resolve().parent / "assets" / "Wildern.mp3"


def test_level_follows_day_and_night():
    assert main.plains_music_level(10) == 1.0
    assert 0 < main.plains_music_level(main.DAY_LENGTH - 4) < 1
    assert main.plains_music_level(main.NIGHT_START + 1) == 0.0
    assert main.plains_music_level(main.DAY_CYCLE_LENGTH + 10) == 1.0


def test_plays_and_loops_by_day():
    g = in_world(10)
    run_for(g, 3)
    assert g.music_playing and pygame.mixer.music.get_busy()
    assert g.music_volume == pytest.approx(1.0)


def test_fades_out_at_night_and_returns_next_day():
    g = in_world(main.DAY_LENGTH - 12)
    run_for(g, 4)
    assert g.music_volume == pytest.approx(1.0)
    volumes = []
    for _ in range(int(8 / 0.05)):
        g.world_tick += 0.05
        g.update_music(0.05)
        volumes.append(g.music_volume)
    assert volumes == sorted(volumes, reverse=True)
    assert all(b - a > -0.01 for a, b in zip(volumes[1:], volumes))
    run_for(g, 2)
    assert not g.music_playing and not pygame.mixer.music.get_busy()
    run_for(g, main.NIGHT_LENGTH - 20)
    assert not g.music_playing
    run_for(g, 20)
    assert g.music_playing and g.music_volume == pytest.approx(1.0)


def test_silent_on_menu():
    g = main.Game()
    for _ in range(40):
        g.update_music(0.05)
    assert not g.music_playing
