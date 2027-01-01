"""Tests for the game in topdown/: its tables, its levels, and playing it without a window."""
import math
import os

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from topdown import lights, map_generator  # noqa: E402
from topdown.app import App  # noqa: E402
from topdown.catalog import (  # noqa: E402
    DIG_SECONDS, ITEMS, LAYERS, OBJECTS, is_tree)
from topdown.game import Controls, Game, center_of  # noqa: E402
from topdown.map_data import MapData  # noqa: E402
from topdown.player import SPEED  # noqa: E402
from topdown.sprites import ASSETS  # noqa: E402
from topdown.world import World  # noqa: E402

STEP = 1 / 60
SEEDS = range(1, 31)


@pytest.fixture
def game():
    """On an empty field, so that nothing is in the way; the cave mouth stays far off."""
    game = Game(7)
    for cell in [c for c in game.level.objects if math.dist(c, game.level.spawn) < 8]:
        del game.level.objects[cell]
    return game


def near(game, x, y):
    return game.player.cell[0] + x, game.player.cell[1] + y


def run(game, seconds, **controls):
    for _ in range(round(seconds / STEP)):
        game.update(STEP, Controls(**controls))


def dig_through(game, cell):
    for _ in range(4):
        game.mine(cell, 9.0)


# Tables

def test_objects_lie_inside_their_sheets_and_drop_items():
    for name, row in OBJECTS.items():
        width, height = pygame.image.load(ASSETS / f"{row['sheet']}.png").get_size()
        x, y, w, h = row["region"]
        assert x + w * row.get("frames", 1) <= width and y + h <= height, name
        if "seconds" in row:
            assert row["drop"] in ITEMS and row["amount"] > 0, name


def test_items_have_icons_and_can_be_placed():
    assert pygame.image.load(ASSETS / "items.png").get_width() == len(ITEMS) * 16
    for name, row in ITEMS.items():
        assert row.get("places", "stone") in OBJECTS, name


def test_layers_give_items():
    for layers in LAYERS.values():
        assert all(item in ITEMS and item in DIG_SECONDS for item in layers)


# Levels

@pytest.mark.parametrize("seed", SEEDS)
def test_island(seed):
    level = map_generator.island(seed)
    cells = set(map_generator.reachable(level))
    mouth = next(cell for cell, name in level.objects.items() if name == "cave_mouth")
    assert (mouth[0], mouth[1] + 1) in cells
    assert len(cells) > 800
    assert level.spawn not in level.objects
    assert any(map(is_tree, level.objects.values()))
    edge = [cell for cell in level.ground if 0 in cell or 95 in cell]
    assert all(level.ground[cell] == "water" for cell in edge)


@pytest.mark.parametrize("seed", SEEDS)
def test_caves(seed):
    world = World(seed)
    for depth in (1, 2):
        assert {"coal", "copper", "iron"} <= set(world.level(depth).objects.values())
    assert world.level(1).objects[world.mouth] == "ladder"
    assert world.level(1).spawn not in world.level(1).objects


def test_same_seed_gives_the_same_levels():
    first, second = World(7), World(7)
    for depth in range(3):
        assert first.level(depth).objects == second.level(depth).objects
        assert first.level(depth).ground == second.level(depth).ground
    assert first.level(1).objects != first.level(2).objects


def test_dug_ground_has_no_shore():
    level = MapData((2, 1))
    level.ground = {(0, 0): "sand", (1, 0): "grass"}
    assert level.edge_mask((0, 0)) == 2
    level.dig((1, 0))
    assert level.edge_mask((0, 0)) == 0


# Walking

@pytest.mark.parametrize("direction", [(1, 0), (-1, 0), (0, 1), (0, -1)])
def test_walking(game, direction):
    x, y = game.player.x, game.player.y
    run(game, 0.5, direction=direction)
    moved = game.player.x - x, game.player.y - y
    assert moved == pytest.approx([side * SPEED * 0.5 for side in direction], abs=0.01)
    assert game.player.facing == direction and game.player.motion == "walk"
    run(game, 0.1)
    assert game.player.motion == "idle"


