"""Drawing scenes with OpenGL.

The picture is made off screen and handed back as a pygame surface, so that the window, the
HUD and the menus stay plain pygame, and the tests can run without a window.
"""

import functools
import math

import moderngl
import numpy as np
import pygame

from wildern.render import shaders
from wildern.render.boxes import FLOATS_PER_BOX
from wildern.render.camera import Camera
from wildern.render.meshing import CHUNK, FACES, build_chunk, crack_corners
from wildern.render.textures import SIZE, paint_layers
from wildern.settings import HEIGHT, VIEW_DISTANCE, WIDTH, WORLD_D, WORLD_H

WATER_OPACITY = 0.68
CHUNKS_PER_FRAME = 2  # how many newly seen chunks are built at once while moving
ANIMATION_PERIOD = 100  # seconds; all flow speeds repeat evenly within this
CHUNK_RADIUS = math.hypot(CHUNK / 2, CHUNK / 2, WORLD_H)
BLOCK_LAYOUT = ("3f 2f 1f 1f 1f", "in_position", "in_uv", "in_layer", "in_shade", "in_flow")
BOX_LAYOUT = ("4f 4f 3f 3f 3f 3f/i", "in_origin_yaw", "in_pivot_swing", "in_center", "in_size",
              "in_color", "in_style")


def _create_context():
    try:
        return moderngl.create_context(standalone=True, require=330)
    except Exception:  # moderngl raises plain exceptions
        # Linux without a display server
        return moderngl.create_context(standalone=True, require=330, backend="egl")


@functools.cache
def shared_renderer():
    """The one renderer of this program; creating it raises an error without OpenGL 3.3."""
    return Renderer()


def _quad_indices(count):
    """Two triangles for each square of four corners."""
    first = np.arange(count, dtype=np.uint32)[:, None] * 4
    return (first + np.array((0, 1, 2, 0, 2, 3), np.uint32)).ravel()


