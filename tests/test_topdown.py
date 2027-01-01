"""Tests for the game in topdown/: its tables, its levels, and playing it without a window."""
import math
import os
import random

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
    game.peaceful = True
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


def dig_down(game):
    """Digs below the player with the mouse until they are in the cave below."""
    depth, at = game.depth, center_of(game.player.cell)
    game.update(STEP, Controls(mouse=at, mine=True, mine_started=True))
    for _ in range(600):
        game.update(STEP, Controls(mouse=at, mine=not game.travelling))
        if game.travelling:
            break
    run(game, 1)
    assert game.depth == depth + 1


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


# Swimming

@pytest.fixture
def lake(game):
    """Six cells of water to the right of the player, with a shore behind it."""
    x, y = game.player.cell
    for i in range(1, 7):
        for j in range(-2, 3):
            game.level.ground[x + i, y + j] = "water"
    return game


def test_swimming_across(lake):
    far = near(lake, 7, 0)
    run(lake, 0.3, direction=(1, 0), jump=False)
    assert lake.player.swimming and lake.player.z < 0
    run(lake, 3, direction=(1, 0), jump=True)
    assert lake.player.cell[0] >= far[0] and not lake.player.swimming
    assert lake.player.health == 100 and not lake.flat


def test_space_floats_and_without_it_one_sinks(lake):
    run(lake, 0.4, direction=(1, 0))
    run(lake, 5)
    assert lake.player.z == -3 and lake.player.under_water
    run(lake, 1.5, jump=True)
    assert lake.player.z == 0 and not lake.player.under_water and not lake.player.airborne


def test_drowning(lake):
    start = lake.level.spawn
    run(lake, 0.4, direction=(1, 0))
    run(lake, 10)
    assert 0 < lake.player.breath < 15 and lake.player.health == 100
    run(lake, 1.5, jump=True)
    run(lake, 3, jump=True)
    assert lake.player.breath == 15
    run(lake, 20)
    assert 0 < lake.player.health < 100
    run(lake, 15)
    assert lake.player.cell == start and lake.player.breath == 15


def test_under_water_there_is_no_way_onto_land_or_into_holes(lake):
    hole = near(lake, 0, 0)
    run(lake, 0.4, direction=(1, 0))
    run(lake, 4)
    lake.level.dug[hole] = 3
    run(lake, 1, direction=(-1, 0))
    assert lake.player.swimming
    lake.player.stand_on(lake.level, hole)
    run(lake, 1, direction=(1, 0))
    assert lake.player.cell == hole, "the lake does not run into the hole either"


def test_water_breaks_a_fall(lake):
    lake.player.stand_on(lake.level, near(lake, 2, 0))
    lake.player.z = 9
    run(lake, 1.5)
    assert lake.player.swimming and lake.player.health == 100


# Mobs

def test_slimes_by_day_and_monsters_by_night():
    for time, kinds in ((60, {"slime"}), (260, {"zombie", "skeleton"})):
        game = Game(7)
        game.time = time
        game.player.health = 100
        for _ in range(round(40 / 0.05)):
            game.player.health = 100
            game.time = time
            game.update(0.05, Controls())
            seen = {mob.kind for mob in game.mobs.all}
            assert seen <= kinds
        assert seen == kinds
    game.time = 60
    game.update(STEP, Controls())
    assert not game.mobs.all, "they go when the sun comes up"


@pytest.mark.parametrize("kind, damage", [("slime", 8), ("zombie", 10)])
def test_mobs_come_and_hurt(game, kind, damage):
    game.peaceful = False
    game.time = 60 if kind == "slime" else 260
    mob = game.mobs.add(game.level, kind, near(game, 4, 0))
    for _ in range(600):
        game.update(STEP, Controls())
        if game.player.health < 100:
            break
    assert game.player.health == pytest.approx(100 - damage, abs=0.1)
    x = game.player.x
    run(game, 0.3)
    assert game.player.x != x, "the hit pushes the player away"
    assert mob in game.mobs.all


def test_zombies_get_over_a_block(game):
    game.peaceful = False
    game.time = 260
    for y in range(-3, 4):
        game.level.put(near(game, 2, y), "stone")
    game.mobs.add(game.level, "zombie", near(game, 5, 0))
    run(game, 8)
    assert game.player.health < 100


