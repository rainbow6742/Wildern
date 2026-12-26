"""The scrolling Settings and Edit World pages: python -m pytest tests/test_ui.py."""
from unittest.mock import patch

import pygame
import pytest
from helpers import new_game

from wildern import paths
from wildern.settings import HEIGHT, PERSPECTIVE_MAX, PERSPECTIVE_MIN, WIDTH
from wildern.ui import Button, Label, PixelFont, Slider


def mouse(kind, pos, **extra):
    return pygame.event.Event(kind, pos=pos, **({"button": 1} | extra))


def wheel(rows):
    return pygame.event.Event(pygame.MOUSEWHEEL, y=rows, x=0)


def open_page(state):
    game = new_game()
    game.settings_return_state = game.edit_return_state = "paused"
    game.edit_name = "My world"
    game.state = state
    game.setup_buttons()
    return game


def click(game, action):
    """Scroll to a button and click on it."""
    page = game.page
    button = next(w for w in page.widgets if isinstance(w, Button) and w.action == action)
    page.offset = 0
    page.scroll(button.rect.centery - page.viewport.height // 2)
    position = page.to_screen(button.rect.center)
    assert page.viewport.collidepoint(position)
    game.handle_page_event(mouse(pygame.MOUSEBUTTONDOWN, position))
    game.handle_page_event(mouse(pygame.MOUSEBUTTONUP, position))


@pytest.mark.parametrize("state", ["settings", "edit_world"])
def test_pages_scroll_and_nothing_sticks_out(state):
    game = open_page(state)
    page = game.page
    screen = pygame.Rect(0, 0, WIDTH, HEIGHT)
    assert screen.contains(page.viewport) and page.max_offset > 0
    for widget in page.widgets:
        assert widget.rect.left >= 0 and widget.rect.top >= 0
        assert widget.rect.right <= page.viewport.width - page.BAR_WIDTH
        if isinstance(widget, Label):
            assert all(line.get_width() <= widget.rect.width for line in widget.lines)
        if isinstance(widget, Button):
            assert game.font.render(widget.text, True, (0, 0, 0)).get_width() < widget.rect.width
    rects = [widget.rect for widget in page.widgets]
    assert not any(a.colliderect(b) for i, a in enumerate(rects) for b in rects[:i])

    game.handle_page_event(wheel(1))
    assert page.offset == 0
    game.handle_page_event(wheel(-1))
    assert page.offset == page.WHEEL_STEP
    for _ in range(50):
        game.handle_page_event(wheel(-1))
    assert page.offset == page.max_offset
    assert page.to_screen(rects[-1].bottomleft)[1] <= page.viewport.bottom


def test_scrollbar_can_be_dragged():
    game = open_page("settings")
    page = game.page
    track, handle = page.bar()
    game.handle_page_event(mouse(pygame.MOUSEBUTTONDOWN, handle.center))
    game.handle_page_event(mouse(pygame.MOUSEMOTION, (0, track.bottom)))
    assert page.offset == page.max_offset
    game.handle_page_event(mouse(pygame.MOUSEBUTTONUP, (0, track.bottom)))
    game.handle_page_event(mouse(pygame.MOUSEMOTION, (0, track.top)))
    assert page.offset == page.max_offset


def test_perspective_slider():
    game = open_page("settings")
    page = game.page
    slider = next(widget for widget in page.widgets if isinstance(widget, Slider))
    assert game.perspective == PERSPECTIVE_MAX == 1.0 and PERSPECTIVE_MIN == 0.5
    left, right = (page.to_screen(pos) for pos in (slider.rect.midleft, slider.rect.midright))
    middle = page.to_screen(slider.rect.center)
    game.handle_page_event(mouse(pygame.MOUSEBUTTONDOWN, middle))
    assert game.perspective == 0.75
    game.handle_page_event(mouse(pygame.MOUSEMOTION, (left[0] - 300, 0)))
    assert game.perspective == 0.5
    game.handle_page_event(mouse(pygame.MOUSEMOTION, (right[0] + 300, 0)))
    assert game.perspective == 1.0
    game.handle_page_event(mouse(pygame.MOUSEBUTTONUP, right))
    game.handle_page_event(mouse(pygame.MOUSEMOTION, left))
    assert game.perspective == 1.0


def test_settings_buttons_work_after_scrolling():
    game = open_page("settings")
    click(game, "toggle_clouds")
    assert not game.clouds_enabled and game.state == "settings"
    # There is no way to switch between 2D and 3D.
    actions = {w.action for w in game.page.widgets if isinstance(w, Button)}
    assert actions == {"toggle_clouds", "settings_back"}
    click(game, "settings_back")
    assert game.state == "paused"


def test_editing_a_world(tmp_path):
    with patch.object(paths, "SAVE_DIR", tmp_path):
        game = new_game()
        game.state = "paused"
        game.run_action("pause_edit")
        assert game.state == "edit_world"
        click(game, "Hard")
        click(game, "toggle_edit_keep_inventory")
        for key, text in ((pygame.K_BACKSPACE, "\b"), (pygame.K_x, "x"), (pygame.K_DOWN, "")):
            game.handle_edit_world_key(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=text))
        assert game.edit_name == "New Wilderx"
        click(game, "save_world_edits")
        assert game.state == "paused" and game.difficulty == "Hard"
        assert game.world.keep_inventory and game.slimes
        assert [path.stem for path in tmp_path.iterdir()] == ["New Wilderx"]


def test_hidden_buttons_cannot_be_clicked():
    game = open_page("settings")
    back = next(w for w in game.page.widgets if isinstance(w, Button)
                and w.action == "settings_back")
    position = game.page.to_screen(back.rect.center)
    assert not game.page.viewport.collidepoint(position)
    game.handle_page_event(mouse(pygame.MOUSEBUTTONDOWN, position))
    assert game.state == "settings"


def test_the_font_can_draw_all_text_in_the_game():
    """Garbled characters, or ones without a glyph, are drawn as question marks."""
    assert all(len(character) == 1 for character in PixelFont.GLYPHS)
    for path in (paths.ROOT_DIR / "wildern").rglob("*.py"):
        special = {c for c in path.read_text(encoding="utf-8") if not c.isascii()}
        assert special <= PixelFont.GLYPHS.keys(), path.name