class Renderer:
    def __init__(self):
        self.context = _create_context()
        with self.context:
            self.target = self.context.simple_framebuffer((WIDTH, HEIGHT))
            self.block_program = self.context.program(
                vertex_shader=shaders.BLOCK_VERTEX, fragment_shader=shaders.BLOCK_FRAGMENT)
            self.box_program = self.context.program(
                vertex_shader=shaders.BOX_VERTEX, fragment_shader=shaders.BOX_FRAGMENT)
            self.textures = self._load_textures()
            self.box_corners = self.context.buffer(self._unit_box().tobytes())
        self.world = None
        self.layout_version = None
        self.chunks = {}  # (chunk x, chunk z) -> meshes for solid blocks and for water

    def _load_textures(self):
        layers = paint_layers()
        textures = self.context.texture_array((SIZE, SIZE, len(layers)), 4, layers.tobytes())
        textures.build_mipmaps()
        textures.filter = moderngl.NEAREST_MIPMAP_LINEAR, moderngl.NEAREST
        return textures

    @staticmethod
    def _unit_box():
        rows = [(*np.array(corner) - 0.5, light)
                for _, corners, light in FACES for corner in corners]
        return np.array(rows, np.float32)[_quad_indices(len(FACES))]

    def draw(self, scene):
        """The scene as a new pygame surface."""
        with self.context:
            self._update_chunks(scene.world, scene.camera)
            sky, fog_range = scene.surroundings()
            self._set_uniforms(scene, sky, fog_range)
            self.target.use()
            self.target.clear(*(value / 255 for value in sky))
            self.context.front_face = "cw"  # the picture is drawn upside down
            self.context.enable_only(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
            self._draw_boxes(scene.sky_boxes())
            self._clear_depth()
            self._draw_blocks(scene)
            self._draw_hand(scene)
            pixels = self.target.read(components=3)
        return pygame.image.frombuffer(pixels, (WIDTH, HEIGHT), "RGB")

    def _set_uniforms(self, scene, fog_color, fog_range):
        for program in (self.block_program, self.box_program):
            program["fog_color"] = tuple(value / 255 for value in fog_color)
            program["fog_range"] = fog_range
            program["light"] = tuple(scene.light())
            self._set_camera(program, scene.camera)
        self.block_program["time"] = scene.time % ANIMATION_PERIOD

    @staticmethod
    def _set_camera(program, camera):
        program["view_projection"].write(camera.matrix().T.astype(np.float32).tobytes())
        program["eye"] = tuple(camera.position())

    def _clear_depth(self):
        self.target.color_mask = (False,) * 4
        self.target.clear()
        self.target.color_mask = (True,) * 4
        self.target.use()  # applies the mask to drawing again

    def _draw_blocks(self, scene):
        """Solid things first, then water, which lets them shine through."""
        self.textures.use()
        self.block_program["opacity"] = 1.0
        visible = self._visible_chunks(scene.camera)
        for solid, _ in visible:
            if solid:
                solid.render()
        self._draw_boxes(scene.world_boxes())
        if scene.target and scene.mining_progress is not None:
            self._draw_once(crack_corners(scene.world, scene.target, scene.mining_progress))
        self.context.enable(moderngl.BLEND)
        self.context.disable(moderngl.CULL_FACE)  # the surface is also seen from below
        self.block_program["opacity"] = WATER_OPACITY
        for _, water in visible:
            if water:
                water.render()
        self.context.enable(moderngl.CULL_FACE)
        self.context.disable(moderngl.BLEND)

    def _draw_hand(self, scene):
        self._clear_depth()
        self._set_camera(self.box_program, Camera(0, 0, 0))
        self._draw_boxes(scene.hand_boxes())

    def _draw_boxes(self, boxes):
        if not len(boxes):
            return
        assert boxes.shape[1] == FLOATS_PER_BOX
        buffer = self.context.buffer(boxes.astype(np.float32).tobytes())
        mesh = self.context.vertex_array(self.box_program, [
            (self.box_corners, "3f 1f", "in_corner", "in_shade"), (buffer, *BOX_LAYOUT)])
        mesh.render(instances=len(boxes))
        mesh.release()
        buffer.release()

    def _draw_once(self, faces):
        mesh = _BlockMesh(self, faces)
        mesh.render()
        mesh.release()

    def _visible_chunks(self, camera):
        position, forward = camera.position(), camera.axes()[2]
        visible = []
        for (chunk_x, chunk_z), meshes in self.chunks.items():
            middle = np.array(((chunk_x + 0.5) * CHUNK, -WORLD_H / 2, (chunk_z + 0.5) * CHUNK))
            if (middle - position) @ forward > -CHUNK_RADIUS:
                visible.append(meshes)
        return visible

    def _update_chunks(self, world, camera):
        """Keep the chunks around the camera built and up to date."""
        if world is not self.world or world.layout_version != self.layout_version:
            self._forget_chunks(list(self.chunks))
            self.world, self.layout_version = world, world.layout_version
        else:
            # A block also affects the faces and shade of the columns next to it.
            changed = {((x + dx) // CHUNK, (z + dz) // CHUNK)
                       for x, z in world.changed_columns
                       for dx in (-1, 0, 1) for dz in (-1, 0, 1)} & self.chunks.keys()
            self._build_chunks(changed)
        world.changed_columns.clear()

        near = self._chunks_near(camera)
        self._forget_chunks(self.chunks.keys() - near)
        missing = [key for key in near if key not in self.chunks]
        self._build_chunks(missing if not self.chunks else missing[:CHUNKS_PER_FRAME])

    def _chunks_near(self, camera):
        """The chunks within view, nearest first."""
        x, _, z = camera.position()

        def distance(key):
            return math.hypot((key[0] + 0.5) * CHUNK - x, (key[1] + 0.5) * CHUNK - z)

        reach = VIEW_DISTANCE + CHUNK * 0.75
        first = max(0, int((x - reach) // CHUNK))
        last = min((self.world.width - 1) // CHUNK, int((x + reach) // CHUNK))
        keys = [(chunk_x, chunk_z) for chunk_x in range(first, last + 1)
                for chunk_z in range(math.ceil(WORLD_D / CHUNK))]
        return sorted((key for key in keys if distance(key) < reach), key=distance)

    def _build_chunks(self, keys):
        self._forget_chunks([key for key in keys if key in self.chunks])
        for key in keys:
            self.chunks[key] = [_BlockMesh(self, faces) if len(faces) else None
                                for faces in build_chunk(self.world, *key)]

    def _forget_chunks(self, keys):
        for key in list(keys):
            for mesh in self.chunks.pop(key):
                if mesh:
                    mesh.release()


class _BlockMesh:
    """Block faces on the graphics card."""

    def __init__(self, renderer, faces):
        context = renderer.context
        self.parts = [context.buffer(faces.tobytes()),
                      context.buffer(_quad_indices(len(faces)).tobytes())]
        corners, indices = self.parts
        self.mesh = context.vertex_array(renderer.block_program, [(corners, *BLOCK_LAYOUT)],
                                         index_buffer=indices)

    def render(self):
        self.mesh.render()

    def release(self):
        for part in (self.mesh, *self.parts):
            part.release()
