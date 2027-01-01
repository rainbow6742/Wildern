"""Draws the placeholder sprite sheets in topdown/assets: python tools/make_placeholder_art.py

Uses only the standard library. Real art can replace any PNG, as long as it keeps the same
size and layout; see "Art" in topdown/README.md. Running this again overwrites the PNGs.
"""
import math
import random
import struct
import zlib
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "topdown" / "assets"


def shade(color, amount):
    return tuple(max(0, min(255, c + amount)) for c in color)


class Img:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[None] * w for _ in range(h)]

    def dot(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = color

    def rect(self, x, y, w, h, color):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.dot(i, j, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            self.rect(round(x0 + (x1 - x0) * s / steps),
                      round(y0 + (y1 - y0) * s / steps), width, width, color)

    def paste(self, other, x, y, flip=False):
        for j in range(other.h):
            for i in range(other.w):
                color = other.px[j][other.w - 1 - i if flip else i]
                if color:
                    self.dot(x + i, y + j, color)

    def outline(self, color):
        edge = [(x, y) for y in range(self.h) for x in range(self.w)
                if self.px[y][x] is None and any(
                    0 <= x + i < self.w and 0 <= y + j < self.h and self.px[y + j][x + i]
                    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in edge:
            self.px[y][x] = color

    def save(self, name):
        raw = b"".join(
            b"\0" + b"".join(bytes(c) + b"\xff" if c else b"\0\0\0\0" for c in row)
            for row in self.px)

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data)))

        (ASSETS / name).write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


GRASS = (96, 160, 66)
SAND = (222, 201, 134)
WATER = (54, 140, 200)
STONE = (126, 130, 137)
WOOD = (142, 96, 52)
DIRT = (125, 83, 48)
LETTUCE, TOMATO = (118, 186, 72), (214, 62, 48)
PLANKS = (190, 142, 82)
FLOOR = (74, 68, 72)
ORES = {"coal": (38, 39, 43), "copper": (214, 120, 66), "iron": (226, 184, 152)}
NIGHT = (34, 32, 44)


def speckled(rng, color, count, spread=9, w=16, h=16):
    img = Img(w, h)
    img.rect(0, 0, w, h, color)
    for _ in range(count):
        img.dot(rng.randrange(w), rng.randrange(h), shade(color, rng.choice((-spread, spread))))
    return img


def ragged_edges(img, mask, rng, color, lip, depth):
    """Let the neighbour's ground creep in on each side named in mask (N1 E2 S4 W8)."""
    for side in range(4):
        if not mask & (1 << side):
            continue
        for i in range(16):
            d = depth + (rng.random() < 0.45)
            for k in range(d + 1):
                x, y = ((i, k), (15 - k, i), (i, 15 - k), (k, i))[side]
                img.dot(x, y, lip if k == d else color)


def ground():
    """Columns: grass x4, cave floor x3, dirt x2, dug up cave floor x2."""
    sheet = Img(16 * 11, 16)
    for i in range(4):
        rng = random.Random(i)
        tile = speckled(rng, GRASS, 10)
        for _ in range(i):
            x, y = rng.randrange(2, 13), rng.randrange(3, 13)
            for dx, dy in ((0, 0), (1, -1), (2, 0)):
                tile.dot(x + dx, y + dy, shade(GRASS, -22))
        sheet.paste(tile, i * 16, 0)
    for i in range(3):
        rng = random.Random(40 + i)
        tile = speckled(rng, FLOOR, 16, 6)
        for _ in range(i):
            tile.rect(rng.randrange(13), rng.randrange(13), 3, 2, shade(FLOOR, 12))
        sheet.paste(tile, (4 + i) * 16, 0)
    for first, color in ((7, shade(DIRT, -24)), (9, shade(FLOOR, -22))):
        for i in range(2):
            rng = random.Random(60 + first + i)
            tile = speckled(rng, color, 22, 8)
            for _ in range(2 + i * 2):
                x, y = rng.randrange(13), rng.randrange(13)
                tile.rect(x, y, 3, 2, shade(color, -14))
                tile.rect(x, y, 2, 1, shade(color, 14))
            sheet.paste(tile, (first + i) * 16, 0)
    sheet.save("ground.png")


def shores():
    """One column per neighbour mask (N1 E2 S4 W8); water has one row per animation frame."""
    sand, water = Img(256, 16), Img(256, 64)
    for mask in range(16):
        tile = speckled(random.Random(mask), SAND, 14)
        ragged_edges(tile, mask, random.Random(mask + 50), GRASS, shade(GRASS, -26), 2)
        sand.paste(tile, mask * 16, 0)
        for frame in range(4):
            tile = Img(16, 16)
            tile.rect(0, 0, 16, 16, WATER)
            for n, (x, y) in enumerate(((2, 4), (9, 9), (4, 13))):
                x += (0, 1, 2, 1)[(frame + n) % 4]
                tile.line(x, y, x + 3, y, shade(WATER, 26))
            ragged_edges(tile, mask, random.Random(mask + 90), SAND,
                         (200, 232, 240) if frame % 2 else (168, 214, 234), 2)
            water.paste(tile, mask * 16, frame * 16)
    sand.save("sand.png")
    water.save("water.png")


def block(top, front, rng):
    """A block seen from above at a tilt: a 16x16 top over a 16x12 front."""
    img = Img(16, 28)
    img.paste(speckled(rng, top, 12, 7), 0, 0)
    img.paste(speckled(rng, front, 8, 6, 16, 12), 0, 16)
    img.rect(0, 16, 16, 1, shade(top, 24))
    img.rect(0, 27, 16, 1, shade(front, -24))
    return img


def blocks():
    """Columns: stone, coal, copper, iron, planks, wood, bedrock, ladder, dirt, sand."""
    sheet = Img(16 * 10, 28)

    def stone(seed, color=STONE):
        img = block(color, shade(color, -34), random.Random(seed))
        for x, y, w in ((2, 20, 5), (9, 23, 5), (10, 19, 3)):
            img.rect(x, y, w, 1, shade(color, -52))
        for x, y in ((3, 4), (10, 9)):
            img.rect(x, y, 4, 1, shade(color, 16))
        return img

    sheet.paste(stone(1), 0, 0)
    for col, color in enumerate(ORES.values(), 1):
        img = stone(1)
        for x, y in ((3, 3), (10, 6), (5, 11), (4, 19), (11, 22)):
            img.rect(x, y, 3, 2, color)
            img.dot(x, y, shade(color, 40))
            img.dot(x + 2, y + 1, shade(color, -30))
        sheet.paste(img, col * 16, 0)
    planks = block(PLANKS, shade(PLANKS, -36), random.Random(5))
    for y in (3, 7, 11, 15):
        planks.rect(0, y, 16, 1, shade(PLANKS, -22))
    for x in (4, 10):
        planks.rect(x, 17, 1, 10, shade(PLANKS, -60))
    sheet.paste(planks, 64, 0)
    logs = block(WOOD, shade(WOOD, -30), random.Random(6))
    for x in (0, 5, 10, 15):
        logs.rect(x, 0, 1, 28, shade(WOOD, -44))
    sheet.paste(logs, 80, 0)
    sheet.paste(stone(9, (62, 60, 72)), 96, 0)
    ladder = Img(16, 28)
    ladder.rect(3, 0, 2, 28, WOOD)
    ladder.rect(11, 0, 2, 28, WOOD)
    for y in range(2, 27, 5):
        ladder.rect(5, y, 6, 2, PLANKS)
    ladder.outline(NIGHT)
    sheet.paste(ladder, 112, 0)
    for col, color in ((8, DIRT), (9, SAND)):
        img = block(color, shade(color, -34), random.Random(col))
        # A rim, or the top would blend into ground of the same color.
        for x, y, w, h in ((0, 0, 16, 1), (0, 0, 1, 16), (15, 0, 1, 16)):
            img.rect(x, y, w, h, shade(color, -40))
        sheet.paste(img, col * 16, 0)
    sheet.save("blocks.png")


def torch_frame(frame):
    img = Img(16, 28)
    img.rect(7, 16, 2, 10, WOOD)
    img.rect(6, 12, 4, 4, (244, 140, 48))
    img.rect(7, 10 - frame % 2, 2, 5, (255, 214, 92))
    img.dot((6, 8, 9, 7)[frame], 9 - frame % 2, (255, 180, 70))
    return img


def torch():
    sheet = Img(64, 28)
    for frame in range(4):
        sheet.paste(torch_frame(frame), frame * 16, 0)
    sheet.save("torch.png")


def trees():
    """Two 32x48 trees; the trunk stands on the bottom 16x16 cell in the middle."""
    sheet = Img(64, 48)
    for n in range(2):
        rng = random.Random(n + 3)
        leaf = ((62, 134, 62), (84, 146, 58))[n]
        img = Img(32, 48)
        img.rect(13, 30, 6, 16, WOOD)
        img.rect(17, 30, 2, 16, shade(WOOD, -28))
        img.rect(11, 44, 10, 2, shade(WOOD, -14))
        blobs = [(16, 13, 11), (9, 20, 8), (23, 20, 8), (16, 24, 10)]
        for dx, dy, tint in ((0, 2, -30), (0, 0, 0), (-2, -3, 20)):
            for x, y, r in blobs:
                r -= {0: 4}.get(dx + 2, 0)
                for j in range(-r, r + 1):
                    for i in range(-r, r + 1):
                        if i * i + j * j <= r * r + rng.randrange(-8, 4):
                            img.dot(x + dx + i, y + dy + j, shade(leaf, tint))
        for _ in range(46):
            x, y = rng.randrange(3, 29), rng.randrange(3, 32)
            if img.px[y][x] and img.px[y][x][1] > 100:
                img.rect(x, y, 2, 1, shade(img.px[y][x], rng.choice((-14, 12))))
        img.outline((30, 52, 40))
        sheet.paste(img, n * 32, 0)
    sheet.save("trees.png")


def cave_mouth():
    """A 48x40 rocky mound; the way in is the middle cell of the bottom row."""
    rng = random.Random(8)
    img = Img(48, 40)
    for y in range(3, 39):
        half = int(22 * math.sqrt(max(0.0, 1 - ((38 - y) / 37) ** 2.4))) + rng.randrange(2)
        for x in range(24 - half, 24 + half):
            img.dot(x, y, shade(STONE, 12 - y + rng.randrange(-4, 5)))
    for _ in range(14):
        x, y = rng.randrange(6, 40), rng.randrange(8, 36)
        if img.px[y][x]:
            img.rect(x, y, 4, 1, shade(STONE, -46))
    for y in range(18, 39):
        half = 8 if y > 24 else int(math.sqrt(max(0, 64 - (25 - y) ** 2)))
        for x in range(24 - half, 24 + half):
            img.dot(x, y, (18, 16, 26) if y < 34 else (34, 30, 42))
    img.outline((44, 46, 56))
    img.save("cave_mouth.png")


def decor():
    """Columns: yellow flower, pink flower, tuft, pebbles."""
    sheet = Img(64, 16)
    for col, petal in enumerate(((244, 220, 104), (232, 138, 158))):
        x = col * 16
        for fx, fy in ((4, 6), (10, 10)):
            sheet.rect(x + fx, fy, 1, 4, (58, 116, 50))
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                sheet.dot(x + fx + dx, fy - 1 + dy, petal)
            sheet.dot(x + fx, fy - 1, (252, 248, 220))
    for x, y in ((36, 11), (39, 9), (42, 11), (38, 12), (41, 12)):
        sheet.line(x, y, x, y - 4, (66, 128, 52))
    for x, y in ((52, 6), (57, 10), (60, 5)):
        sheet.rect(x, y, 3, 2, (160, 160, 152))
        sheet.rect(x, y + 1, 3, 1, (118, 120, 118))
    sheet.save("decor.png")


def items():
    """16x16 icons. Columns: wood, stone, coal, copper, iron, planks, torch, dirt, sand, lettuce seeds,
    tomato seeds, lettuce, tomato."""
    sheet = Img(16 * 13, 16)
    icons = []
    wood = Img(16, 16)
    wood.rect(2, 5, 11, 7, WOOD)
    wood.rect(2, 10, 11, 2, shade(WOOD, -26))
    wood.rect(11, 5, 3, 7, (214, 172, 112))
    wood.dot(12, 8, WOOD)
    icons.append(wood)

    def lump_icon(color):
        lump = Img(16, 16)
        lump.rect(3, 6, 10, 7, color)
        lump.rect(5, 4, 6, 9, color)
        lump.rect(5, 5, 4, 2, shade(color, 34))
        lump.rect(4, 11, 9, 2, shade(color, -26))
        return lump

    icons.extend(lump_icon(color) for color in (STONE, *ORES.values()))
    planks = Img(16, 16)
    for y in (3, 7, 11):
        planks.rect(2, y, 12, 3, PLANKS)
        planks.rect(2, y + 2, 12, 1, shade(PLANKS, -30))
    icons.append(planks)
    small_torch = Img(16, 16)
    small_torch.rect(7, 7, 2, 7, WOOD)
    small_torch.rect(6, 3, 4, 4, (244, 140, 48))
    small_torch.rect(7, 2, 2, 4, (255, 214, 92))
    icons.append(small_torch)
    icons.extend(lump_icon(color) for color in (DIRT, SAND))
    for color in (LETTUCE, TOMATO):
        bag = Img(16, 16)
        bag.rect(3, 5, 10, 9, (196, 164, 112))
        bag.rect(5, 3, 6, 2, (168, 134, 86))
        bag.rect(6, 7, 4, 5, color)
        icons.append(bag)
    lettuce = Img(16, 16)
    lettuce.rect(3, 5, 10, 8, LETTUCE)
    lettuce.rect(5, 3, 6, 11, LETTUCE)
    for x, y in ((5, 6), (9, 5), (7, 9), (11, 9)):
        lettuce.rect(x, y, 2, 3, shade(LETTUCE, 34))
    icons.append(lettuce)
    tomato = Img(16, 16)
    tomato.rect(3, 6, 10, 7, TOMATO)
    tomato.rect(5, 5, 6, 9, TOMATO)
    tomato.rect(5, 7, 2, 2, shade(TOMATO, 60))
    tomato.rect(6, 3, 4, 2, (70, 138, 58))
    icons.append(tomato)
    for i, icon in enumerate(icons):
        icon.outline(NIGHT)
        sheet.paste(icon, i * 16, 0)
    sheet.save("items.png")


SKIN, HAIR = (232, 186, 142), (96, 62, 42)
SHIRT, PANTS, BOOTS = (70, 145, 220), (58, 70, 98), (70, 50, 44)


def player_frame(view, kind, n):
    img = Img(32, 32)
    bob = {"idle": (0, 1), "walk": (0, 1, 0, 1), "use": (0, 0, 1)}[kind][n]
    step = (1, 0, -1, 0)[n] if kind == "walk" else 0
    tool = None
    if kind == "use":
        tool = {"down": ((20, 17, 24, 9), (21, 20, 27, 18), (19, 23, 21, 29)),
                "up": ((20, 17, 24, 9), (20, 15, 20, 6), (17, 15, 15, 7)),
                "side": ((17, 17, 13, 8), (20, 17, 26, 11), (20, 21, 28, 24))}[view][n]

    def draw_tool():
        x0, y0, x1, y1 = tool
        img.line(x0, y0, x1, y1, WOOD)
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        px, py = -dy / length * 3, dx / length * 3
        img.line(round(x1 - px), round(y1 - py), round(x1 + px), round(y1 + py),
                 (176, 184, 192), 2)

    if tool and view == "up":
        draw_tool()
    # Legs
    if view == "side":
        for side, tint in ((-1, -16), (1, 0)):
            x = 14 + step * side * 2
            lift = 1 if step * side < 0 else 0
            img.rect(x, 25, 4, 4 - lift, shade(PANTS, tint))
            img.rect(x, 29 - lift, 5, 2, shade(BOOTS, tint))
    else:
        for x, side in ((12, 1), (17, -1)):
            lift = 2 if step * side > 0 else 0
            img.rect(x, 25, 3, 4 - lift, PANTS)
            img.rect(x, 29 - lift, 3, 2, BOOTS)
        img.rect(12, 25, 8, 1, PANTS)
    # Body and arms
    y = 17 + bob
    if view == "side":
        img.rect(13, y, 6, 8, SHIRT)
        img.rect(13, y, 2, 8, shade(SHIRT, -24))
    else:
        img.rect(12, y, 8, 8, SHIRT)
        img.rect(12, y + 6, 8, 2, shade(SHIRT, -24))
        for x, side in ((10, -1), (20, 1)):
            if tool and side == 1:
                continue
            img.rect(x, y + 1, 2, 5 + step * side, shade(SHIRT, -12))
            img.rect(x, y + 6 + step * side, 2, 2, SKIN)
    # Head
    y = 7 + bob
    img.rect(11, y, 10, 10, SKIN)
    if view == "down":
        img.rect(11, y, 10, 3, HAIR)
        img.rect(11, y, 1, 6, HAIR)
        img.rect(20, y, 1, 6, HAIR)
        img.rect(13, y + 5, 1, 2, NIGHT)
        img.rect(18, y + 5, 1, 2, NIGHT)
        img.rect(12, y + 7, 2, 1, (238, 158, 132))
        img.rect(18, y + 7, 2, 1, (238, 158, 132))
    elif view == "up":
        img.rect(11, y, 10, 9, HAIR)
    else:
        img.rect(11, y, 10, 3, HAIR)
        img.rect(11, y, 4, 8, HAIR)
        img.rect(18, y + 5, 1, 2, NIGHT)
    img.rect(12, y - 1, 8, 1, HAIR)
    img.rect(13, y, 5, 1, shade(HAIR, 24))
    if view == "side":
        reach = step * 2
        if tool:
            img.line(16, 19, tool[0], tool[1], shade(SHIRT, -12), 2)
        else:
            img.line(15, 19 + bob, 15 + reach, 22 + bob, shade(SHIRT, -12), 2)
            img.rect(15 + reach, 23 + bob, 2, 2, SKIN)
    if tool and view != "up":
        draw_tool()
        img.rect(tool[0] - 1, tool[1], 2, 2, SKIN)
    img.outline(NIGHT)
    return img


def player(name="player"):
    """32x32 frames. Rows: down, up, side (facing right). Columns: idle x2, walk x4, use x3."""
    sheet = Img(32 * 9, 96)
    for row, view in enumerate(("down", "up", "side")):
        frames = [("idle", 0), ("idle", 1), *(("walk", n) for n in range(4)),
                  *(("use", n) for n in range(3))]
        for col, (kind, n) in enumerate(frames):
            sheet.paste(player_frame(view, kind, n), col * 32, row * 32)
    sheet.save(f"{name}.png")


def player_above_frame(kind, n):
    """Seen from straight above, facing down."""
    img = Img(32, 32)
    step = (2, 0, -2, 0)[n] if kind == "walk" else 0
    for x, side in ((13, 1), (17, -1)):
        if step:
            img.rect(x, 15 + step * side, 3, 4, BOOTS)
    img.rect(10, 13, 12, 6, SHIRT)
    img.rect(10, 13, 12, 2, shade(SHIRT, -24))
    img.rect(9, 15 - step, 2, 5, shade(SHIRT, -12))
    img.rect(9, 20 - step, 2, 2, SKIN)
    if kind == "use":
        x, y = ((24, 20), (21, 25), (16, 27))[n]
        img.line(21, 18, x, y, WOOD)
        dx, dy = x - 21, y - 18
        length = math.hypot(dx, dy)
        px, py = -dy / length * 3, dx / length * 3
        img.line(round(x - px), round(y - py), round(x + px), round(y + py),
                 (176, 184, 192), 2)
        img.rect(20, 17, 2, 3, SKIN)
    else:
        img.rect(21, 15 + step, 2, 5, shade(SHIRT, -12))
        img.rect(21, 20 + step, 2, 2, SKIN)
    img.rect(12, 11, 8, 10, HAIR)
    img.rect(11, 12, 10, 7, HAIR)
    img.rect(13, 20, 6, 1, SKIN)
    img.rect(13, 13, 5, 1, shade(HAIR, 24))
    img.rect(12, 14, 1, 3, shade(HAIR, 24))
    img.outline(NIGHT)
    return img


def player_above(name="player"):
    """32x32 frames, facing down; the game turns them. Columns as in player.png."""
    sheet = Img(32 * 9, 32)
    frames = [("idle", 0), ("idle", 1), *(("walk", n) for n in range(4)),
              *(("use", n) for n in range(3))]
    for col, (kind, n) in enumerate(frames):
        sheet.paste(player_above_frame(kind, n), col * 32, 0)
    sheet.save(f"{name}_above.png")


def crops():
    """16x28, standing on the bottom 16x16 cell. Four stages of lettuce, then of tomato."""
    sheet = Img(16 * 8, 28)
    for stage in range(4):
        lettuce, tomato = Img(16, 28), Img(16, 28)
        size = (1, 2, 4, 6)[stage]
        for dy in range(-size, size + 1):
            half = size - abs(dy) // 2
            lettuce.rect(8 - half, 21 + dy // 2, half * 2, 1,
                         shade(LETTUCE, 24 if dy < 0 else -18))
        if stage == 3:
            lettuce.rect(6, 19, 4, 3, shade(LETTUCE, 50))
        high = (3, 7, 12, 16)[stage]
        tomato.rect(8, 25 - high, 1, high, (70, 138, 58))
        for i in range(2, high, 3):
            side = -4 if i % 2 else 1
            tomato.rect(8 + side, 25 - i - 1, 4, 2, (84, 156, 66))
        if stage == 3:
            for x, y in ((4, 13), (10, 16), (5, 19)):
                tomato.rect(x, y, 3, 3, TOMATO)
                tomato.dot(x, y, shade(TOMATO, 60))
        for first, img in ((0, lettuce), (4, tomato)):
            img.outline((38, 70, 40))
            sheet.paste(img, (first + stage) * 16, 0)
    sheet.save("crops.png")


def monsters():
    """Zombie and skeleton, with the layouts of player.png and player_above.png."""
    global SKIN, HAIR, SHIRT, PANTS, BOOTS
    before = SKIN, HAIR, SHIRT, PANTS, BOOTS
    bone = (222, 222, 212)
    for name, colors in (
            ("zombie", ((112, 160, 92), (58, 84, 52), (60, 112, 112), (66, 58, 96), (48, 42, 60))),
            ("skeleton", (bone, shade(bone, -14), shade(bone, -40), shade(bone, -56),
                          shade(bone, -30)))):
        SKIN, HAIR, SHIRT, PANTS, BOOTS = colors
        player(name)
        player_above(name)
    SKIN, HAIR, SHIRT, PANTS, BOOTS = before


def slime():
    """16x16 frames: sitting, hopping."""
    sheet = Img(32, 16)
    color = (108, 196, 92)
    for n, (width, height) in enumerate(((12, 8), (10, 11))):
        img = Img(16, 16)
        left, top = 8 - width // 2, 15 - height
        img.rect(left, top + 2, width, height - 2, color)
        img.rect(left + 1, top, width - 2, height, color)
        img.rect(left + 2, top + 1, 4, 2, shade(color, 46))
        img.rect(left + 1, 13, width - 2, 2, shade(color, -34))
        for x in (5, 9):
            img.rect(x, top + 4, 2, 2, NIGHT)
        img.outline((38, 84, 44))
        sheet.paste(img, n * 16, 0)
    sheet.save("slime.png")


if __name__ == "__main__":
    for draw in (ground, shores, blocks, torch, trees, cave_mouth, decor, items, player,
                 player_above, crops, monsters, slime):
        draw()
    print("Wrote", ", ".join(sorted(p.name for p in ASSETS.glob("*.png"))))