def test_diagonals_are_not_faster(game):
    x, y = game.player.x, game.player.y
    run(game, 0.5, direction=(1, 1))
    assert math.dist((x, y), (game.player.x, game.player.y)) == pytest.approx(SPEED / 2, abs=0.1)


def test_blocks_stop_the_player_until_mined(game):
    cell = near(game, 2, 0)
    assert not game.place(game.player.cell), "cannot place on the player"
    assert not game.place(near(game, 6, 0)), "cannot place far away"
    assert game.place(cell)
    assert game.inventory["planks"] == 19
    x = game.player.x
    run(game, 1, direction=(1, 0))
    assert game.player.x < x + 24 and game.player.motion == "idle"
    game.mine(cell, 0.3)
    assert game.player.using and cell in game.level.objects
    game.mine(cell, 0.3)
    assert cell not in game.level.objects and game.inventory["planks"] == 20
    assert not game.flat, "only digging makes the picture flat"
    run(game, 1, direction=(1, 0))
    assert game.player.x > x + 40


def test_water_stops_the_player(game):
    game.level.ground[near(game, 1, 0)] = "water"
    x = game.player.x
    run(game, 1, direction=(1, 0))
    assert game.player.x < x + 8
    assert game.level.work_at(near(game, 1, 0)) is None


# Mining with the mouse

def test_trees_can_be_clicked_on_their_leaves(game):
    tree = near(game, 0, 2)
    game.level.put(tree, "tree")
    x, y = center_of(tree)
    assert game.cell_for_mining((x, y - 28)) == tree
    game.mine(tree, 2.0)
    assert game.inventory["wood"] == 3


def test_holding_on_after_mining_does_not_dig(game):
    cell = near(game, 1, 0)
    game.level.put(cell, "torch")
    at = center_of(cell)
    game.update(STEP, Controls(mouse=at, mine=True, mine_started=True))
    run(game, 1, mouse=at, mine=True)
    assert cell not in game.level.objects and cell not in game.level.dug
    assert not game.player.using
    game.update(STEP, Controls(mouse=at, mine=True, mine_started=True))
    run(game, 0.4, mouse=at, mine=True)
    assert game.level.dug[cell] == 1


def test_a_block_placed_while_digging_starts_from_zero(game):
    cell = near(game, 1, 1)
    game.level.ground[cell] = "grass"
    game.mine(cell, 0.3)
    assert game.place(cell)
    game.mine(cell, 0.3)
    assert cell in game.level.objects


# Digging down

@pytest.mark.parametrize("ground", LAYERS)
def test_every_layer_gives_its_item(game, ground):
    cell = near(game, 1, 1)
    game.level.ground[cell] = ground
    game.level.decor[cell] = 0
    for item in LAYERS[ground]:
        before = game.inventory[item]
        game.mine(cell, 9.0)
        assert game.inventory[item] == before + 1
    assert game.level.is_hole(cell) and cell not in game.level.decor
    assert not game.level.can_dig(cell), "from here on it goes on in the cave below"


def test_digging_is_flat_until_landing_in_a_cave(game):
    assert not game.flat
    cell = game.player.cell
    game.mine(cell, 9.0)
    assert game.flat
    run(game, 0.5)
    assert game.flatness == 1
    for _ in range(3):
        game.mine(cell, 9.0)
    run(game, 0.1)
    assert game.travelling
    run(game, 1)
    assert game.depth == 1 and not game.travelling and game.curtain == 0
    assert not game.flat and game.flatness == 0
    assert game.player.cell == cell


