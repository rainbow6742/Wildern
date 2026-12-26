"""What ends up on screen: python -m pytest tests/test_rendering.py."""
import math

import numpy as np
import pygame
import pytest
from helpers import GROUND, X, Z, flat_game

from wildern.blocks import BLOCKS, LAVA_TILES, MINING_SECONDS
from wildern.entities.mobs import Fish, Larom, Slime, Spider, Squid, Zombie
from wildern.render import Camera
from wildern.render.boxes import SIZE
from wildern.render.camera import field_of_view
from wildern.render.meshing import CHUNK, DECORATIONS, build_chunk, crack_corners
from wildern.render.models import MOB_MODELS, PLAYER_MODELS, mob_boxes
from wildern.render.textures import BLOCK_FACES, LAYERS
from wildern.settings import HEIGHT, PERSPECTIVE_MIN, TILE, WIDTH


def picture(game):
    return pygame.surfarray.array3d(game.renderer.draw(game.player_scene())).astype(int)


def difference(before, after):
    """The share of the pixels that changed."""
    return (np.abs(before - after).max(axis=2) > 8).mean()


def test_every_block_has_textures():
    assert set(BLOCK_FACES) == set(BLOCKS) - {None}
    assert all(name in LAYERS for faces in BLOCK_FACES.values() for name in faces)


def test_a_lone_block_has_six_sides():
    game = flat_game()
    chunk = X // CHUNK, Z // CHUNK
    before = len(build_chunk(game.world, *chunk)[0])
    game.world.set(X, 10, Z, "stone")
    assert len(build_chunk(game.world, *chunk)[0]) == before + 6
    game.world.set(X, 9, Z, "stone")  # the two sides in between are hidden
    assert len(build_chunk(game.world, *chunk)[0]) == before + 10


def test_cracks_cover_all_six_sides_and_grow():
    game = flat_game()
    for block in ("stone", "torch"):
        game.world.set(X, 10, Z, block)
        stages = [crack_corners(game.world, (X, 10, Z), progress)
                  for progress in (0, 0.5, 0.99, 1)]
        for faces in stages:
            centers = faces[..., :3].mean(axis=1)
            assert len(np.unique(centers.round(3), axis=0)) == 6
        used = [faces[0, 0, 5] for faces in stages]
        assert used[0] < used[1] < used[2] == used[3] == LAYERS["crack4"]


def test_cracks_show_while_mining_but_not_on_instant_blocks():
    assert MINING_SECONDS["leaf"] == 0
    game = flat_game()
    game.world.set(X + 2, GROUND - 2, Z, "stone")
    before = picture(game)
    game.mine_targeted_block(1.2)
    assert game.mining_progress() > 0.8
    assert difference(before, picture(game)) > 0.01
    game.reset_mining()
    game.world.set(X + 2, GROUND - 2, Z, "leaf")
    game.mining_target, game.mining_duration = (X + 2, GROUND - 2, Z), game.mining_time("leaf")
    assert game.mining_progress() is None


def test_flowers_are_a_fifth_of_a_block():
    for flower, _ in DECORATIONS[:2]:
        size = np.ptp(flower[..., :3].reshape(-1, 3), axis=0)
        assert size.max() == pytest.approx(0.2)
        layers = {int(layer) for layer in flower[..., 5].ravel()}
        assert LAYERS["stem"] in layers and len(layers) == 3


def test_flowers_stay_in_place_when_the_world_grows_to_the_left():
    world = flat_game("grass").world

    def flowers(first_column):
        faces = build_chunk(world, first_column // CHUNK, 1)[0]
        faces = faces[faces[:, 0, 5] == LAYERS["stem"]][:, 0, :3]
        assert (faces[:, 1] >= -GROUND).all()
        return {tuple(place) for place in (faces - (first_column, 0, 0)).round(2)}

    before = flowers(80)
    for _ in range(4):  # 1200 columns, so that the chunks line up again
        world.extend_left(300)
    assert before and flowers(80 + 1200) == before


def test_creatures_are_solid_figures():
    for kind in (Slime, Zombie, Spider, Fish, Squid, Larom):
        mob = kind(0, 0, 0)
        boxes = mob_boxes(mob)
        assert len(boxes) >= 4 and (boxes[:, SIZE] > 0).all()
    assert set(MOB_MODELS) == {"slime", "zombie", "spider", "fish", "squid", "larom"}
    assert len(PLAYER_MODELS) == 3 * 5


def test_mobs_are_seen_in_front_of_the_player_only():
    game = flat_game()
    before = picture(game)
    game.zombies = [Zombie.on_block(X - 3, GROUND, Z)]
    assert difference(before, picture(game)) == 0
    game.zombies = [Zombie.on_block(X + 3, GROUND, Z)]
    assert difference(before, picture(game)) > 0.01


def test_changed_blocks_are_redrawn():
    game = flat_game()
    before = picture(game)
    game.world.set(X + 4, GROUND - 2, Z, "planks")
    assert difference(before, picture(game)) > 0.01
    game.world.set(X + 4, GROUND - 2, Z, None)
    assert difference(before, picture(game)) == 0


def test_lower_perspective_shows_more_until_third_person():
    angles = [field_of_view(value) for value in (1.0, 0.8, 0.55)]
    assert angles == sorted(angles) and angles[0] == pytest.approx(math.radians(55))
    game = flat_game()
    eye = game.player.eye()
    assert game.player_scene().first_person
    camera = game.player_scene().camera
    assert (camera.x, camera.y, camera.z) == eye
    game.perspective = PERSPECTIVE_MIN
    scene = game.player_scene()
    assert not scene.first_person
    assert eye[0] - scene.camera.x > 3 * TILE and scene.camera.z == eye[2]


def test_third_person_camera_stays_in_front_of_walls():
    game = flat_game()
    for z in range(-3, 4):
        for y in range(1, 6):
            game.world.set(X - 2, GROUND - y, Z + z, "stone")
    camera = Camera.for_player(game.player, game.world, PERSPECTIVE_MIN)
    assert (X - 1) * TILE < camera.x < game.player.x


def test_lava_glows_at_night():
    game = flat_game()
    game.player.pitch = -1
    ground = [picture(game).mean()]
    game.world_tick = 360
    ground.append(picture(game).mean())
    assert ground[1] < ground[0] * 0.7
    for x in range(X - 3, X + 8):
        for z in range(Z - 6, Z + 7):
            game.world.set(x, GROUND, z, "lava")
    assert picture(game)[WIDTH // 2, HEIGHT // 4 * 3, 0] > 150
    assert game.world.get(X, GROUND, Z) in LAVA_TILES