def test_skeletons_shoot_but_not_through_blocks(game):
    game.peaceful = False
    game.time = 260
    cell = near(game, 5, 0)
    game.mobs.add(game.level, "skeleton", cell)
    run(game, 4)
    hurt = game.player.health
    assert hurt < 95
    game.mobs.all.clear()
    game.mobs.arrows.clear()
    game.player.stand_on(game.level, game.level.spawn)
    game.player.health = 100
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            if x or y:
                for _ in range(3):
                    game.level.put(near(game, x, y), "stone")
    game.mobs.add(game.level, "skeleton", cell)
    run(game, 5)
    assert game.player.health == 100


def test_hitting_mobs(game):
    game.peaceful = False
    mob = game.mobs.add(game.level, "slime", near(game, 1, 0))
    game.update(STEP, Controls(attack=True))
    assert mob.health == 2 and mob.push[0] > 0
    game.update(STEP, Controls(attack=True))
    assert mob.health == 2, "there is a pause between two hits"
    run(game, 0.05)
    # With the mouse: that does not dig up the ground behind it.
    at = mob.x, mob.y - 5 - mob.z * 12
    game._attack_wait = 0
    game.update(STEP, Controls(mouse=at, mine=True, mine_started=True))
    assert mob.health == 1
    run(game, 0.3, mouse=at, mine=True)
    assert not game.level.dug
    run(game, 1.5, attack=True)
    assert mob not in game.mobs.all


def test_mobs_fall_into_holes(game):
    game.peaceful = False
    cell = near(game, 3, 0)
    game.level.dug[cell] = 4
    game.mobs.add(game.level, "slime", cell)
    run(game, 0.5)
    assert not game.mobs.all


# Farming

@pytest.mark.parametrize("plant", ["lettuce", "tomato"])
def test_growing_and_eating(game, plant):
    cell, seeds = near(game, 1, 1), plant + "_seeds"
    game.level.ground[cell] = "grass"
    game.level.decor.pop(cell, None)
    game.selected = seeds
    assert game.place(cell) and not game.place(cell)
    assert game.inventory[seeds] == 2
    game.mine(cell, 9.0)
    assert game.inventory[seeds] == 3 and not game.inventory[plant], "too early gives only seeds"
    game.mine(cell, 9.0)
    assert game.place(cell), "also grows on dirt"
    run(game, 60)
    assert 0.4 < game.level.ripeness(cell) < 0.6
    game.level.grow(70)
    game.mine(cell, 9.0)
    assert game.inventory[seeds] == 4 and game.inventory[plant] == 2
    assert not game.level.crops
    assert not game.eat(), "not hurt"
    game.player.health = 50
    assert game.eat() and game.player.health >= 60
    assert game.inventory[plant] == 1


def test_plants_need_soil_and_sky(game):
    game.selected = "tomato_seeds"
    cell = near(game, 1, 1)
    for ground in ("sand", "water"):
        game.level.ground[cell] = ground
        assert not game.place(cell)
    game.level.ground[cell] = "grass"
    game.level.dug[cell] = 2
    assert not game.place(cell), "that is stone"
    dig_down(game)
    assert not any(game.can_place(near(game, x, y)) for x in (-1, 0, 1) for y in (-1, 1))


def test_wild_plants_give_seeds(game):
    cell = near(game, 1, 1)
    game.level.ground[cell] = "grass"
    game.level.decor[cell] = 2
    game.mine(cell, 9.0)
    assert game.inventory["lettuce_seeds"] == 4 and game.inventory["dirt"] == 1


# Mining with the mouse

def test_trees_can_be_clicked_on_their_leaves(game):
    tree = near(game, 0, 2)
    game.level.put(tree, "tree")
    x, y = center_of(tree)
    assert game.cell_under((x, y - 28)) == tree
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
    run(game, 0.45)
    assert game.travelling
    run(game, 1)
    assert game.depth == 1 and not game.travelling and game.curtain == 0
    assert not game.flat and game.flatness == 0
    assert game.player.cell == cell


def test_one_spot_can_be_dug_for_ever(game):
    cell = game.player.cell
    for depth in range(1, 8):
        dig_down(game)
        assert game.player.health == 100, "digging down is safe"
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


