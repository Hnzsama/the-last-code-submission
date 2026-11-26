"""
IntroView renders the 4-panel comic cutscene from assets/start_scene.png
before gameplay starts:
1. Top-Left     -> slides in from LEFT
2. Top-Right    -> slides in from RIGHT
3. Bottom-Left  -> slides in from LEFT
4. Bottom-Right -> slides in from RIGHT
"""

from pathlib import Path
from typing import List, Tuple
import pygame
from PIL import Image
from ..palette import Palette


class IntroView:
    """
    Renders sequential 4-panel comic slide-in animation from start_scene.png.
    """

    # Native 1920x1080 panel definitions: (x, y, w, h, direction: -1=from left, +1=from right)
    PANEL_SPECS: List[Tuple[int, int, int, int, int]] = [
        (0, 0, 894, 378, -1),       # 1. Top-Left (slide from left)
        (1002, 0, 918, 486, 1),     # 2. Top-Right (slide from right)
        (0, 486, 894, 594, -1),     # 3. Bottom-Left (slide from left)
        (1002, 594, 918, 486, 1),   # 4. Bottom-Right (slide from right)
    ]

    SLIDE_DURATION = 0.55   # seconds per panel slide
    STEP_INTERVAL = 0.80    # delay between panel starts
    HOLD_AFTER_ALL = 2.20   # brief pause after last panel before auto-starting Level 1

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._assets_dir = Path(__file__).resolve().parent.parent.parent / "assets"
        self._font_path = self._assets_dir / "fonts" / "GeistPixel-Regular-VariableFont_ELSH.ttf"
        self._font_hint = self._load_hint_font(14)

        self._raw_panels: List[pygame.Surface] = []
        self._scaled_panels: List[Tuple[pygame.Surface, pygame.Rect, int]] = []
        self._scaled_size: Tuple[int, int] = (0, 0)
        self._elapsed: float = 0.0

        self._load_panels()

    def _load_hint_font(self, size: int) -> pygame.font.Font:
        if self._font_path.exists():
            try:
                return pygame.font.Font(str(self._font_path), size)
            except Exception:
                pass
        return pygame.font.SysFont("sans-serif", size)

    def _load_panels(self) -> None:
        """Loads and crops the 4 comic panels from assets/start_scene.png."""
        scene_path = self._assets_dir / "start_scene.png"
        if not scene_path.exists():
            return
        try:
            with Image.open(scene_path) as im:
                rgba = im.convert("RGBA")
                for x, y, pw, ph, _ in self.PANEL_SPECS:
                    crop = rgba.crop((x, y, x + pw, y + ph))
                    surf = pygame.image.fromstring(crop.tobytes(), crop.size, "RGBA").convert_alpha()
                    self._raw_panels.append(surf)
        except Exception:
            self._raw_panels.clear()

        self._ensure_scaled()

    def _ensure_scaled(self) -> None:
        """Rescales the 4 panels proportionally to match current window size."""
        current_size = self._screen.get_size()
        if current_size == self._scaled_size or not self._raw_panels:
            return

        w, h = current_size
        sx = w / 1920.0
        sy = h / 1080.0

        self._scaled_panels.clear()
        for raw_surf, (x, y, pw, ph, direction) in zip(self._raw_panels, self.PANEL_SPECS):
            target_x = int(round(x * sx))
            target_y = int(round(y * sy))
            target_w = max(1, int(round(pw * sx)))
            target_h = max(1, int(round(ph * sy)))
            scaled_surf = pygame.transform.scale(raw_surf, (target_w, target_h))
            self._scaled_panels.append((scaled_surf, pygame.Rect(target_x, target_y, target_w, target_h), direction))

        self._scaled_size = current_size
        self._font_hint = self._load_hint_font(max(12, int(14 * sy)))

    def reset(self) -> None:
        """Resets cutscene timer from the beginning."""
        self._elapsed = 0.0

    def update(self, dt: float) -> bool:
        """Advances cutscene timer. Returns True when cutscene is finished."""
        self._elapsed += dt
        total_duration = (len(self.PANEL_SPECS) - 1) * self.STEP_INTERVAL + self.SLIDE_DURATION + self.HOLD_AFTER_ALL
        return self._elapsed >= total_duration

    @staticmethod
    def _ease_out_cubic(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return 1.0 - (1.0 - t) ** 3

    def draw(self) -> None:
        """Renders the 4 comic panels with sequential left/right slide-in animation."""
        self._ensure_scaled()
        w, h = self._screen.get_size()
        self._screen.fill(Palette.PURE_BLACK)

        for idx, (surf, target_rect, direction) in enumerate(self._scaled_panels):
            start_time = idx * self.STEP_INTERVAL
            if self._elapsed < start_time:
                continue

            progress = (self._elapsed - start_time) / self.SLIDE_DURATION
            eased = self._ease_out_cubic(progress)

            if direction < 0:
                start_x = -target_rect.width
            else:
                start_x = w

            cur_x = int(start_x + (target_rect.x - start_x) * eased)
            self._screen.blit(surf, (cur_x, target_rect.y))

        # Subtle skip / starting hint at bottom-center
        all_landed_time = (len(self.PANEL_SPECS) - 1) * self.STEP_INTERVAL + self.SLIDE_DURATION
        hint_text = "Memulai Level 1..." if self._elapsed >= all_landed_time else "[SPACE / KLIK] Skip"
        hint_surf = self._font_hint.render(hint_text, False, Palette.CREAM_GOLD if self._elapsed >= all_landed_time else Palette.CREAM_GREY)
        hint_rect = hint_surf.get_rect(center=(w // 2, h - max(18, int(24 * (h / 1080.0)))))
        bg_rect = hint_rect.inflate(16, 8)
        pygame.draw.rect(self._screen, Palette.DEEP_NIGHT, bg_rect)
        pygame.draw.rect(self._screen, Palette.SLATE_TEAL, bg_rect, width=1)
        self._screen.blit(hint_surf, hint_rect)
