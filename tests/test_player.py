"""Moving, looking, mining, placing and fighting in 3D: python -m pytest tests/test_player.py."""
import math
import random
from unittest.mock import patch

import pygame
import pytest
from helpers import GROUND, STEP, X, Z, blocks_from, flat_game, hold

from wildern.blocks import MINING_SECONDS
from wildern.entities.mobs import Slime, Spider, Zombie
from wildern.entities.physics import cast_ray, solid_cells
from wildern.game import window
from wildern.settings import (
    DAY_CYCLE_LENGTH, MOUSE_SENSITIVITY, NIGHT_START, TILE, WIDTH, WORLD_D,
)


@pytest.mark.parametrize("keys, forward, right", [
    ((pygame.K_w, pygame.K_UP), 1, 0),
    ((pygame.K_s, pygame.K_DOWN), -1, 0),
    ((pygame.K_a, pygame.K_LEFT), 0, -1),
    ((pygame.K_d, pygame.K_RIGHT), 0, 1),
])
def test_wasd_and_arrows_move_relative_to_the_view(keys, forward, right):
    for key in keys:
        game = flat_game()
        for yaw in (0, math.pi / 2, 2.5):
            game.player.yaw = yaw
            start = game.player.x, game.player.z
            hold(game, key, frames=20)
            dx, dz = blocks_from(game, start)
            ahead = dx * math.cos(yaw) + dz * math.sin(yaw)
            aside = -dx * math.sin(yaw) + dz * math.cos(yaw)
            distance = 210 * game.player.character["speed"] * 20 * STEP / TILE
            assert ahead == pytest.approx(forward * distance, abs=1e-6)
            assert aside == pytest.approx(right * distance, abs=1e-6)


def test_diagonal_is_not_faster_and_only_space_jumps():
    game = flat_game()
    start = game.player.x, game.player.z
    hold(game, pygame.K_w, pygame.K_d, frames=30)
    assert math.hypot(*blocks_from(game, start)) == pytest.approx(
        210 * game.player.character["speed"] * 0.5 / TILE)
    assert game.player.on_ground
    hold(game, pygame.K_SPACE)
    assert not game.player.on_ground and game.player.vy < 0


def test_blocks_stop_the_player_on_every_side():
    for key, (dx, dz) in {pygame.K_w: (1, 0), pygame.K_s: (-1, 0),
                          pygame.K_a: (0, -1), pygame.K_d: (0, 1)}.items():
        game = flat_game()
        for x in range(-2, 3):
            for z in range(-2, 3):
                if max(abs(x), abs(z)) == 2:
                    game.world.set(X + x, GROUND - 1, Z + z, "stone")
                    game.world.set(X + x, GROUND - 2, Z + z, "wood")
        hold(game, key, frames=60)
        assert not solid_cells(game.player.box(), game.world)
        moved = blocks_from(game, ((X + 0.5) * TILE, (Z + 0.5) * TILE))
        assert moved == pytest.approx((dx * 1.125, dz * 1.125), abs=1e-3)


def test_world_edges_hold_the_player():
    game = flat_game()
    game.player.yaw = math.pi / 2
    hold(game, pygame.K_w, frames=600)
    assert game.player.z == WORLD_D * TILE - game.player.width / 2


def test_long_falls_hurt():
    game = flat_game()
    game.player.y -= 5 * TILE
    hold(game, frames=120)
    assert game.player.on_ground and game.player.health == 100
    game.player.y -= 14 * TILE
    hold(game, frames=120)
    assert game.player.on_ground and game.player.health < 100


def test_fallen_sand_does_not_trap_the_player():
    game = flat_game()
    game.world.set(X, GROUND - 1, Z, "sand")
    hold(game)
    assert not solid_cells(game.player.box(), game.world)
    assert game.player.y + game.player.height == (GROUND - 1) * TILE


@patch.object(window, "CAN_LOCK_MOUSE", True)
def test_looking_with_mouse_and_keys():
    game = flat_game()
    game.mouse_captured = True
    keys = {pygame.K_q: False, pygame.K_e: False}
    with patch.object(pygame.mouse, "get_rel", lambda: (100, -50)):
        game.update_look(keys, STEP)
    assert 0 < game.player.yaw < 1 and 0 < game.player.pitch < 1
    with patch.object(pygame.mouse, "get_rel", lambda: (0, -5000)):
        game.update_look(keys, STEP)
    assert game.player.pitch < math.pi / 2
    yaw = game.player.yaw
    with patch.object(pygame.mouse, "get_rel", lambda: (0, 0)):
        game.update_look({**keys, pygame.K_e: True}, 0.1)
    assert game.player.yaw > yaw


@patch.object(window, "CAN_LOCK_MOUSE", False)
def test_looking_around_where_the_mouse_cannot_be_locked():
    """In WSL the view follows the cursor, and keeps turning while it is at the edge."""
    game = flat_game()
    game.update_mouse_capture()
    assert game.mouse_captured and not pygame.event.get_grab()

    def look(position, focused=True):
        before = game.player.yaw
        with patch.object(pygame.mouse, "get_pos", lambda: position), \
                patch.object(pygame.mouse, "get_focused", lambda: focused):
            game.update_look({pygame.K_q: False, pygame.K_e: False}, STEP)
        return math.remainder(game.player.yaw - before, math.tau)

    assert look((480, 270)) == 0  # no jump at the start
    assert look((530, 270)) == pytest.approx(50 * MOUSE_SENSITIVITY)
    assert look((530, 270)) == 0
    look((WIDTH - 1, 270))
    assert look((WIDTH - 1, 270)) > 0 and look((WIDTH - 1, 270)) > 0
    look((0, 270))
    assert look((0, 270)) < 0
    assert look((0, 270), focused=False) == 0
    assert look((480, 270)) == 0  # nor when the cursor comes back