def test_holes_have_walls(game):
    cell = game.player.cell
    game.player.x += 6  # Partly over the edge
    for _ in range(2):
        game.mine(cell, 9.0)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            run(game, 0.5, direction=(x, y))
            assert game.player.cell == cell, "nobody can walk out of a hole"
    # Holding the button on the side takes it away as deep as the player is, and no deeper.
    side = near(game, 1, 0)
    at = center_of(side)
    game.update(STEP, Controls(mouse=at, mine=True, mine_started=True))
    run(game, 3, mouse=at, mine=True)
    assert game.level.dug[side] == 2
    run(game, 0.5, direction=(1, 0))
    assert game.player.cell == side
    run(game, 0.5, direction=(1, 0))
    assert game.player.cell == side, "behind it is the next wall"
    # A new click does go deeper.
    at = center_of(cell)
    game.update(STEP, Controls(mouse=at, mine=True, mine_started=True))
    run(game, 0.8, mouse=at, mine=True)
    assert game.level.dug[cell] == 3
    run(game, 0.5, direction=(-1, 0))
    run(game, 0.5, direction=(1, 0))
    assert game.player.cell == cell, "stepping down works, back up does not"


@pytest.mark.parametrize("seed", range(4))
def test_nobody_slips_out_of_a_hole(game, seed):
    """Walks about at random, also in slow frames, in a hole with a tree at its edge."""
    rng = random.Random(seed)
    inside = {near(game, x, y) for x, y in ((0, 0), (1, 0), (1, 1), (2, 1))}
    for cell in inside:
        game.level.dug[cell] = 2
    game.level.put(near(game, 2, 0), "tree")
    for _ in range(3000):
        controls = Controls((rng.randint(-1, 1), rng.randint(-1, 1)), jump=rng.random() < 0.3)
        for _ in range(rng.randint(1, 4)):
            game.update(rng.choice((STEP, 0.05)), controls)
            assert game.player.cell in inside


def test_jumping_gets_one_layer_up_and_the_angle_ends(game):
    cell, up = game.player.cell, near(game, 1, 0)
    for _ in range(2):
        game.mine(cell, 9.0)
    run(game, 0.5, direction=(1, 0), jump=True)
    assert game.player.cell == cell, "two layers are too high"
    run(game, 0.5)
    game.mine(up, 9.0)
    run(game, 0.25, direction=(1, 0), jump=True)
    assert game.player.cell == up
    run(game, 0.5)
    assert game.player.layer == 1 and game.flat
    run(game, 0.6, direction=(1, 0), jump=True)
    run(game, 0.5)
    assert game.player.layer == 0 and not game.flat and game.flatness == 0


def test_jumping_over_a_hole(game):
    dig_through(game, near(game, 1, 0))
    run(game, 0.45, direction=(1, 0), jump=True)
    run(game, 0.5)
    assert game.depth == 0 and game.player.cell[0] == game.level.spawn[0] + 2


def test_a_jump_is_one_and_a_half_blocks_high(game):
    highest = 0
    for i in range(60):
        game.update(STEP, Controls(jump=i == 0))
        highest = max(highest, game.player.z)
    assert highest == pytest.approx(1.5, abs=0.02)
    assert game.player.z == 0 and not game.player.airborne


def test_stacking_and_climbing_blocks(game):
    low, high = near(game, 1, 0), near(game, 2, 0)
    assert game.place(low) and game.place(high) and game.place(high)
    assert (game.level.height(low), game.level.height(high)) == (1, 2)
    run(game, 0.5, direction=(1, 0))
    assert game.player.z == 0, "walking does not get up a block"
    run(game, 0.25, direction=(1, 0), jump=True)
    run(game, 0.4)
    assert game.player.cell == low and game.player.z == 1
    run(game, 0.25, direction=(1, 0), jump=True)
    run(game, 0.4)
    assert game.player.cell == high and game.player.z == 2
    run(game, 1, direction=(1, 0))
    assert game.player.z == 0, "falls off the far side"
    run(game, 1.5, direction=(-1, 0), jump=True)
    assert game.player.z < 2 and game.player.cell[0] > high[0], "two blocks are too high"
    game.mine(high, 9.0)
    assert game.level.height(high) == 1, "the highest block goes first"
    game.mine(high, 9.0)
    assert high not in game.level.objects and game.inventory["planks"] == 19


