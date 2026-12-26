"""Which song plays where, and fading between songs."""

import pygame

from wildern.paths import find_asset
from wildern.utils import clamp, night_strength_at

PLAINS_MUSIC = {"day": "Endless_Plains.mp3", "night": "Wildern_night.mp3",
                "rain": "Serene_Rainfall.mp3", "thunderstorm": "Ominous_Depths.mp3",
                "cave": "Echoing_Depths.mp3", "snow": "Winter Shimmer.mp3",
                "menu": "Wildern_menu.mp3", "worlds": "Soft_Horizon.mp3",
                "settings": "Settings_Menu.mp3"}
WORLD_SCREENS = ("create", "load", "edit_world", "confirm_delete")  # these play the "worlds" song
MUSIC_FADE_SPEED = 0.5  # max volume change per second (dusk and dawn are slower: 8 s)


def plains_music_mix(day_time, weather="clear", underground=False, snowy=False):
    """Which song plays at this time of day and weather, and how loud.

    Underground the cave song replaces everything else.

    Above ground in the snow biome its song plays day and night, in any weather.

    Rain and thunderstorms each have their own song, day and night.

    Dusk and dawn take 8 seconds (as the sky changes colour): the old song fades out over the
    first half and the next one fades in over the second half."""
    if underground:
        return "cave", 1.0
    if snowy:
        return "snow", 1.0
    if weather in ("rain", "thunderstorm"):
        return weather, 1.0
    night = night_strength_at(day_time)
    return ("day" if night < 0.5 else "night"), abs(1.0 - 2.0 * night)


class MusicMixin:
    def init_music(self):
        self.music_volume = 0.0
        self.music_track = None
        self.music_paths = {k: find_asset(v) for k, v in PLAINS_MUSIC.items()}
        try:
            if any(self.music_paths.values()) and not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            self.music_paths = {}

    def update_music(self, dt):
        """Play the song for the current screen or place in the world, looping; when it changes, the old
        song fades out and the new one fades in."""
        if not any(self.music_paths.values()):
            return
        track, target = ("worlds" if self.state in WORLD_SCREENS else "menu"), 1.0
        if self.state == "settings":  # also when opened from the pause menu
            track = "settings"
        elif self.in_world():
            track, target = plains_music_mix(self.world_tick, self.world.weather,
                                             self.player_underground(), self.player_in_snow())
        if self.music_track and self.music_track != track:
            target = 0.0  # fade the old song out before the next one starts
        step = MUSIC_FADE_SPEED * dt
        self.music_volume += clamp(target - self.music_volume, -step, step)
        if self.music_track and self.music_volume <= 0 and target <= 0:
            pygame.mixer.music.stop()
            self.music_track = None
        if not self.music_track and track and target > 0 and self.music_paths.get(track):
            try:
                pygame.mixer.music.load(str(self.music_paths[track]))
                pygame.mixer.music.play(loops=-1)
                self.music_track = track
            except pygame.error:
                self.music_paths[track] = None
        pygame.mixer.music.set_volume(self.music_volume)
