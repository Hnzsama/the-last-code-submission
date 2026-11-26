"""
MenuView renders the Main Menu (with animated menu_bg.gif background),
Settings screen, and About screen using the GeistPixel font.
"""

from pathlib import Path
from typing import Dict, List, Tuple
import pygame
from PIL import Image, ImageSequence
from ..palette import Palette


class MenuView:
    """
    Renders Main Menu, Settings, and About overlays with animated pixel-art background.
    """

    MENU_OPTIONS: List[Tuple[str, str]] = [
        ("start", "New Game"),
        ("continue", "Continue"),
        ("settings", "Settings"),
        ("about", "About"),
        ("quit", "Quit"),
    ]

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._assets_dir = Path(__file__).resolve().parent.parent.parent / "assets"

        # Load pixel font (fallback to SysFont if missing)
        self._font_path = self._assets_dir / "fonts" / "GeistPixel-Regular-VariableFont_ELSH.ttf"
        self._font_title = self._load_font(self._font_path, 40, bold=False)
        self._font_btn = self._load_font(self._font_path, 18, bold=False)
        self._font_sub = self._load_font(self._font_path, 16, bold=False)
        self._font_mini = self._load_font(self._font_path, 12, bold=False)
        self._font_body = pygame.font.SysFont("sans-serif", 16)
        self._font_small = pygame.font.SysFont("sans-serif", 13)
        self._last_font_scale: float = 1.0

        # Load animated GIF frames (raw + cached scaled) for menu background
        self._raw_bg_frames: List[pygame.Surface] = []
        self._bg_frames: List[pygame.Surface] = []
        self._scaled_size: Tuple[int, int] = (0, 0)
        self._bg_durations: List[float] = []
        self._bg_index: int = 0
        self._bg_timer: float = 0.0
        self._load_menu_gif()

        # Clickable rects updated during draw
        self.menu_rects: Dict[str, pygame.Rect] = {}
        self.level_rects: Dict[int, pygame.Rect] = {}
        self.settings_rects: Dict[str, pygame.Rect] = {}
        self.back_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)

    def _load_font(self, font_path: Path, size: int, bold: bool = False) -> pygame.font.Font:
        if font_path.exists():
            try:
                return pygame.font.Font(str(font_path), size)
            except Exception:
                pass
        return pygame.font.SysFont("sans-serif", size, bold=bold)

    def _load_menu_gif(self) -> None:
        """Loads all raw frames of assets/menu_bg.gif."""
        gif_path = self._assets_dir / "menu_bg.gif"
        if not gif_path.exists():
            return

        try:
            with Image.open(gif_path) as im:
                for frame in ImageSequence.Iterator(im):
                    rgba = frame.convert("RGBA")
                    surf = pygame.image.fromstring(rgba.tobytes(), rgba.size, "RGBA").convert_alpha()
                    self._raw_bg_frames.append(surf)
                    duration_ms = frame.info.get("duration", 450)
                    self._bg_durations.append(max(0.05, duration_ms / 1000.0))
        except Exception:
            self._raw_bg_frames.clear()
            self._bg_durations.clear()

        self._ensure_scaled_bg()

    def _ensure_scaled_bg(self) -> None:
        """Rescales cached GIF frames and menu fonts if window size changed."""
        current_size = self._screen.get_size()
        if current_size != self._scaled_size and self._raw_bg_frames:
            self._bg_frames = [pygame.transform.scale(f, current_size) for f in self._raw_bg_frames]
            self._scaled_size = current_size

        scale = current_size[1] / 720.0
        if abs(scale - self._last_font_scale) > 0.05:
            self._last_font_scale = scale
            self._font_title = self._load_font(self._font_path, max(24, int(40 * scale)), bold=False)
            self._font_btn = self._load_font(self._font_path, max(14, int(18 * scale)), bold=False)
            self._font_sub = self._load_font(self._font_path, max(12, int(16 * scale)), bold=False)
            self._font_mini = self._load_font(self._font_path, max(10, int(12 * scale)), bold=False)

    def update(self, dt: float) -> None:
        """Advances animated GIF background."""
        if len(self._bg_frames) <= 1:
            return
        self._bg_timer += dt
        current_duration = self._bg_durations[self._bg_index]
        if self._bg_timer >= current_duration:
            self._bg_timer -= current_duration
            self._bg_index = (self._bg_index + 1) % len(self._bg_frames)

    def _draw_background(self, dim_alpha: int = 0) -> None:
        """Draws current menu_bg.gif frame, scaled to current window size."""
        self._ensure_scaled_bg()
        w, h = self._screen.get_width(), self._screen.get_height()
        if self._bg_frames:
            self._screen.blit(self._bg_frames[self._bg_index], (0, 0))
        else:
            self._screen.fill((20, 24, 38))

        if dim_alpha > 0:
            overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            overlay.fill((12, 16, 28, dim_alpha))
            self._screen.blit(overlay, (0, 0))

    def _draw_gradient_pixel_text(
        self,
        font: pygame.font.Font,
        text: str,
        top_color: Tuple[int, int, int],
        bottom_color: Tuple[int, int, int],
        outline_color: Tuple[int, int, int],
        shadow_color: Tuple[int, int, int],
        center: Tuple[int, int],
        shadow_depth: int = 4,
    ) -> None:
        """Draws crisp pixel text with a vertical color gradient, 1px outline, and 3D pixel shadow."""
        cx, cy = center
        base_surf = font.render(text, False, (255, 255, 255)).convert_alpha()
        tw, th = base_surf.get_size()

        # Apply vertical gradient onto base_surf using alpha mask
        grad_surf = pygame.Surface((tw, th), pygame.SRCALPHA)
        for y in range(th):
            t = y / max(1, th - 1)
            r = int(top_color[0] + (bottom_color[0] - top_color[0]) * t)
            g = int(top_color[1] + (bottom_color[1] - top_color[1]) * t)
            b = int(top_color[2] + (bottom_color[2] - top_color[2]) * t)
            pygame.draw.line(grad_surf, (r, g, b, 255), (0, y), (tw, y))
        grad_surf.blit(base_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        # 3D extruded pixel drop shadow
        shadow_surf = font.render(text, False, shadow_color)
        for step in range(shadow_depth, 0, -1):
            self._screen.blit(shadow_surf, shadow_surf.get_rect(center=(cx + step, cy + step)))

        # Crisp 1px pixel outline
        outline_surf = font.render(text, False, outline_color)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            self._screen.blit(outline_surf, outline_surf.get_rect(center=(cx + dx, cy + dy)))

        # Main gradient text
        self._screen.blit(grad_surf, grad_surf.get_rect(center=(cx, cy)))

    def _draw_pixel_button(
        self,
        rect: pygame.Rect,
        label: str,
        is_selected: bool,
        scale: float,
        disabled: bool = False,
    ) -> None:
        """Draws a crisp retro OS pixel-bevel button matching the right-side window."""
        b = max(2, int(2 * scale))
        if disabled:
            # Muted / disabled button style
            pygame.draw.rect(self._screen, (186, 198, 208), rect)
            pygame.draw.rect(self._screen, (148, 166, 180), rect, width=1)
            lbl_surf = self._font_btn.render(label, False, (124, 142, 156))
            self._screen.blit(lbl_surf, lbl_surf.get_rect(center=rect.center))
            return

        if is_selected:
            # Elevated dark slate-teal button with warm gold accent & drop shadow
            shadow_rect = rect.move(b + 1, b + 1)
            pygame.draw.rect(self._screen, Palette.BTN_DROP_SHADOW, shadow_rect)

            pygame.draw.rect(self._screen, Palette.BTN_ACTIVE_BG, rect)
            # Outer pixel border
            pygame.draw.rect(self._screen, Palette.TEAL_OUTLINE, rect, width=b)
            # Top & left inner highlight
            pygame.draw.line(self._screen, Palette.STEEL_LIGHT, (rect.left + b, rect.top + b), (rect.right - b - 1, rect.top + b), b)
            pygame.draw.line(self._screen, Palette.STEEL_LIGHT, (rect.left + b, rect.top + b), (rect.left + b, rect.bottom - b - 1), b)
            # Left gold selection bar
            accent_w = max(4, int(5 * scale))
            pygame.draw.rect(
                self._screen,
                Palette.GOLD_ACCENT,
                (rect.left + b, rect.top + b, accent_w, rect.height - 2 * b),
            )
            text_color = Palette.BTN_ACTIVE_TEXT
            display_label = f"> {label}"
        else:
            # Classic retro light-steel 3D bevel button
            pygame.draw.rect(self._screen, Palette.BTN_BG, rect)
            # Top & left bright highlight
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (rect.left, rect.top), (rect.right - 1, rect.top), b)
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (rect.left, rect.top), (rect.left, rect.bottom - 1), b)
            # Bottom & right bevel shadow
            pygame.draw.line(self._screen, Palette.BTN_SHADOW, (rect.left, rect.bottom - b), (rect.right - 1, rect.bottom - b), b)
            pygame.draw.line(self._screen, Palette.BTN_SHADOW, (rect.right - b, rect.top), (rect.right - b, rect.bottom - 1), b)
            # Crisp 1px outer frame
            pygame.draw.rect(self._screen, Palette.BTN_BORDER, rect, width=1)
            text_color = Palette.BTN_TEXT
            display_label = label

        lbl_surf = self._font_btn.render(display_label, False, text_color)
        self._screen.blit(lbl_surf, lbl_surf.get_rect(center=rect.center))

    def draw_main_menu(
        self,
        selected_index: int,
        has_played: bool = False,
        ai_online: bool = False,
        ai_model: str = "",
    ) -> None:
        """Renders the Main Menu with animated GIF background, window-centered title, and 4 options in the right white panel."""
        w, h = self._screen.get_width(), self._screen.get_height()
        self._draw_background(dim_alpha=0)

        # Window center in menu_bg.gif: x ≈ 35% width, y ≈ 20% height
        win_cx = int(w * 0.35)
        win_cy = int(h * 0.20)
        scale_y = h / 720.0

        # Title centered inside the window using GeistPixel font, matched to menu_bg.gif palette
        shadow_depth = max(3, int(4 * scale_y))
        self._draw_gradient_pixel_text(
            self._font_title,
            "The Last Code",
            top_color=Palette.TITLE_TOP,
            bottom_color=Palette.TITLE_BOTTOM,
            outline_color=Palette.TEAL_OUTLINE,
            shadow_color=Palette.TITLE_SHADOW,
            center=(win_cx, int(win_cy - 24 * scale_y)),
            shadow_depth=shadow_depth,
        )
        self._draw_gradient_pixel_text(
            self._font_title,
            "Submissions",
            top_color=Palette.SUBTITLE_TOP,
            bottom_color=Palette.SUBTITLE_BOTTOM,
            outline_color=Palette.TEAL_OUTLINE,
            shadow_color=Palette.TITLE_SHADOW,
            center=(win_cx, int(win_cy + 24 * scale_y)),
            shadow_depth=shadow_depth,
        )

        # Retro titlebar label inside the right-side window's blue header (x: 0.765..0.943, y: 0.183..0.213)
        panel_left = int(w * 0.765)
        panel_right = int(w * 0.943)
        panel_cx = int(w * 0.854)
        header_lbl = self._font_mini.render("MENU.EXE", False, (242, 248, 252))
        self._screen.blit(header_lbl, (panel_left + int(10 * scale_y), int(h * 0.190)))

        # 5 Retro pixel-bevel buttons placed inside the blank white/light-blue window on the right
        btn_w = int(w * 0.152)
        btn_h = max(32, int(40 * scale_y))
        btn_gap = max(8, int(13 * scale_y))
        start_y = int(h * 0.305)
        self.menu_rects.clear()

        for idx, (key, label) in enumerate(self.MENU_OPTIONS):
            bx = panel_cx - btn_w // 2
            by = start_y + idx * (btn_h + btn_gap)
            rect = pygame.Rect(bx, by, btn_w, btn_h)
            self.menu_rects[key] = rect
            is_disabled = (key == "continue" and not has_played)
            self._draw_pixel_button(
                rect,
                label,
                is_selected=(idx == selected_index and not is_disabled),
                scale=scale_y,
                disabled=is_disabled,
            )

        # Subtle retro footer inside the bottom of the white window
        footer_y = int(h * 0.855)
        pad_x = int(14 * scale_y)
        pygame.draw.line(
            self._screen,
            (168, 190, 206),
            (panel_left + pad_x, footer_y - int(14 * scale_y)),
            (panel_right - pad_x, footer_y - int(14 * scale_y)),
            max(1, int(scale_y)),
        )
        hint_surf = self._font_mini.render("SELECT: W/S  |  OK: ENTER", False, (96, 122, 144))
        self._screen.blit(hint_surf, hint_surf.get_rect(center=(panel_cx, footer_y)))

    def draw_level_select(
        self,
        selected_level: int,
        unlocked_level: int = 1,
        level_records: Dict[str, dict] = None,
    ) -> None:
        """Renders placeholder Continue / Level Select screen (Levels 1 - 10 with lock & record state)."""
        w, h = self._screen.get_width(), self._screen.get_height()
        scale_y = h / 720.0
        self._draw_background(dim_alpha=195)

        panel_w = min(int(w * 0.82), int(760 * max(1.0, scale_y)))
        panel_h = min(int(h * 0.78), int(480 * max(1.0, scale_y)))
        px, py = (w - panel_w) // 2, (h - panel_h) // 2

        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (15, 33, 39, 240), (0, 0, panel_w, panel_h))
        pygame.draw.rect(panel, Palette.STEEL_LIGHT, (0, 0, panel_w, panel_h), width=2)
        self._screen.blit(panel, (px, py))

        title_surf = self._font_title.render("CONTINUE - PILIH LEVEL", False, Palette.CREAM_GOLD)
        self._screen.blit(title_surf, title_surf.get_rect(center=(w // 2, py + int(48 * scale_y))))

        sub_surf = self._font_small.render(
            f"Level Terbuka: {unlocked_level} / 10   (Selesaikan level sebelumnya untuk membuka level berikutnya)",
            True,
            Palette.MINT_WHITE,
        )
        self._screen.blit(sub_surf, sub_surf.get_rect(center=(w // 2, py + int(84 * scale_y))))

        # 5x2 Grid for Levels 1..10
        cols, rows = 5, 2
        gap_x = int(18 * scale_y)
        gap_y = int(20 * scale_y)
        cell_w = int((panel_w - int(80 * scale_y) - (cols - 1) * gap_x) / cols)
        cell_h = int(96 * scale_y)
        grid_w = cols * cell_w + (cols - 1) * gap_x
        start_x = (w - grid_w) // 2
        start_y = py + int(124 * scale_y)

        self.level_rects.clear()
        for lvl in range(1, 11):
            idx = lvl - 1
            r, c = divmod(idx, cols)
            bx = start_x + c * (cell_w + gap_x)
            by = start_y + r * (cell_h + gap_y)
            rect = pygame.Rect(bx, by, cell_w, cell_h)
            self.level_rects[lvl] = rect

            is_locked = lvl > unlocked_level
            is_sel = (lvl == selected_level) and not is_locked
            rec = (level_records or {}).get(str(lvl), {})
            is_done = bool(rec.get("completed", False))
            best_score = int(rec.get("best_score", 0))

            if is_locked:
                bg = (20, 32, 40)
                border = (56, 74, 86)
                num_color = (92, 110, 124)
                sub_label = "LOCKED"
                sub_color = (120, 134, 146)
            else:
                bg = Palette.BTN_ACTIVE_BG if is_sel else Palette.SLATE_DARK
                border = Palette.CREAM_GOLD if is_sel else Palette.STEEL_LIGHT
                num_color = Palette.CREAM_GOLD if is_sel else Palette.SKY_WHITE
                if is_done:
                    sub_label = f"OK | {best_score} pts"
                    sub_color = (120, 230, 160)
                else:
                    sub_label = "Mudah" if lvl <= 3 else ("Sedang" if lvl <= 7 else "Sulit")
                    sub_color = Palette.WARM_GOLD if is_sel else Palette.STEEL_GREY

            pygame.draw.rect(self._screen, bg, rect)
            pygame.draw.rect(self._screen, border, rect, width=2 if is_sel else 1)

            num_surf = self._font_btn.render(f"LVL {lvl}", False, num_color)
            self._screen.blit(num_surf, num_surf.get_rect(center=(rect.centerx, rect.centery - int(10 * scale_y))))

            diff_surf = self._font_small.render(sub_label, True, sub_color)
            self._screen.blit(diff_surf, diff_surf.get_rect(center=(rect.centerx, rect.centery + int(18 * scale_y))))

        # Back button
        btn_w, btn_h = int(220 * scale_y), int(42 * scale_y)
        self.back_rect = pygame.Rect(w // 2 - btn_w // 2, py + panel_h - int(66 * scale_y), btn_w, btn_h)
        pygame.draw.rect(self._screen, Palette.BTN_ACTIVE_BG, self.back_rect)
        pygame.draw.rect(self._screen, Palette.STEEL_LIGHT, self.back_rect, width=2)
        back_lbl = self._font_sub.render("Kembali [ESC]", False, Palette.CREAM_GOLD)
        self._screen.blit(back_lbl, back_lbl.get_rect(center=self.back_rect.center))

    def draw_settings(
        self,
        selected_index: int,
        deadline_seconds: int,
        quiz_duration: int,
        ai_enabled: bool,
        ai_online: bool,
    ) -> None:
        """Renders interactive Settings screen."""
        w, h = self._screen.get_width(), self._screen.get_height()
        self._draw_background(dim_alpha=185)

        panel_w, panel_h = 620, 420
        px, py = (w - panel_w) // 2, (h - panel_h) // 2
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (20, 26, 42, 240), (0, 0, panel_w, panel_h), border_radius=10)
        pygame.draw.rect(panel, (100, 140, 210), (0, 0, panel_w, panel_h), width=2, border_radius=10)
        self._screen.blit(panel, (px, py))

        title_surf = self._font_title.render("SETTINGS", True, (255, 215, 100))
        self._screen.blit(title_surf, title_surf.get_rect(center=(w // 2, py + 48)))

        rows = [
            ("deadline", f"Waktu Deadline: {deadline_seconds} detik"),
            ("quiz_timer", f"Durasi Kuis: {quiz_duration} detik"),
            ("ai_toggle", f"AI Quiz (Ollama): {'AKTIF' if ai_enabled else 'NONAKTIF'} ({'Online' if ai_online else 'Offline'})"),
            ("back", "Kembali ke Menu"),
        ]

        self.settings_rects.clear()
        row_w, row_h = 520, 50
        start_y = py + 110

        for idx, (key, text) in enumerate(rows):
            rx = w // 2 - row_w // 2
            ry = start_y + idx * 64
            rect = pygame.Rect(rx, ry, row_w, row_h)
            self.settings_rects[key] = rect

            is_sel = idx == selected_index
            bg = (40, 60, 96) if is_sel else (28, 36, 56)
            border = (255, 215, 100) if is_sel else (70, 88, 130)
            pygame.draw.rect(self._screen, bg, rect, border_radius=8)
            pygame.draw.rect(self._screen, border, rect, width=2, border_radius=8)

            txt_color = (255, 235, 150) if is_sel else (225, 232, 248)
            lbl = self._font_body.render(f"{'> ' if is_sel else ''}{text}", True, txt_color)
            self._screen.blit(lbl, lbl.get_rect(center=rect.center))

        hint = self._font_small.render(
            "Tekan [Enter / Klik] untuk mengubah opsi  |  [ESC] Kembali",
            True,
            (170, 180, 205),
        )
        self._screen.blit(hint, hint.get_rect(center=(w // 2, py + panel_h - 28)))

    def draw_about(self, ai_model: str) -> None:
        """Renders the About & How to Play screen."""
        w, h = self._screen.get_width(), self._screen.get_height()
        self._draw_background(dim_alpha=190)

        panel_w, panel_h = 760, 540
        px, py = (w - panel_w) // 2, (h - panel_h) // 2
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (20, 26, 42, 240), (0, 0, panel_w, panel_h), border_radius=10)
        pygame.draw.rect(panel, (100, 140, 210), (0, 0, panel_w, panel_h), width=2, border_radius=10)
        self._screen.blit(panel, (px, py))

        title_surf = self._font_title.render("ABOUT", True, (255, 215, 100))
        self._screen.blit(title_surf, title_surf.get_rect(center=(w // 2, py + 44)))

        lines = [
            ("The Last Code Submissions", True),
            ("Game edukasi 2D Forward Perspective Runner berbasis Python & Pygame.", False),
            ("Berlarilah menuju Ruang Dosen untuk mengumpulkan tugas sebelum deadline habis!", False),
            ("", False),
            ("Kontrol & Gameplay:", True),
            ("  • [A / ◀] dan [D / ▶] : Pindah jalur kiri / kanan   |   [P] : Pause", False),
            ("  • Mahasiswa & Dosen  : Memicu kuis Informatika (jawab dengan [1]-[4])", False),
            ("  • SpeedBoost / SlowDown : Efek kecepatan sementara di lorong kampus", False),
            ("", False),
            ("Teknologi & Konsep PBO:", True),
            ("  • Encapsulation, Inheritance, Polymorphism, & Abstraction (ABC)", False),
            (f"  • AI Quiz Generator & Evaluator: Ollama ({ai_model}) + Offline Fallback", False),
        ]

        cur_y = py + 92
        for text, is_heading in lines:
            if not text:
                cur_y += 10
                continue
            color = (120, 210, 255) if is_heading else (220, 228, 242)
            surf = self._font_body.render(text, True, color)
            self._screen.blit(surf, (px + 42, cur_y))
            cur_y += 28

        btn_w, btn_h = 240, 44
        self.back_rect = pygame.Rect(w // 2 - btn_w // 2, py + panel_h - 68, btn_w, btn_h)
        pygame.draw.rect(self._screen, (40, 60, 96), self.back_rect, border_radius=8)
        pygame.draw.rect(self._screen, (255, 215, 100), self.back_rect, width=2, border_radius=8)
        back_lbl = self._font_sub.render("Kembali [ESC]", True, (255, 235, 150))
        self._screen.blit(back_lbl, back_lbl.get_rect(center=self.back_rect.center))