def test_stacks_have_a_limit_and_torches_end_them(game):
    cell = near(game, 1, 1)
    for _ in range(9):
        game.place(cell)
    assert game.level.height(cell) == 6
    other = near(game, -1, 1)
    assert game.place(other)
    game.selected = "torch"
    assert game.place(other) and not game.place(other)
    assert game.level.things(other) == ["planks", "torch"]


def test_building_up_below_oneself(game):
    cell = game.player.cell
    assert not game.place(cell)
    run(game, 0.2, jump=True)
    assert game.place(cell)
    run(game, 0.5)
    assert game.player.z == 1 and game.player.cell == cell


def test_blocks_fill_a_hole(game):
    cell = near(game, 1, 0)
    for _ in range(2):
        game.mine(cell, 9.0)
    assert game.place(cell)
    assert game.level.height(cell) == -1
    assert game.place(cell)
    run(game, 0.2, direction=(1, 0))
    assert game.player.cell == cell and game.player.z == 0


def stand_on_pillar(game, blocks=3):
    cell = game.player.cell
    for _ in range(blocks):
        game.level.put(cell, "stone")
    game.player.stand_on(game.level, cell)
    return cell


def click_at(cell, height):
    """Where the top of a block is in the picture."""
    x, y = center_of(cell)
    return x, y - height * 12


def test_building_a_bridge_over_water(game):
    stand_on_pillar(game)
    x, y = game.player.cell
    for i in range(1, 6):
        cell = x + i, y
        game.level.ground[cell] = "water"
        spot = game.spot_for_placing(click_at(cell, 3))
        assert spot == (cell, 2)
        assert game.place(*spot)
        assert not game.place(*spot), "there is a block already"
        run(game, 1, direction=(1, 0), mouse=click_at(cell, 3))
        game.player.stand_on(game.level, cell)
        assert game.player.z == 3
    assert game.inventory["planks"] == 15
    run(game, 0.3)
    assert game.player.z == 3 and not game.player.airborne


def test_a_bridge_needs_a_block_next_to_it(game):
    cell = stand_on_pillar(game)
    assert not game.can_place((cell[0] + 2, cell[1]), 2)
    assert not game.can_place((cell[0] + 1, cell[1] + 1), 2)
    assert game.can_place((cell[0] + 1, cell[1]), 2)
    game.selected = "torch"
    assert not game.can_place((cell[0] + 1, cell[1]), 2)
    game.selected = "planks"
    # Without a pillar below the player, a click means the ground.
    other = Game(7)
    spot = other.player.cell[0] + 1, other.player.cell[1]
    assert other.spot_for_placing(center_of(spot)) == (spot, None)


@pytest.mark.parametrize("bottom, fits", [(1, False), (2, True)])
def test_walking_under_a_bridge(game, bottom, fits):
    cell = near(game, 1, 0)
    game.level.put(cell, "planks", bottom)
    x = game.player.x
    run(game, 0.5, direction=(1, 0))
    assert (game.player.x > x + 30) == fits and game.player.z == 0
    if fits:
        game.player.stand_on(game.level, cell)
        game.player.z = game.player.ground = 0
        highest = 0
        for i in range(40):
            game.update(STEP, Controls(jump=i == 0))
            highest = max(highest, game.player.z)
        assert 0 < highest <= bottom - 1.7 + 0.001, "the head bumps into it"


def test_mining_a_bridge(game):
    pillar = stand_on_pillar(game)
    cell = pillar[0] + 1, pillar[1]
    assert game.place(cell, 2)
    game.selected = "torch"
    assert game.place(cell, 3)
    at = click_at(cell, 3)
    assert game.spot_at(at)[0] == cell
    game.mine(cell, 9.0, 2)
    assert game.level.bridges[cell] == {2: "planks"}, "the torch on it goes first"
    game.mine(cell, 9.0, 2)
    assert cell not in game.level.bridges and game.inventory["planks"] == 20
    # The ground below a bridge can still be dug and built on.
    game.selected = "planks"
    game.place(cell, 2)
    game.mine(cell, 9.0)
    assert game.level.dug[cell] == 1
    for _ in range(5):
        game.place(cell)
    assert game.level.height(cell) == 2, "fills up to the bridge"