def test_mouse_is_captured_only_while_playing():
    game = flat_game()
    game.update_mouse_capture()
    assert game.mouse_captured
    game.inventory_open = True
    game.update_mouse_capture()
    assert not game.mouse_captured
    game.inventory_open = False
    game.handle_playing_key(pygame.K_ESCAPE)
    game.update_mouse_capture()
    assert game.state == "paused" and not game.mouse_captured


def test_rays_report_the_side_they_hit():
    world = flat_game().world
    world.set(X, 10, Z, "stone")
    middle = [(X + 0.5) * TILE, 10.5 * TILE, (Z + 0.5) * TILE]
    for axis in range(3):
        for sign in (-1, 1):
            origin, direction = list(middle), [0, 0, 0]
            origin[axis] -= sign * 3 * TILE
            direction[axis] = sign
            hit = cast_ray(world, origin, direction, 5 * TILE)
            assert hit.cell == (X, 10, Z) and hit.distance == pytest.approx(2.5 * TILE)
            assert hit.face == tuple(-sign if i == axis else 0 for i in range(3))
            assert cast_ray(world, origin, direction, 2 * TILE) is None


def test_mining_and_placing_where_the_player_looks():
    game = flat_game("dirt")
    game.player.pitch = -math.pi / 4
    target = game.targeted_block().cell
    assert target[1] == GROUND and target[0] > X
    game.mine_targeted_block(0.1)
    assert 0 < game.mining_progress() < 1 and game.world.get(*target) == "dirt"
    game.mine_targeted_block(1)
    assert game.world.get(*target) is None and game.player.inventory["dirt"] == 1
    assert game.mining_progress() is None and game.mining_particles
    # The block now under the crosshair is behind the hole; placing fills the hole again.
    game.player.selected = "dirt"
    game.use_targeted_block()
    assert game.world.get(*target) == "dirt" and game.player.inventory["dirt"] == 0


def test_out_of_reach_and_bedrock():
    game = flat_game()
    game.player.pitch = 0
    assert game.targeted_block() is None
    game.world.set(X + 2, GROUND - 2, Z, "bedrock")
    game.mine_targeted_block(100)
    assert game.world.get(X + 2, GROUND - 2, Z) == "bedrock"


def test_blocks_are_not_placed_into_bodies():
    game = flat_game()
    game.player.selected = "stone"
    game.player.inventory["stone"] = 2
    game.place_block((X, GROUND - 1, Z))
    game.zombies = [Zombie.on_block(X + 2, GROUND, Z)]
    game.place_block((X + 2, GROUND - 1, Z))
    assert game.player.inventory["stone"] == 2
    game.place_block((X + 3, GROUND - 1, Z))
    assert game.world.get(X + 3, GROUND - 1, Z) == "stone"


def test_beds_set_the_spawn_point_and_skip_the_night():
    game = flat_game()
    bed = (X + 2, GROUND - 2, Z)
    game.world.set(*bed, "bed")
    game.world_tick = NIGHT_START + 5
    game.use_targeted_block()
    assert game.world.spawn == list(bed) and game.world_tick == DAY_CYCLE_LENGTH - 8
    game.player.health = 0
    game.respawn_player()
    assert game.player.box().high[1] == bed[1] * TILE
    game.break_block(bed)
    assert game.world.spawn is None


def test_hitting_the_mob_in_front():
    game = flat_game()
    ahead, behind = Zombie.on_block(X + 2, GROUND, Z), Zombie.on_block(X - 2, GROUND, Z)
    game.zombies = [ahead, behind]
    game.attack()
    assert ahead.health == ahead.max_health - 1 and behind.health == behind.max_health
    game.player.attack_cooldown = 0
    game.world.set(X + 1, GROUND - 2, Z, "stone")  # a wall in between
    game.attack()
    assert ahead.health == ahead.max_health - 1
    game.world.set(X + 1, GROUND - 2, Z, None)
    for _ in range(10):
        game.player.attack_cooldown = 0
        game.attack()
    assert game.zombies == [behind] and game.player.inventory["rotten_flesh"] == 1


def test_mobs_chase_in_all_directions_and_hit():
    random.seed(4)
    for kind in (Slime, Zombie, Spider):
        for dx, dz in ((5, 0), (-3, 4), (0, -5)):
            game = flat_game()
            mob = kind.on_block(X + dx, GROUND, Z + dz)
            for _ in range(900):
                mob.update(game.world, game.player, STEP)
            assert game.player.health < 100, (kind, dx, dz)
            assert not solid_cells(mob.box(), game.world)


def test_workbench_must_be_near_and_in_sight():
    game = flat_game()
    game.world.set(X + 2, GROUND - 1, Z + 1, "workbench")
    assert game.nearby_workbench()
    game.player.x -= 4 * TILE
    assert not game.nearby_workbench()


def test_every_block_has_a_mining_time():
    from wildern.blocks import BLOCKS, FLUID_TILES
    assert set(MINING_SECONDS) == set(BLOCKS) - FLUID_TILES - {None, "bedrock"}
