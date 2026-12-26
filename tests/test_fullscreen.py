"""Window and fullscreen tests: python tests/test_fullscreen.py.

Headless (dummy video) SDL has no renderer, so there the game keeps a plain window and F4
only shows a message. With a display (xvfb-run with SDL_VIDEODRIVER=x11) the window is
resizable (maximize button) and F4 switches fullscreen on the same window.
"""
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pygame
import pytest

from wildern.game import Game
from wildern.settings import HEIGHT, WIDTH

HAS_DISPLAY = os.environ["SDL_VIDEODRIVER"] != "dummy"


def key(k, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode="", scancode=0)


def window_id():
    from pygame._sdl2.video import Window
    return Window.from_display_module().id


def test_window_has_maximize():
    g = Game()
    assert g.screen.get_size() == (WIDTH, HEIGHT)
    if HAS_DISPLAY:
        assert g.scaled
        assert g.screen.get_flags() & pygame.RESIZABLE


# Run in a new process, since the renderer is only created once in each.
CONTEXT_CHECK = """
import ctypes, pygame
from wildern.game import Game
glx = ctypes.CDLL("libGL.so.1")
glx.glXGetCurrentContext.restype = ctypes.c_void_p
g = Game()
g.setup_buttons()
g.draw_menu()
pygame.display.flip()
with g.renderer.context:
    offscreen = glx.glXGetCurrentContext()
assert glx.glXGetCurrentContext() not in (None, offscreen)
"""


@pytest.mark.skipif(not HAS_DISPLAY or not sys.platform.startswith("linux"),
                    reason="needs an X11 window")
def test_drawing_the_world_leaves_the_window_its_opengl_context():
    """Otherwise the window stays black, although the game runs."""
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, "-c", CONTEXT_CHECK], cwd=root,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_f4_toggles_fullscreen_on_same_window():
    g = Game()
    g.setup_buttons()
    before = window_id()
    assert g.handle_global_key(key(pygame.K_F4))
    if not HAS_DISPLAY:
        assert not g.fullscreen and g.message == "Fullscreen is not available"
        return
    assert g.fullscreen
    assert window_id() == before, "F4 must not close and reopen the window"
    assert g.screen is pygame.display.get_surface()
    assert g.screen.get_size() == (WIDTH, HEIGHT)
    g.draw_menu()
    assert g.handle_global_key(key(pygame.K_F4))
    assert not g.fullscreen
    assert window_id() == before
    assert g.screen.get_size() == (WIDTH, HEIGHT)


def test_alt_f4_and_other_keys_untouched():
    g = Game()
    assert not g.handle_global_key(key(pygame.K_F4, pygame.KMOD_LALT))
    assert not g.handle_global_key(key(pygame.K_F5))
    assert not g.fullscreen


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(name, "PASS")
    pygame.quit()