def test_a_bridge_carries_over_a_hole(game):
    pillar = stand_on_pillar(game, 1)
    cell = pillar[0] + 1, pillar[1]
    game.level.dug[cell] = 4
    assert game.place(cell, 0)
    run(game, 0.2, direction=(1, 0))
    run(game, 0.5)
    assert game.player.cell == cell and game.depth == 0 and not game.travelling
    game.mine(cell, 9.0, 0)
    run(game, 2)
    assert game.depth == 1


def drop(game, blocks):
    """Falls on flat ground, and returns the health that it took."""
    game.player.stand_on(game.level, game.player.cell)
    game.player.z = blocks
    game.player.health = 100
    run(game, 0.8)
    assert game.player.z == 0
    return 100 - game.player.health


def test_falling_too_far_hurts(game):
    run(game, 1, jump=True)
    assert drop(game, 3) == 0
    assert drop(game, 4) == pytest.approx(25, abs=1)
    assert drop(game, 6) == pytest.approx(75, abs=1)
    before = game.player.health
    run(game, 10)
    assert game.player.health == pytest.approx(before + 10, abs=0.1)
    run(game, 90)
    assert game.player.health == 100


def test_jumping_off_the_highest_stack_is_deadly(game):
    start = game.level.spawn
    x, y = near(game, 3, 0)
    for _ in range(6):
        game.level.put((x, y), "stone")
    game.player.stand_on(game.level, (x, y))
    assert game.player.z == 6
    run(game, 0.3, direction=(1, 0), jump=True)
    for _ in range(60):
        game.update(STEP, Controls())
        if game.travelling:
            break
    assert game.travelling and game.player.health == 0
    run(game, 0.5)
    assert game.player.cell == start and game.depth == 0
    assert game.player.health == pytest.approx(60, abs=1)
    assert not any(game.inventory.values())


def test_dying_in_a_cave_leads_back_to_the_island(game):
    spawn = game.level.spawn
    dig_down(game)
    game.player.hurt(90)
    game.player.z = 5
    run(game, 1.5)
    assert game.depth == 0 and game.player.cell != spawn, "not into the hole at the start"
    assert game.player.health == pytest.approx(60, abs=2)


def test_falling_in_from_the_top_of_a_hole_hurts(game):
    hole = near(game, 1, 0)
    dig_through(game, hole)
    run(game, 0.25, direction=(1, 0))
    run(game, 1.5)
    assert game.depth == 1
    assert game.player.health == pytest.approx(50, abs=2)


def test_clicks_go_to_the_block_in_front(game):
    cell = near(game, 1, 1)
    game.place(cell)
    game.place(cell)
    x, y = center_of(cell)
    assert game.cell_under((x, y - 30)) == cell
    assert game.cell_under((x, y - 34)) != cell
    game.flat = True
    assert game.cell_under((x, y - 30)) != cell


def test_the_angle_does_not_follow_the_player_away_from_a_hole(game):
    game.mine(near(game, 0, 1), 9.0)
    run(game, 0.5)
    assert game.flat
    run(game, 1, direction=(0, -1))
    assert not game.flat and game.flatness == 0


def test_landing_in_an_old_hole(game):
    cell = game.player.cell
    game.world.level(1).objects.pop(cell, None)
    game.world.level(1).dig(cell)
    dig_through(game, cell)
    run(game, 1)
    assert game.depth == 1 and game.flat and game.portal()
    game.travel()
    run(game, 1)
    assert game.depth == 0 and not game.flat and game.player.layer == 0


def test_torches_do_not_float_over_holes(game):
    hole = near(game, 1, 0)
    dig_through(game, hole)
    game.selected = "torch"
    assert not game.place(hole)


def test_cave_mouth_and_back(game):
    mouth = game.world.mouth
    game.player.stand_on(game.level, (mouth[0], mouth[1] + 1))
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
    game.peaceful = True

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

    key(pygame.KSCAN_SPACE)
    assert game.player.airborne and game.player.z > 0
    key(pygame.KSCAN_SPACE, pygame.KEYUP)
    for _ in range(60):
        app.frame(STEP)
    assert not game.player.airborne

    key(pygame.KSCAN_7)
    assert game.selected == "torch"
    send(pygame.MOUSEWHEEL, x=0, y=-1)
    assert game.selected == "dirt"
    key(pygame.KSCAN_0)
    assert game.selected == "lettuce_seeds"
    key(pygame.KSCAN_8)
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