def test_one_spot_can_be_dug_for_ever(game):
    cell = game.player.cell
    for depth in range(1, 8):
        dig_through(game, cell)
        run(game, 1)
        assert game.depth == depth and game.player.cell == cell
    # And all the way back up, by the ladders that were left at every landing.
    for depth in range(6, -1, -1):
        assert game.portal_label() == "climb up"
        game.travel()
        run(game, 1)
        assert game.depth == depth
        assert not game.level.is_solid(game.player.cell)
        assert not game.level.is_hole(game.player.cell)
    assert game.level.is_hole(cell), "the hole is still there"


def test_walking_into_a_hole_and_closing_one(game):
    hole = near(game, 1, 0)
    dig_through(game, hole)
    run(game, 0.2)
    assert game.depth == 0, "a hole next to the player does nothing"
    assert game.place(hole)
    assert not game.level.is_hole(hole)
    game.mine(hole, 9.0)
    assert game.level.is_hole(hole)
    run(game, 1, direction=(1, 0))
    assert game.depth == 1


def test_cave_mouth_and_back(game):
    mouth = game.world.mouth
    game.player.stand_on((mouth[0], mouth[1] + 1))
    assert game.portal_label() == "enter the cave"
    assert not game.level.can_place((mouth[0], mouth[1] + 1)), "the way in cannot be blocked"
    game.travel()
    run(game, 1)
    assert game.depth == 1 and game.portal() == mouth
    game.travel()
    run(game, 1)
    assert game.depth == 0 and game.player.cell == (mouth[0], mouth[1] + 1)


def test_lights_only_show_in_the_dark():
    assert lights.strength(lights.sky_color(100)) == 0
    assert lights.strength(lights.CAVE_COLOR) == 1


# The window, with the events that a real mouse and keyboard send

def test_playing_with_mouse_and_keyboard(monkeypatch):
    app = App(seed=7)
    mouse = [0, 0]
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: tuple(mouse))

    def send(kind, **values):
        pygame.event.post(pygame.event.Event(kind, **values))
        app.frame(STEP)

    def key(scancode, kind=pygame.KEYDOWN):
        send(kind, key=0, scancode=scancode, mod=0, unicode="")

    drifted = app.title.camera.x, app.title.camera.y
    for _ in range(60):
        app.frame(STEP)
    assert (app.title.camera.x, app.title.camera.y) != drifted
    send(pygame.KEYDOWN, key=pygame.K_RETURN, scancode=pygame.KSCAN_RETURN)
    game = app.game
    assert game, "Enter starts the game"

    x = game.player.x
    key(pygame.KSCAN_D)
    for _ in range(10):
        app.frame(STEP)
    key(pygame.KSCAN_D, pygame.KEYUP)
    assert game.player.x > x
    x = game.player.x
    for _ in range(60):  # Also lets the camera come to rest
        app.frame(STEP)
    assert game.player.x == x

    key(pygame.KSCAN_7)
    assert game.selected == "torch"
    send(pygame.MOUSEWHEEL, x=0, y=-1)
    assert game.selected == "dirt"
    send(pygame.MOUSEWHEEL, x=0, y=1)
    cell = near(game, 1, 1)
    game.level.objects.pop(cell, None)
    for i in (0, 1):
        corner = app.camera.corner[i]
        mouse[i] = (center_of(cell)[i] - corner) * app.scale
    send(pygame.MOUSEBUTTONDOWN, button=3, pos=tuple(mouse))
    assert game.level.objects[cell] == "torch"
    send(pygame.MOUSEBUTTONDOWN, button=1, pos=tuple(mouse))
    for _ in range(30):
        app.frame(STEP)
    send(pygame.MOUSEBUTTONUP, button=1, pos=tuple(mouse))
    assert cell not in game.level.objects and not game.player.using
    send(pygame.QUIT)
    assert not app.running


def test_flat_and_tilted_pictures_differ():
    app = App(seed=7)
    app.play()
    app.frame(STEP)
    tilted = pygame.image.tobytes(app.screen, "RGB")
    app.game.flat, app.game.flatness = True, 1.0
    app.frame(STEP)
    assert pygame.image.tobytes(app.screen, "RGB") != tilted
