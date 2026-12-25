"""Drawing the world: sky, blocks, player and mobs."""

import math

import pygame

from wildern.blocks import COLORS, FLUID_TILES, ORE_TILES, SOLID_TILES
from wildern.settings import (
    CAVE_BACKGROUND_DEPTH, DAY_CYCLE_LENGTH, DAY_LENGTH, HEIGHT, NIGHT_LENGTH, SKY, TILE,
    WEATHER_SKY, WIDTH, WORLD_H,
)
from wildern.utils import clamp, night_strength_at


class RenderingMixin:
    def draw_world(self):
        display = self.screen
        self.screen = self.scene_surface
        cycle_phase = self.world_tick % DAY_CYCLE_LENGTH
        night_strength = night_strength_at(cycle_phase)
        night_sky = (18, 27, 55)
        weather = self.world.weather if self.state == "playing" else "clear"
        day_sky = WEATHER_SKY.get(weather, SKY)
        sky = tuple(int(day * (1 - night_strength) + night * night_strength)
                    for day, night in zip(day_sky, night_sky))
        self.screen.fill(sky)
        # Rain and storm clouds hide the sun.
        if weather == "clear" and (cycle_phase < DAY_LENGTH or cycle_phase >= DAY_CYCLE_LENGTH - 8):
            progress = cycle_phase / DAY_LENGTH if cycle_phase < DAY_LENGTH else 0
            celestial_x = int(80 + progress * (WIDTH - 160))
            celestial_y = int(98 + math.sin(progress * math.pi) * 55)
            opacity = 1 - night_strength
            sun = tuple(int(day * opacity + background * (1 - opacity))
                        for day, background in zip((255, 228, 115), sky))
            pygame.draw.rect(self.screen, sun, (celestial_x - 20, celestial_y - 20, 40, 40))
        if cycle_phase >= DAY_LENGTH:
            progress = (cycle_phase - DAY_LENGTH) / NIGHT_LENGTH
            celestial_x = int(80 + progress * (WIDTH - 160))
            celestial_y = int(98 + math.sin(progress * math.pi) * 55)
            opacity = night_strength
            moon = tuple(int(light * opacity + background * (1 - opacity))
                         for light, background in zip((234, 239, 222), sky))
            pygame.draw.rect(self.screen, moon, (celestial_x - 16, celestial_y - 16, 32, 32))
            pygame.draw.rect(self.screen, sky, (celestial_x + 2, celestial_y - 18, 19, 19))
            star = tuple(int(light * night_strength + background * (1 - night_strength))
                         for light, background in zip((221, 229, 239), sky))
            for index in range(24):
                star_x = (index * 197 + 31) % WIDTH
                star_y = (index * 83 + 17) % 175
                pygame.draw.circle(self.screen, star,
                                   (star_x, star_y), 1 if index % 3 else 2)
        if self.clouds_enabled:
            for cloud_x in range(int(self.camera_x * 0.35) // 240 - 1,
                                 int((self.camera_x * 0.35 + WIDTH) // 240) + 2):
                x = cloud_x * 240 - int(self.camera_x * 0.35)
                y = 55 + (cloud_x * 37 % 100)
                for ox, oy, size in ((0, 8, 24), (20, 0, 28), (44, 9, 24), (20, 17, 28)):
                    pygame.draw.rect(self.screen, (237, 246, 246),
                                     (x + ox, y + oy, size, size))
                    pygame.draw.rect(self.screen, (215, 232, 235),
                                     (x + ox, y + oy + size - 4, size, 4))

        for tx in range(max(0, int(self.camera_x // TILE) - 1),
                        min(self.world.width, int((self.camera_x + WIDTH) // TILE) + 2)):
            start_y = max(0, int(self.camera_y // TILE) - 1)
            end_y = min(WORLD_H, int((self.camera_y + HEIGHT) // TILE) + 2)
            for ty in range(start_y, end_y):
                tile = self.world.get(tx, ty)
                sx, sy = self.world_to_screen(tx, ty)
                rect = pygame.Rect(sx, sy, TILE, TILE)
                if tile is None:
                    background = self.world.backgrounds.get((tx, ty))
                    if background == "dirt":
                        pygame.draw.rect(self.screen, (76, 51, 37), rect)
                        pygame.draw.line(self.screen, (97, 66, 45),
                                         (sx + 5, sy + 9), (sx + 26, sy + 9), 2)
                        pygame.draw.circle(self.screen, (54, 41, 34),
                                           (sx + 10, sy + 22), 2)
                        pygame.draw.rect(self.screen, (48, 39, 34), rect, 1)
                    elif (background == "cave"
                          or ty >= self.world.surface[tx] + CAVE_BACKGROUND_DEPTH):
                        shade = (23, 27, 33) if (tx + ty) % 4 else (39, 43, 49)
                        pygame.draw.rect(self.screen, shade, rect)
                        pygame.draw.rect(self.screen, (49, 53, 59), rect, 1)
                    continue
                if not tile:
                    continue
                color = COLORS[tile]
                pygame.draw.rect(self.screen, color, rect)
                if tile == "grass":
                    pygame.draw.rect(self.screen, (105, 176, 70), (sx, sy, TILE, 6))
                elif tile == "snow":
                    pygame.draw.rect(self.screen, (250, 253, 255), (sx, sy, TILE, 8))
                    pygame.draw.rect(self.screen, (201, 216, 230), (sx + 6, sy + 15, 5, 4))
                    pygame.draw.rect(self.screen, (201, 216, 230), (sx + 19, sy + 22, 6, 4))
                elif tile == "ice":
                    pygame.draw.rect(self.screen, (196, 231, 248), (sx, sy, TILE, 5))
                    pygame.draw.line(self.screen, (222, 244, 254),
                                     (sx + 6, sy + 19), (sx + 14, sy + 11), 2)
                    pygame.draw.line(self.screen, (110, 172, 212),
                                     (sx + 17, sy + 26), (sx + 26, sy + 17), 2)
                elif tile == "dirt":
                    pygame.draw.rect(self.screen, (95, 63, 38), (sx + 7, sy + 9, 5, 5))
                elif tile == "stone":
                    pygame.draw.rect(self.screen, (145, 149, 151), (sx + 5, sy + 7, 7, 4))
                elif tile == "wood":
                    pygame.draw.line(self.screen, (92, 59, 34), (sx + 8, sy), (sx + 8, sy + TILE), 3)
                elif tile == "leaf":
                    pygame.draw.circle(self.screen, (76, 145, 67), (sx + 16, sy + 16), 7)
                    if self.world.is_snowy(tx) and self.world.get(tx, ty - 1) is None:
                        pygame.draw.rect(self.screen, (250, 253, 255), (sx, sy, TILE, 8))
                elif tile in ORE_TILES:
                    for ox, oy in ((8, 9), (21, 21), (15, 13)):
                        pygame.draw.circle(self.screen, COLORS[tile], (sx + ox, sy + oy), 4)
                elif tile == "deepslate":
                    pygame.draw.line(self.screen, (87, 94, 103), (sx + 5, sy + 9), (sx + 25, sy + 7), 2)
                    pygame.draw.line(self.screen, (46, 52, 60), (sx + 8, sy + 23), (sx + 27, sy + 20), 2)
                elif tile in FLUID_TILES:
                    fluid_phase = int(self.world_tick * 10 + tx * 3 + ty * 5) % TILE
                    if tile in ("flowing_water", "flowing_lava"):
                        streak_color = ((155, 221, 241) if tile == "flowing_water"
                                        else (255, 204, 76))
                        for offset in (fluid_phase, (fluid_phase + TILE // 2) % TILE):
                            streak_y = sy + offset
                            if streak_y < sy + TILE:
                                pygame.draw.line(self.screen, streak_color,
                                                 (sx + 7, streak_y), (sx + 14, streak_y), 3)
                            else:
                                pygame.draw.line(self.screen, streak_color,
                                                 (sx + 7, sy), (sx + 14, sy), 3)
                    else:
                        ripple_y = sy + 7 + fluid_phase % 18
                        ripple_color = ((121, 205, 235) if tile == "water"
                                        else (255, 188, 71))
                        pygame.draw.line(self.screen, ripple_color,
                                         (sx + 4, ripple_y), (sx + 14, ripple_y), 2)
                        shadow_color = ((31, 102, 166) if tile == "water"
                                        else (161, 52, 18))
                        pygame.draw.line(self.screen, shadow_color,
                                         (sx + 18, sy + (fluid_phase + 10) % TILE),
                                         (sx + 27, sy + (fluid_phase + 10) % TILE), 2)
                elif tile == "bedrock":
                    pygame.draw.line(self.screen, (74, 77, 84), (sx + 3, sy + 7), (sx + 16, sy + 13), 3)
                    pygame.draw.line(self.screen, (23, 25, 30), (sx + 15, sy + 21), (sx + 29, sy + 28), 3)
                elif tile == "bed":
                    pygame.draw.rect(self.screen, (118, 59, 62), (sx + 2, sy + 17, 28, 12))
                    pygame.draw.rect(self.screen, (220, 202, 172), (sx + 4, sy + 11, 11, 9))
                    pygame.draw.rect(self.screen, (187, 80, 83), (sx + 15, sy + 12, 14, 14))
                    pygame.draw.line(self.screen, (92, 63, 47), (sx + 5, sy + 29),
                                     (sx + 5, sy + 32), 3)
                    pygame.draw.line(self.screen, (92, 63, 47), (sx + 27, sy + 29),
                                     (sx + 27, sy + 32), 3)
                if self.mining_target == (tx, ty) and self.mining_duration:
                    progress = clamp(self.mining_elapsed / self.mining_duration, 0, 1)
                    cracks = (
                        ((sx + 15, sy + 1), (sx + 13, sy + 10), (sx + 19, sy + 15),
                         (sx + 16, sy + 22)),
                        ((sx + 13, sy + 10), (sx + 5, sy + 14), (sx + 3, sy + 21)),
                        ((sx + 19, sy + 15), (sx + 26, sy + 13), (sx + 29, sy + 20)),
                        ((sx + 16, sy + 22), (sx + 11, sy + 29)),
                        ((sx + 19, sy + 15), (sx + 21, sy + 25), (sx + 27, sy + 29)),
                    )
                    crack_count = min(len(cracks), 1 + int(progress * len(cracks)))
                    for crack in cracks[:crack_count]:
                        pygame.draw.lines(self.screen, (35, 36, 34), False, crack, 2)
                        highlight = [(x + 1, y + 1) for x, y in crack]
                        pygame.draw.lines(self.screen, (205, 200, 180), False,
                                          highlight, 1)
                pygame.draw.rect(self.screen, (0, 0, 0), rect, 1)

        for particle in self.mining_particles:
            sx = int(particle["x"] - self.camera_x)
            sy = int(particle["y"] - self.camera_y)
            size = max(2, min(5, int(2 + particle["life"] * 5)))
            pygame.draw.rect(self.screen, particle["color"], (sx, sy, size, size))
            pygame.draw.rect(self.screen, (35, 38, 38), (sx, sy, size, size), 1)

        self.draw_decorations()

        px = int(self.player.x - self.camera_x)
        walk = math.sin(self.player.walk_time) if abs(self.player.vx) > 0 else 0
        bob = abs(walk) * 2
        py = int(self.player.y - self.camera_y - bob)
        char = self.player.character
        pygame.draw.rect(self.screen, (60, 67, 55), (px - 17, py + 42, 34, 7))
        leg_swing = int(walk * 4)
        pygame.draw.rect(self.screen, (52, 65, 81),
                         (px - 10 + leg_swing, py + 35, 8, 12))
        pygame.draw.rect(self.screen, (52, 65, 81),
                         (px + 2 - leg_swing, py + 35, 8, 12))
        pygame.draw.rect(self.screen, char["color"], (px - 12, py + 13, 24, 24))
        pygame.draw.rect(self.screen, tuple(max(0, c - 28) for c in char["color"]),
                         (px + 6, py + 13, 6, 24))
        if self.player.armor:
            pygame.draw.rect(self.screen, COLORS[self.player.armor],
                             (px - 13, py + 17, 26, 19))
        if self.player.attack_animation_timer > 0:
            progress = 1 - self.player.attack_animation_timer / self.player.attack_animation_duration
            swing = -1.1 + progress * 2.2
            direction = self.player.attack_direction
            shoulder = (px + direction * 8, py + 25)
            hand = (int(shoulder[0] + direction * math.cos(swing) * 28),
                    int(shoulder[1] + math.sin(swing) * 23))
            pygame.draw.line(self.screen, (76, 52, 39), shoulder, hand, 10)
            pygame.draw.line(self.screen, (221, 178, 135), shoulder, hand, 7)
            blade_end = (hand[0] + direction * 16, hand[1] - 4)
            pygame.draw.line(self.screen, (216, 224, 214), hand, blade_end, 4)
            arc_rect = pygame.Rect(px + 4, py + 2, 52, 48)
            if direction < 0:
                arc_rect.x = px - 56
                arc_start = math.pi - (swing + 0.85)
                arc_end = math.pi - swing
            else:
                arc_start = swing
                arc_end = swing + 0.85
            pygame.draw.arc(self.screen, (255, 229, 143), arc_rect,
                            arc_start, arc_end, 4)
        else:
            pygame.draw.rect(self.screen, (221, 178, 135),
                             (px + (10 if self.player.facing > 0 else -13),
                              py + 19 + leg_swing, 6, 14))
        pygame.draw.rect(self.screen, (221, 178, 135), (px - 10, py + 1, 20, 12))
        pygame.draw.rect(self.screen, (79, 53, 38), (px - 11, py, 22, 4))
        eye_x = px + (4 if self.player.facing > 0 else -4)
        pygame.draw.rect(self.screen, (48, 53, 60), (eye_x, py + 7, 3, 3))

        for slime in self.slimes:
            sx = int(slime.x - self.camera_x)
            sy = int(slime.y - self.camera_y)
            pygame.draw.rect(self.screen, (44, 104, 57), (sx - 15, sy + 15, 30, 7))
            pygame.draw.rect(self.screen, (73, 185, 97), (sx - 13, sy + 2, 26, 19))
            pygame.draw.rect(self.screen, (137, 230, 143), (sx - 8, sy + 5, 8, 4))
            pygame.draw.rect(self.screen, (35, 73, 46), (sx - 5, sy + 11, 3, 3))
            pygame.draw.rect(self.screen, (35, 73, 46), (sx + 3, sy + 11, 3, 3))
        for zombie in self.zombies:
            zx = int(zombie.x - self.camera_x)
            zy = int(zombie.y - self.camera_y)
            pygame.draw.rect(self.screen, (55, 62, 49), (zx - 14, zy + 42, 28, 8))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx - 9, zy + 2, 18, 19))
            pygame.draw.rect(self.screen, (69, 106, 66), (zx - 11, zy + 19, 22, 18))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx - 16, zy + 20, 6, 16))
            pygame.draw.rect(self.screen, (72, 131, 76), (zx + 10, zy + 20, 6, 16))
            pygame.draw.rect(self.screen, (57, 78, 60), (zx - 9, zy + 37, 7, 8))
            pygame.draw.rect(self.screen, (57, 78, 60), (zx + 2, zy + 37, 7, 8))
            pygame.draw.rect(self.screen, (192, 217, 171), (zx - 5, zy + 9, 3, 3))
            pygame.draw.rect(self.screen, (192, 217, 171), (zx + 3, zy + 9, 3, 3))

        for spider in self.spiders:
            sx = int(spider.x - self.camera_x)
            sy = int(spider.y - self.camera_y)
            for side in (-1, 1):
                for leg in range(4):
                    anchor = (sx + side * 7, sy + 8)
                    knee = (sx + side * (13 + leg * 2),
                            sy + 3 + leg * 4)
                    foot = (sx + side * (20 + leg * 3),
                            sy + 1 + leg * 6)
                    pygame.draw.line(self.screen, (48, 37, 35),
                                     anchor, knee, 3)
                    pygame.draw.line(self.screen, (48, 37, 35),
                                     knee, foot, 3)
            pygame.draw.rect(self.screen, (37, 30, 32),
                             (sx - 10, sy + 5, 20, 12))
            head_x = sx + spider.direction * 9
            pygame.draw.rect(self.screen, (55, 42, 43),
                             (head_x - 5, sy + 3, 10, 10))
            eye_x = head_x + spider.direction * 2
            pygame.draw.rect(self.screen, (238, 76, 62),
                             (eye_x - 3, sy + 6, 2, 2))
            pygame.draw.rect(self.screen, (238, 76, 62),
                             (eye_x + 2, sy + 6, 2, 2))

        for group in (self.fish, self.squids, self.laroms):
            for mob in group:
                mx = int(mob.x - self.camera_x)
                my = int(mob.y - self.camera_y)
                if mob.kind == "fish":
                    pygame.draw.rect(self.screen, (236, 150, 73), (mx - 10, my - 6, 18, 12))
                    pygame.draw.rect(self.screen, (218, 112, 62), (mx + 7, my - 3, 8, 7))
                    pygame.draw.rect(self.screen, (34, 43, 48), (mx - 4, my - 2, 3, 3))
                elif mob.kind == "squid":
                    pygame.draw.rect(self.screen, (134, 128, 200), (mx - 10, my - 9, 20, 15))
                    for tentacle in range(-2, 3):
                        pygame.draw.rect(self.screen, (169, 158, 220),
                                         (mx + tentacle * 3, my + 5, 3, 8))
                    pygame.draw.rect(self.screen, (241, 238, 221), (mx - 5, my - 3, 3, 3))
                    pygame.draw.rect(self.screen, (241, 238, 221), (mx + 2, my - 3, 3, 3))
                else:
                    pygame.draw.rect(self.screen, (201, 67, 38), (mx - 11, my - 8, 22, 17))
                    pygame.draw.rect(self.screen, (238, 126, 46), (mx - 6, my - 13, 7, 6))
                    pygame.draw.rect(self.screen, (255, 222, 113), (mx - 5, my - 3, 3, 3))
                    pygame.draw.rect(self.screen, (255, 222, 113), (mx + 2, my - 3, 3, 3))

        for group in self.mobs():
            for mob in group:
                self.draw_mob_health_bar(mob)

        if night_strength:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((8, 13, 35, int(130 * night_strength)))
            self.screen.blit(shade, (0, 0))
        self.draw_weather()
        self.draw_hud()
        if self.inventory_open:
            self.draw_inventory()
        scene = self.screen
        self.screen = display
        zoom = self.zoom_levels[self.zoom_index]
        if zoom == 1:
            self.screen.blit(scene, (0, 0))
        else:
            self.screen.fill((18, 27, 35))
            scaled_size = (max(1, int(WIDTH * zoom)), max(1, int(HEIGHT * zoom)))
            scaled = pygame.transform.scale(scene, scaled_size)
            self.screen.blit(scaled, ((WIDTH - scaled_size[0]) // 2,
                                      (HEIGHT - scaled_size[1]) // 2))

    def draw_mob_health_bar(self, mob):
        if mob.health >= mob.max_health:
            return
        rect = mob.rect()
        width, height = max(30, rect.width + 8), 5
        x = int(rect.centerx - self.camera_x - width / 2)
        y = int(rect.top - self.camera_y - height - 4)
        ratio = clamp(mob.health / mob.max_health, 0, 1)
        color = (80, 196, 91) if ratio > 0.6 else (
            (230, 183, 62) if ratio > 0.3 else (216, 65, 58)
        )
        pygame.draw.rect(self.screen, (25, 30, 31),
                         (x - 1, y - 1, width + 2, height + 2))
        if ratio > 0:
            pygame.draw.rect(self.screen, color,
                             (x, y, int(width * ratio), height))
        pygame.draw.rect(self.screen, (225, 230, 224),
                         (x - 1, y - 1, width + 2, height + 2), 1)

    def draw_decorations(self):
        start_x = max(0, int(self.camera_x // TILE) - 1)
        end_x = min(self.world.width, int((self.camera_x + WIDTH) // TILE) + 2)
        for tx in range(start_x, end_x):
            top = next((ty for ty in range(WORLD_H)
                        if self.world.get(tx, ty) in SOLID_TILES), None)
            if top is None or self.world.get(tx, top) != "grass":
                continue
            sx, sy = self.world_to_screen(tx, top)
            base_x, base_y = sx + TILE // 2, sy
            detail = (tx * 7919 + self.world.seed) % 17
            if detail < 5:
                pygame.draw.rect(self.screen, (48, 113, 48),
                                 (base_x - 3, base_y - 12, 3, 12))
                petal = (238, 216, 111) if tx % 2 else (226, 130, 123)
                pygame.draw.rect(self.screen, petal, (base_x - 6, base_y - 18, 8, 7))
                pygame.draw.rect(self.screen, (248, 231, 173),
                                 (base_x - 3, base_y - 16, 3, 3))
            elif detail < 9:
                pygame.draw.rect(self.screen, (67, 151, 59), (sx + 3, sy - 7, 13, 8))
                pygame.draw.rect(self.screen, (83, 171, 69), (sx + 15, sy - 5, 14, 7))
            elif detail == 10:
                pygame.draw.rect(self.screen, (133, 115, 87), (sx + 6, sy - 5, 20, 7))
                pygame.draw.rect(self.screen, (162, 146, 111), (sx + 10, sy - 7, 11, 6))
