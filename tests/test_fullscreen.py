"""Fullscreen toggle tests: python tests/test_fullscreen.py.

Headless (dummy video) SDL can't make a fullscreen renderer, so there the toggle must fall
back to the window. With a display (e.g. xvfb-run with SDL_VIDEODRIVER=x11) it goes fullscreen.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
pygame = main.pygame


def key(k, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode="", scancode=0)


def test_f4_toggles_fullscreen():
    g = main.Game()
    g.setup_buttons()
    assert not g.fullscreen
    assert g.handle_global_key(key(pygame.K_F4))
    assert g.screen is pygame.display.get_surface()
    assert g.screen.get_size() == (main.WIDTH, main.HEIGHT)
    assert g.fullscreen == bool(g.screen.get_flags() & pygame.FULLSCREEN)
    if os.environ["SDL_VIDEODRIVER"] != "dummy":
        assert g.fullscreen
    g.draw_menu()
    assert g.screen is pygame.display.get_surface()
    if g.fullscreen:
        assert g.handle_global_key(key(pygame.K_F4))
    assert not g.fullscreen
    assert not g.screen.get_flags() & pygame.FULLSCREEN
    assert g.screen.get_size() == (main.WIDTH, main.HEIGHT)


def test_alt_f4_and_other_keys_untouched():
    g = main.Game()
    assert not g.handle_global_key(key(pygame.K_F4, pygame.KMOD_LALT))
    assert not g.handle_global_key(key(pygame.K_F5))
    assert not g.fullscreen


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(name, "PASS")
    pygame.quit()
