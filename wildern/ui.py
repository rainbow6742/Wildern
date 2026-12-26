"""Pixel font and buttons."""

import pygame


class PixelFont:
    GLYPHS = {
        "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
        "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
        "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
        "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
        "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
        "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
        "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
        "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
        "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
        "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
        "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
        "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
        "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
        "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
        "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
        "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
        "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
        "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
        "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
        "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
        "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
        "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
        "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
        "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
        "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
        "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
        "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
        "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
        "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
        "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
        "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
        "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
        "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
        "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
        "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
        "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
        ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
        ",": ("00000", "00000", "00000", "00000", "00110", "00100", "01000"),
        ":": ("00000", "00110", "00110", "00000", "00110", "00110", "00000"),
        ";": ("00000", "00110", "00110", "00000", "00110", "00100", "01000"),
        "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
        "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
        "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
        "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
        "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
        "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
        "=": ("00000", "11111", "00000", "11111", "00000", "00000", "00000"),
        "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
        ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
        "'": ("00100", "00100", "00010", "00000", "00000", "00000", "00000"),
        '"': ("01010", "01010", "00100", "00000", "00000", "00000", "00000"),
        "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
        "â€¢": ("00000", "00000", "00100", "01110", "00100", "00000", "00000"),
        "Ã—": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
        "â€”": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
        " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    }

    def __init__(self, size, bold=True):
        self.scale_x = max(1, size // 10)
        self.scale_y = max(1, size // 8)
        self.bold = bold
        self.cache = {}

    def render(self, text, antialias, color, background=None, letter_spacing=0):
        text = str(text).upper()
        color = tuple(color)
        background_key = tuple(background) if background is not None else None
        key = (text, color, background_key, letter_spacing)
        if key in self.cache:
            return self.cache[key]
        advances = [
            (2 if char == " " else 6 + int(self.bold)) * self.scale_x
            for char in text
        ]
        width = sum(advances) + letter_spacing * max(0, len(text) - 1)
        height = 7 * self.scale_y
        surface = pygame.Surface((max(1, width), height), pygame.SRCALPHA)
        if background is not None:
            surface.fill(background)
        x = 0
        for index, char in enumerate(text):
            glyph = self.GLYPHS.get(char, self.GLYPHS["?"])
            for row, pattern in enumerate(glyph):
                for column, pixel in enumerate(pattern):
                    if pixel == "1":
                        rect = pygame.Rect(
                            x + column * self.scale_x,
                            row * self.scale_y,
                            self.scale_x,
                            self.scale_y,
                        )
                        pygame.draw.rect(surface, color, rect)
                        if self.bold:
                            pygame.draw.rect(surface, color, rect.move(self.scale_x, 0))
            x += advances[index] + (letter_spacing if index < len(text) - 1 else 0)
        if len(self.cache) >= 512:
            self.cache.clear()
        self.cache[key] = surface
        return surface


class Button:
    def __init__(self, rect, text, action, selected=False):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.action = action
        self.selected = selected

    def draw(self, surface, font):
        color = (70, 155, 92) if self.selected else (48, 55, 66)
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, (220, 226, 222), self.rect, 2, border_radius=8)
        label = font.render(self.text, True, (244, 247, 242))
        surface.blit(label, label.get_rect(center=self.rect.center))

    def hit(self, pos):
        return self.rect.collidepoint(pos)


def wrap_text(text, font, width):
    """Split text into lines that fit into a width in pixels."""
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and font.render(longer, True, (0, 0, 0)).get_width() > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


class Label:
    """Text that wraps at a width."""
    LINE_SPACING = 6

    def __init__(self, topleft, width, text, font, color=(220, 228, 220)):
        self.lines = [font.render(line, True, color) for line in wrap_text(text, font, width)]
        self.line_height = self.lines[0].get_height() + self.LINE_SPACING
        self.rect = pygame.Rect(topleft, (width, self.line_height * len(self.lines)))

    def draw(self, surface, font):
        for index, line in enumerate(self.lines):
            surface.blit(line, (self.rect.x, self.rect.y + index * self.line_height))


class TextField:
    def __init__(self, rect, text):
        self.rect = pygame.Rect(rect)
        self.text = text

    def draw(self, surface, font):
        pygame.draw.rect(surface, (34, 42, 48), self.rect, border_radius=8)
        pygame.draw.rect(surface, (151, 185, 140), self.rect, 2, border_radius=8)
        label = font.render(self.text, True, (245, 247, 240))
        surface.blit(label, label.get_rect(midleft=(self.rect.x + 15, self.rect.centery)))


class Slider:
    """A bar with a knob to drag; `on_change` is called with every new value."""
    KNOB_WIDTH = 18

    def __init__(self, rect, low, high, step, value, on_change):
        self.rect = pygame.Rect(rect)
        self.low, self.high, self.step = low, high, step
        self.value = value
        self.on_change = on_change

    def _track(self):
        return self.rect.inflate(-self.KNOB_WIDTH, 0)

    def move_to(self, x):
        """Put the knob at a mouse position, on the nearest step."""
        track = self._track()
        share = min(1, max(0, (x - track.left) / track.width))
        steps = round(share * (self.high - self.low) / self.step)
        value = round(min(self.high, self.low + steps * self.step), 4)
        if value != self.value:
            self.value = value
            self.on_change(value)

    def draw(self, surface, font):
        track = self._track()
        share = (self.value - self.low) / (self.high - self.low)
        x = track.left + round(share * track.width)
        bar = pygame.Rect(self.rect.left, self.rect.centery - 5, self.rect.width, 10)
        pygame.draw.rect(surface, (48, 55, 66), bar, border_radius=5)
        pygame.draw.rect(surface, (70, 155, 92), (bar.left, bar.top, x - bar.left, bar.height),
                         border_radius=5)
        pygame.draw.rect(surface, (151, 185, 140), bar, 1, border_radius=5)
        knob = pygame.Rect(0, 0, self.KNOB_WIDTH, self.rect.height)
        knob.center = x, self.rect.centery
        pygame.draw.rect(surface, (232, 210, 145), knob, border_radius=4)
        pygame.draw.rect(surface, (48, 55, 66), knob, 2, border_radius=4)


class ScrollPage:
    """Widgets on a page that may be taller than the part of the screen showing it.

    Widgets are placed in page coordinates. The page scrolls with the wheel, the arrow and
    page keys, and by dragging its scrollbar.
    """
    BAR_WIDTH = 12
    WHEEL_STEP = 40
    MARGIN = 16
    KEY_STEPS = {pygame.K_UP: -40, pygame.K_DOWN: 40,
                 pygame.K_PAGEUP: -200, pygame.K_PAGEDOWN: 200}

    def __init__(self, viewport):
        self.viewport = pygame.Rect(viewport)
        self.widgets = []
        self.offset = 0
        self.height = 0
        self.dragged = None  # a slider, or "bar"

    def set_widgets(self, widgets):
        """Show other widgets; the page stays scrolled where it was."""
        self.widgets = widgets
        self.height = max(widget.rect.bottom for widget in widgets) + self.MARGIN
        self.scroll(0)

    def reset(self):
        self.offset = 0
        self.dragged = None

    @property
    def max_offset(self):
        return max(0, self.height - self.viewport.height)

    def scroll(self, distance):
        self.offset = min(self.max_offset, max(0, self.offset + distance))

    def to_page(self, pos):
        return pos[0] - self.viewport.x, pos[1] - self.viewport.y + self.offset

    def to_screen(self, pos):
        return pos[0] + self.viewport.x, pos[1] + self.viewport.y - self.offset

    def bar(self):
        """The scrollbar's track and the handle in it, on the screen."""
        track = pygame.Rect(self.viewport.right - self.BAR_WIDTH, self.viewport.y,
                            self.BAR_WIDTH, self.viewport.height)
        handle = track.copy()
        handle.height = max(30, track.height * track.height // max(self.height, 1))
        if self.max_offset:
            handle.y += round((track.height - handle.height) * self.offset / self.max_offset)
        return track, handle

    def _drag_bar_to(self, y):
        track, handle = self.bar()
        share = (y - track.y - handle.height / 2) / (track.height - handle.height)
        self.offset = min(1, max(0, share)) * self.max_offset

    def handle_event(self, event):
        """Scroll and drag. Returns the action of a clicked button, if any."""
        if event.type == pygame.MOUSEWHEEL:
            self.scroll(-event.y * self.WHEEL_STEP)
        elif event.type == pygame.KEYDOWN:
            self.scroll(self.KEY_STEPS.get(event.key, 0))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self._press(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragged = None
        elif event.type == pygame.MOUSEMOTION and self.dragged:
            self._drag(event.pos)
        return None

    def _press(self, pos):
        if not self.viewport.collidepoint(pos):
            return None
        if self.max_offset and self.bar()[0].collidepoint(pos):
            self.dragged = "bar"
            self._drag(pos)
            return None
        for widget in self.widgets:
            if widget.rect.collidepoint(self.to_page(pos)):
                if isinstance(widget, Slider):
                    self.dragged = widget
                    self._drag(pos)
                elif isinstance(widget, Button):
                    return widget.action
        return None

    def _drag(self, pos):
        if self.dragged == "bar":
            self._drag_bar_to(pos[1])
        else:
            self.dragged.move_to(self.to_page(pos)[0])

    def draw(self, surface, font):
        page = pygame.Surface((self.viewport.width, max(self.height, self.viewport.height)),
                              pygame.SRCALPHA)
        for widget in self.widgets:
            widget.draw(page, font)
        surface.blit(page, self.viewport, (0, round(self.offset), *self.viewport.size))
        if self.max_offset:
            track, handle = self.bar()
            pygame.draw.rect(surface, (34, 42, 48), track, border_radius=6)
            pygame.draw.rect(surface, (151, 185, 140), handle, border_radius=6)
