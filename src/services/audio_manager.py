"""
Audio Manager for BGM playlists and SFX playback.
"""

from pathlib import Path
import random
from typing import Dict, List, Optional
import pygame


class AudioManager:
    """Manages menu/running BGM playlists, SFX triggers, and master volume."""

    SFX_PATHS = {
        "reward": ("boost and correct", "reward_03.wav"),
        "cancel": ("game over and wrong", "cancel_05.wav"),
        "deny": ("game over and wrong", "deny_04.wav"),
        "gameover": ("game over and wrong", "error_02.wav"),
        "swipe": ("lane switch", "swipe_03.wav"),
        "click": ("menu select", "click_02.wav"),
        "confirm": ("menu select", "confirm_05.wav"),
        "select": ("menu select", "select_03.wav"),
        "quiz_alert": ("quiz alert", "alert_02.wav"),
        "notify": ("quiz alert", "notify_03.wav"),
        "win": ("quiz alert", "unlock_03.wav"),
        "scene_cat": ("scene transision", "cat sound.mp3"),
        "scene_phone": ("scene transision", "digital phone ring.mp3"),
        "scene_huh": ("scene transision", "huh question.mp3"),
        "scene_pop": ("scene transision", "pop notification.mp3"),
        "scene_gasp": ("scene transision", "shock gasp.mp3"),
        "scene_whoosh": ("scene transision", "whoosh transition.mp3"),
    }

    def __init__(self, assets_dir: Path, volume: float = 0.8):
        self._assets_dir = assets_dir
        self._volume = max(0.0, min(1.0, float(volume)))
        self._bgm_tracks: Dict[str, List[Path]] = {
            "menu": sorted((assets_dir / "bgm" / "menu").glob("*.mp3")),
            "running": sorted((assets_dir / "bgm" / "running").glob("*.mp3")),
            "good_ending": sorted((assets_dir / "bgm" / "ending").glob("good ending*.mp3")),
            "bad_ending": sorted((assets_dir / "bgm" / "ending").glob("bad ending*.mp3")),
        }
        self._bgm_indices: Dict[str, int] = {k: 0 for k in self._bgm_tracks}
        for tracks in self._bgm_tracks.values():
            random.shuffle(tracks)

        self._sfx: Dict[str, pygame.mixer.Sound] = {}
        self._current_bgm_group: Optional[str] = None
        self._bgm_gap_remaining: Optional[float] = None
        self._load_sfx()
        self.set_volume(self._volume)

    def _load_sfx(self) -> None:
        if not pygame.mixer.get_init():
            return
        sfx_root = self._assets_dir / "sfx"
        for name, (folder, filename) in self.SFX_PATHS.items():
            path = sfx_root / folder / filename
            if path.exists():
                try:
                    self._sfx[name] = pygame.mixer.Sound(str(path))
                except pygame.error:
                    pass

    def set_volume(self, volume: float) -> None:
        self._volume = max(0.0, min(1.0, float(volume)))
        if not pygame.mixer.get_init():
            return
        try:
            pygame.mixer.music.set_volume(self._volume)
        except pygame.error:
            pass
        for sound in self._sfx.values():
            sound.set_volume(self._volume)

    def play_sfx(self, name: str) -> None:
        if not pygame.mixer.get_init():
            return
        sound = self._sfx.get(name)
        if sound is not None:
            try:
                sound.play()
            except pygame.error:
                pass

    def stop_scene_sfx(self) -> None:
        if not pygame.mixer.get_init():
            return
        for name, sound in self._sfx.items():
            if name.startswith("scene_"):
                try:
                    sound.stop()
                except pygame.error:
                    pass

    def play_bgm(self, group: str) -> None:
        if not pygame.mixer.get_init():
            return
        tracks = self._bgm_tracks.get(group)
        if not tracks:
            return
        if self._current_bgm_group == group and (pygame.mixer.music.get_busy() or self._bgm_gap_remaining is not None):
            return
        self._current_bgm_group = group
        self._bgm_gap_remaining = None
        self._play_next_track(group)

    def stop_bgm(self, fade_ms: int = 350) -> None:
        self._current_bgm_group = None
        self._bgm_gap_remaining = None
        if not pygame.mixer.get_init():
            return
        try:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.fadeout(fade_ms)
        except pygame.error:
            pass

    def update(self, dt: float = 0.0) -> None:
        if not pygame.mixer.get_init() or not self._current_bgm_group:
            return
        if pygame.mixer.music.get_busy():
            self._bgm_gap_remaining = None
            return
        if self._current_bgm_group in ("good_ending", "bad_ending"):
            if self._bgm_gap_remaining is None:
                self._bgm_gap_remaining = 3.0
                return
            self._bgm_gap_remaining -= dt
            if self._bgm_gap_remaining > 0.0:
                return
            self._bgm_gap_remaining = None
        self._play_next_track(self._current_bgm_group)

    def _play_next_track(self, group: str) -> None:
        tracks = self._bgm_tracks.get(group)
        if not tracks:
            return
        idx = self._bgm_indices[group] % len(tracks)
        self._bgm_indices[group] = (idx + 1) % len(tracks)
        try:
            pygame.mixer.music.load(str(tracks[idx]))
            pygame.mixer.music.set_volume(self._volume)
            pygame.mixer.music.play()
        except pygame.error:
            pass
