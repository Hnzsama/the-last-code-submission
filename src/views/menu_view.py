"""
MenuView renders the Main Menu (with animated menu_bg.gif background),
Settings screen, and About screen using the GeistPixel font.
"""

from pathlib import Path
from typing import Dict, List, Tuple
import pygame
from PIL import Image, ImageSequence
from ..palette import Palette, load_pixel_font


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

        # Load readable pixel font (Pixelify Sans) across menu, buttons, labels, and sub-windows
        self._font_path = self._assets_dir / "fonts" / "PixelifySans.ttf"
        self._font_title = load_pixel_font(42, bold=True)
        self._font_btn = load_pixel_font(17, bold=True)
        self._font_sub = load_pixel_font(16, bold=True)
        self._font_mini = load_pixel_font(12, bold=True)
        self._font_body = load_pixel_font(16, bold=False)
        self._font_small = load_pixel_font(14, bold=False)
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
        self.resolution_dropdown_rects: Dict[int, pygame.Rect] = {}
        self.volume_slider_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
        self.back_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
        self.level_close_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
        self.settings_close_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
        self.about_close_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)

        # Level, Settings & About retro window & folder icon assets
        win_path = self._assets_dir / "level_window.png"
        self._raw_level_win = pygame.image.load(str(win_path)).convert_alpha() if win_path.exists() else None
        self._level_win_scaled: pygame.Surface | None = None
        self._level_win_size: Tuple[int, int] = (0, 0)

        set_win_path = self._assets_dir / "ui" / "settings_window.png"
        self._raw_settings_win = pygame.image.load(str(set_win_path)).convert_alpha() if set_win_path.exists() else None
        self._settings_win_scaled: pygame.Surface | None = None
        self._settings_win_size: Tuple[int, int] = (0, 0)

        abt_win_path = self._assets_dir / "ui" / "about_window.png"
        self._raw_about_win = pygame.image.load(str(abt_win_path)).convert_alpha() if abt_win_path.exists() else None
        self._about_win_scaled: pygame.Surface | None = None
        self._about_win_size: Tuple[int, int] = (0, 0)

        self._raw_folder_icons: Dict[str, pygame.Surface] = {}
        for key, fname in (("locked", "folder_locked.png"), ("unlocked", "folder_unlocked.png")):
            fpath = self._assets_dir / "ui" / fname
            if fpath.exists():
                self._raw_folder_icons[key] = pygame.image.load(str(fpath)).convert_alpha()
        self._folder_scaled: Dict[str, pygame.Surface] = {}
        self._folder_icon_h: int = 0

    def _load_ui_font(self, names: str, size: int, bold: bool = False) -> pygame.font.Font:
        return pygame.font.SysFont(names, size, bold=bold)

    def _load_font(self, font_path: Path, size: int, bold: bool = False) -> pygame.font.Font:
        if font_path.exists():
            try:
                return pygame.font.Font(str(font_path), size)
            except Exception:
                pass
        return pygame.font.SysFont("segoeui,tahoma,arial", size, bold=bold)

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
            self._bg_frames = [pygame.transform.smoothscale(f, current_size) for f in self._raw_bg_frames]
            self._scaled_size = current_size

        scale = current_size[1] / 720.0
        if abs(scale - self._last_font_scale) > 0.05:
            self._last_font_scale = scale
            self._font_title = load_pixel_font(max(26, int(42 * scale)), bold=True)
            self._font_btn = load_pixel_font(max(14, int(17 * scale)), bold=True)
            self._font_sub = load_pixel_font(max(13, int(16 * scale)), bold=True)
            self._font_mini = load_pixel_font(max(10, int(12 * scale)), bold=True)
            self._font_body = load_pixel_font(max(13, int(16 * scale)), bold=False)
            self._font_small = load_pixel_font(max(12, int(14 * scale)), bold=False)

    def update(self, dt: float) -> None:
        """Advances animated GIF background."""
        if len(self._bg_frames) <= 1:
            return
        self._bg_timer += dt
        current_duration = self._bg_durations[self._bg_index]
        if self._bg_timer >= current_duration:
            self._bg_timer -= current_duration
            self._bg_index = (self._bg_index + 1) % len(self._bg_frames)

    def _draw_dim_overlay(self, dim_alpha: int) -> None:
        if dim_alpha > 0:
            w, h = self._screen.get_width(), self._screen.get_height()
            overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            overlay.fill((12, 16, 28, dim_alpha))
            self._screen.blit(overlay, (0, 0))

    def _draw_background(self, dim_alpha: int = 0) -> None:
        """Draws current menu_bg.gif frame, scaled to current window size."""
        self._ensure_scaled_bg()
        if self._bg_frames:
            self._screen.blit(self._bg_frames[self._bg_index], (0, 0))
        else:
            self._screen.fill((20, 24, 38))
        self._draw_dim_overlay(dim_alpha)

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
            lbl_surf = self._font_btn.render(label, True, (124, 142, 156))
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

        lbl_surf = self._font_btn.render(display_label, True, text_color)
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

        self._draw_right_menu(selected_index, has_played)

    def _draw_right_menu(self, selected_index: int, has_played: bool = False) -> None:
        """Draws the MENU.EXE titlebar, 4 retro pixel-bevel buttons, and footer on the right window."""
        w, h = self._screen.get_width(), self._screen.get_height()
        scale_y = h / 720.0

        # Retro titlebar label inside the right-side window's blue header (x: 0.765..0.943, y: 0.183..0.213)
        panel_left = int(w * 0.765)
        panel_right = int(w * 0.943)
        panel_cx = int(w * 0.854)
        header_lbl = self._font_mini.render("MENU.EXE", True, (242, 248, 252))
        self._screen.blit(header_lbl, header_lbl.get_rect(midleft=(panel_left + int(10 * scale_y), int(h * 0.198))))

        # Retro pixel-bevel buttons symmetrically placed inside the right white window
        btn_w = int(w * 0.148)
        btn_h = max(34, int(42 * scale_y))
        btn_gap = max(10, int(15 * scale_y))
        start_y = int(h * 0.315)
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
        hint_surf = self._font_mini.render("SELECT: W/S  |  OK: ENTER", True, (96, 122, 144))
        self._screen.blit(hint_surf, hint_surf.get_rect(center=(panel_cx, footer_y)))

    def draw_level_select(
        self,
        selected_level: int,
        unlocked_level: int = 1,
        level_records: Dict[str, dict] = None,
        menu_selected_index: int = 1,
        has_played: bool = True,
    ) -> None:
        """Renders placeholder Continue / Level Select screen (Levels 1 - 10 with lock & record state)."""
        w, h = self._screen.get_width(), self._screen.get_height()
        scale_y = h / 720.0
        self._draw_background(dim_alpha=0)
        self._draw_right_menu(menu_selected_index, has_played)
        self._draw_dim_overlay(155)

        area_cx = int(w * 0.38)
        panel_w = min(int(w * 0.70), int(700 * max(1.0, scale_y)))
        panel_h = min(int(h * 0.78), int(480 * max(1.0, scale_y)))
        px, py = area_cx - panel_w // 2, (h - panel_h) // 2

        if self._raw_level_win is not None:
            if self._level_win_size != (panel_w, panel_h):
                self._level_win_scaled = pygame.transform.scale(self._raw_level_win, (panel_w, panel_h))
                self._level_win_size = (panel_w, panel_h)
            self._screen.blit(self._level_win_scaled, (px, py))
        else:
            pygame.draw.rect(self._screen, (217, 229, 237), (px, py, panel_w, panel_h))
            pygame.draw.rect(self._screen, (119, 163, 193), (px, py, panel_w, int(panel_h * 0.125)))
            pygame.draw.rect(self._screen, Palette.BTN_BORDER, (px, py, panel_w, panel_h), width=2)

        titlebar_h = int(panel_h * 0.125)
        self.level_close_rect = pygame.Rect(px + panel_w - int(44 * scale_y), py, int(44 * scale_y), titlebar_h)

        bar_lbl = self._font_mini.render("LEVEL.EXE  -  PILIH LEVEL", True, (242, 248, 252))
        self._screen.blit(bar_lbl, bar_lbl.get_rect(midleft=(px + int(16 * scale_y), py + titlebar_h // 2)))

        sub_surf = self._font_small.render(
            f"Level Terbuka: {unlocked_level} / 10   (Selesaikan level untuk membuka berikutnya)",
            True,
            (38, 58, 76),
        )
        self._screen.blit(sub_surf, sub_surf.get_rect(center=(area_cx, py + titlebar_h + int(24 * scale_y))))

        # 5x2 Grid for Levels 1..10 (folder icon as level tile)
        cols, rows = 5, 2
        gap_x = int(14 * scale_y)
        gap_y = int(16 * scale_y)
        cell_w = int((panel_w - int(64 * scale_y) - (cols - 1) * gap_x) / cols)
        cell_h = int(104 * scale_y)
        grid_w = cols * cell_w + (cols - 1) * gap_x
        start_x = area_cx - grid_w // 2
        start_y = py + titlebar_h + int(48 * scale_y)

        icon_h = max(44, int(cell_h * 0.66))
        if icon_h != self._folder_icon_h:
            self._folder_icon_h = icon_h
            self._folder_scaled.clear()
            for k, raw in self._raw_folder_icons.items():
                iw = max(32, int(icon_h * raw.get_width() / max(1, raw.get_height())))
                self._folder_scaled[k] = pygame.transform.smoothscale(raw, (iw, icon_h))

        b = max(2, int(2 * scale_y))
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
                num_color = (104, 98, 72)
                sub_label = "LOCKED"
                sub_color = (122, 134, 146)
            elif is_sel:
                # Subtle retro OS selection highlight behind folder
                sel_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                pygame.draw.rect(sel_surf, (76, 127, 163, 45), (0, 0, rect.width, rect.height), border_radius=6)
                pygame.draw.rect(sel_surf, (*Palette.STEEL_BLUE, 180), (0, 0, rect.width, rect.height), width=b, border_radius=6)
                self._screen.blit(sel_surf, rect.topleft)
                num_color = Palette.NAVY_DARK
                if is_done:
                    sub_label = f"OK | {best_score} pts"
                    sub_color = (22, 128, 70)
                else:
                    sub_label = "Mudah" if lvl <= 3 else ("Sedang" if lvl <= 7 else "Sulit")
                    sub_color = Palette.COBALT_BLUE
            else:
                num_color = (42, 48, 56)
                if is_done:
                    sub_label = f"OK | {best_score} pts"
                    sub_color = (22, 118, 66)
                else:
                    sub_label = "Mudah" if lvl <= 3 else ("Sedang" if lvl <= 7 else "Sulit")
                    sub_color = (64, 84, 104)

            folder_icon = self._folder_scaled.get("locked" if is_locked else "unlocked")
            folder_cy = rect.top + int(cell_h * 0.38)
            if folder_icon is not None:
                icon_rect = folder_icon.get_rect(center=(rect.centerx, folder_cy))
                if is_locked:
                    dim_icon = folder_icon.copy()
                    dim_icon.set_alpha(175)
                    self._screen.blit(dim_icon, icon_rect)
                else:
                    self._screen.blit(folder_icon, icon_rect)
                # Level label centered inside the folder front flap
                num_y = icon_rect.top + int(icon_rect.height * 0.62)
            else:
                num_y = folder_cy

            num_surf = self._font_btn.render(f"LVL {lvl}", True, num_color)
            self._screen.blit(num_surf, num_surf.get_rect(center=(rect.centerx, num_y)))

            sub_y = rect.top + int(cell_h * 0.85)
            diff_surf = self._font_small.render(sub_label, True, sub_color)
            self._screen.blit(diff_surf, diff_surf.get_rect(center=(rect.centerx, sub_y)))

        # Back button (retro bevel style)
        btn_w, btn_h = int(200 * scale_y), int(38 * scale_y)
        self.back_rect = pygame.Rect(area_cx - btn_w // 2, py + panel_h - int(58 * scale_y), btn_w, btn_h)
        self._draw_pixel_button(self.back_rect, "Kembali [ESC]", is_selected=False, scale=scale_y)

    SETTINGS_KEYS: List[str] = [
        "ai_toggle",
        "fullscreen",
        "resolution",
        "volume",
        "back",
    ]

    def draw_settings(
        self,
        selected_index: int,
        ai_enabled: bool,
        ai_online: bool,
        display_mode: str = "windowed",
        resolution: Tuple[int, int] = (1024, 720),
        volume: int = 80,
        res_dropdown_open: bool = False,
        res_options: List[Tuple[int, int]] | None = None,
        res_hovered_idx: int = -1,
        menu_selected_index: int = 2,
        has_played: bool = False,
    ) -> None:
        """Renders interactive Settings screen."""
        w, h = self._screen.get_width(), self._screen.get_height()
        scale_y = h / 720.0
        self._draw_background(dim_alpha=0)
        self._draw_right_menu(menu_selected_index, has_played)
        self._draw_dim_overlay(155)

        area_cx = int(w * 0.38)
        panel_w = min(int(w * 0.70), int(640 * max(1.0, scale_y)))
        panel_h = min(int(h * 0.78), int(460 * max(1.0, scale_y)))
        px, py = area_cx - panel_w // 2, (h - panel_h) // 2

        if self._raw_settings_win is not None:
            if self._settings_win_size != (panel_w, panel_h):
                self._settings_win_scaled = pygame.transform.scale(self._raw_settings_win, (panel_w, panel_h))
                self._settings_win_size = (panel_w, panel_h)
            self._screen.blit(self._settings_win_scaled, (px, py))
        else:
            pygame.draw.rect(self._screen, Palette.PANEL_BODY, (px, py, panel_w, panel_h))
            pygame.draw.rect(self._screen, Palette.STEEL_LIGHT, (px, py, panel_w, int(panel_h * 0.125)))
            pygame.draw.rect(self._screen, Palette.BTN_BORDER, (px, py, panel_w, panel_h), width=2)

        titlebar_h = int(panel_h * 0.125)
        self.settings_close_rect = pygame.Rect(px + panel_w - int(44 * scale_y), py, int(44 * scale_y), titlebar_h)
        bar_lbl = self._font_mini.render("SETTINGS.EXE  -  KONFIGURASI", True, (242, 248, 252))
        self._screen.blit(bar_lbl, bar_lbl.get_rect(midleft=(px + int(16 * scale_y), py + titlebar_h // 2)))

        res_label = f"{resolution[0]}x{resolution[1]}"
        rows = [
            ("ai_toggle", f"AI Quiz (Ollama) [{'Online' if ai_online else 'Offline'}]"),
            ("fullscreen", "Mode Layar"),
            ("resolution", "Resolusi"),
            ("volume", "Volume Audio"),
            ("back", "Kembali ke Menu"),
        ]

        self.settings_rects.clear()
        self.resolution_dropdown_rects.clear()
        self.volume_slider_rect = pygame.Rect(0, 0, 0, 0)
        row_w = min(panel_w - int(56 * scale_y), int(560 * max(1.0, scale_y)))
        row_h = max(36, int(44 * scale_y))
        row_step = max(44, int(56 * scale_y))
        start_y = py + titlebar_h + int(34 * scale_y)
        pad_x = int(16 * scale_y)
        b = max(2, int(2 * scale_y))

        for idx, (key, label_text) in enumerate(rows):
            is_sel = idx == selected_index
            if key == "back":
                btn_w, btn_h = int(200 * scale_y), int(38 * scale_y)
                rect = pygame.Rect(area_cx - btn_w // 2, py + panel_h - int(58 * scale_y), btn_w, btn_h)
                self.settings_rects[key] = rect
                pygame.draw.rect(self._screen, Palette.BTN_BG, rect)
                pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (rect.left, rect.top), (rect.right - 1, rect.top), b)
                pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (rect.left, rect.top), (rect.left, rect.bottom - 1), b)
                pygame.draw.line(self._screen, Palette.BTN_SHADOW, (rect.left, rect.bottom - b), (rect.right - 1, rect.bottom - b), b)
                pygame.draw.line(self._screen, Palette.BTN_SHADOW, (rect.right - b, rect.top), (rect.right - b, rect.bottom - 1), b)
                if is_sel:
                    sel_ov = pygame.Surface(rect.size, pygame.SRCALPHA)
                    sel_ov.fill((76, 127, 163, 55))
                    self._screen.blit(sel_ov, rect.topleft)
                pygame.draw.rect(self._screen, Palette.STEEL_BLUE if is_sel else Palette.BTN_BORDER, rect, width=b if is_sel else 1)
                lbl = self._font_sub.render("Kembali [ESC]", True, Palette.NAVY_DARK if is_sel else Palette.BTN_TEXT)
                self._screen.blit(lbl, lbl.get_rect(center=rect.center))
                continue

            rx = area_cx - row_w // 2
            ry = start_y + idx * row_step
            rect = pygame.Rect(rx, ry, row_w, row_h)
            self.settings_rects[key] = rect

            pygame.draw.rect(self._screen, Palette.BTN_BG, rect)
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (rect.left, rect.top), (rect.right - 1, rect.top), b)
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (rect.left, rect.top), (rect.left, rect.bottom - 1), b)
            pygame.draw.line(self._screen, Palette.BTN_SHADOW, (rect.left, rect.bottom - b), (rect.right - 1, rect.bottom - b), b)
            pygame.draw.line(self._screen, Palette.BTN_SHADOW, (rect.right - b, rect.top), (rect.right - b, rect.bottom - 1), b)
            if is_sel:
                sel_ov = pygame.Surface(rect.size, pygame.SRCALPHA)
                sel_ov.fill((76, 127, 163, 55))
                self._screen.blit(sel_ov, rect.topleft)
            pygame.draw.rect(self._screen, Palette.STEEL_BLUE if is_sel else Palette.BTN_BORDER, rect, width=b if is_sel else 1)

            txt_color = Palette.NAVY_DARK if is_sel else Palette.BTN_TEXT
            lbl = self._font_body.render(label_text, True, txt_color)
            self._screen.blit(lbl, lbl.get_rect(midleft=(rect.left + pad_x, rect.centery)))

            # Right-aligned retro OS control per setting type
            if key == "ai_toggle":
                is_on = ai_enabled
                val_text = "AKTIF" if is_on else "NONAKTIF"
                pill_w = int(96 * max(1.0, scale_y))
                pill_h = max(22, row_h - int(16 * scale_y))
                pill_rect = pygame.Rect(rect.right - pad_x - pill_w, rect.centery - pill_h // 2, pill_w, pill_h)
                pill_bg = Palette.WIN_ACCENT if is_on else (178, 192, 204)
                pill_border = Palette.TEAL_OUTLINE if is_on else Palette.BTN_BORDER
                pygame.draw.rect(self._screen, pill_bg, pill_rect)
                pygame.draw.rect(self._screen, pill_border, pill_rect, width=1)
                val_surf = self._font_small.render(val_text, True, Palette.PURE_WHITE if is_on else (72, 90, 108))
                self._screen.blit(val_surf, val_surf.get_rect(center=pill_rect.center))

            elif key == "fullscreen":
                mode_labels = {
                    "windowed": "WINDOWED",
                    "fullscreen": "FULLSCREEN",
                    "borderless": "BORDERLESS",
                }
                val_text = mode_labels.get(display_mode, "WINDOWED")
                is_active = display_mode != "windowed"
                pill_w = int(124 * max(1.0, scale_y))
                pill_h = max(22, row_h - int(16 * scale_y))
                pill_rect = pygame.Rect(rect.right - pad_x - pill_w, rect.centery - pill_h // 2, pill_w, pill_h)
                pill_bg = Palette.WIN_ACCENT if is_active else (178, 192, 204)
                pill_border = Palette.TEAL_OUTLINE if is_active else Palette.BTN_BORDER
                pygame.draw.rect(self._screen, pill_bg, pill_rect)
                pygame.draw.rect(self._screen, pill_border, pill_rect, width=1)
                val_surf = self._font_small.render(val_text, True, Palette.PURE_WHITE if is_active else (72, 90, 108))
                self._screen.blit(val_surf, val_surf.get_rect(center=pill_rect.center))

            elif key == "resolution":
                box_w = int(170 * max(1.0, scale_y))
                box_h = max(24, row_h - int(14 * scale_y))
                box_rect = pygame.Rect(rect.right - pad_x - box_w, rect.centery - box_h // 2, box_w, box_h)
                pygame.draw.rect(self._screen, Palette.SKY_WHITE, box_rect)
                pygame.draw.rect(self._screen, Palette.STEEL_BLUE if res_dropdown_open else Palette.BTN_BORDER, box_rect, width=2 if res_dropdown_open else 1)
                res_surf = self._font_small.render(res_label, True, Palette.BTN_TEXT)
                self._screen.blit(res_surf, res_surf.get_rect(midleft=(box_rect.left + 10, box_rect.centery)))
                arr_surf = self._font_mini.render("^" if res_dropdown_open else "v", True, Palette.STEEL_BLUE)
                self._screen.blit(arr_surf, arr_surf.get_rect(midright=(box_rect.right - 10, box_rect.centery)))

            elif key == "volume":
                pct_surf = self._font_small.render(f"{volume}%", True, Palette.BTN_TEXT)
                pct_rect = pct_surf.get_rect(midright=(rect.right - pad_x, rect.centery))
                self._screen.blit(pct_surf, pct_rect)

                track_w = int(130 * max(1.0, scale_y))
                track_h = 6
                track_x = rect.right - pad_x - int(48 * max(1.0, scale_y)) - track_w
                track_y = rect.centery - track_h // 2
                self.volume_slider_rect = pygame.Rect(track_x, rect.top + 6, track_w, rect.height - 12)

                pygame.draw.rect(self._screen, (156, 174, 190), (track_x, track_y, track_w, track_h))
                pygame.draw.rect(self._screen, Palette.BTN_BORDER, (track_x, track_y, track_w, track_h), width=1)
                fill_w = int(track_w * max(0.0, min(1.0, volume / 100.0)))
                if fill_w > 0:
                    pygame.draw.rect(self._screen, Palette.STEEL_BLUE, (track_x, track_y, fill_w, track_h))
                knob_x = track_x + fill_w
                pygame.draw.circle(self._screen, Palette.BTN_ACTIVE_BG, (knob_x, rect.centery), max(6, int(7 * scale_y)))
                pygame.draw.circle(self._screen, Palette.STEEL_LIGHT, (knob_x, rect.centery), max(6, int(7 * scale_y)), width=1)

        # Draw resolution dropdown overlay aligned right under the resolution box
        if res_dropdown_open and res_options and "resolution" in self.settings_rects:
            anchor = self.settings_rects["resolution"]
            item_h = max(30, int(34 * scale_y))
            drop_w = int(170 * max(1.0, scale_y))
            drop_x = anchor.right - pad_x - drop_w
            drop_y = anchor.bottom + 2
            drop_h = len(res_options) * item_h

            pygame.draw.rect(self._screen, Palette.BTN_DROP_SHADOW, (drop_x + 3, drop_y + 3, drop_w, drop_h))
            pygame.draw.rect(self._screen, Palette.PANEL_BODY, (drop_x, drop_y, drop_w, drop_h))
            for idx, (rw, rh) in enumerate(res_options):
                ir = pygame.Rect(drop_x, drop_y + idx * item_h, drop_w, item_h)
                self.resolution_dropdown_rects[idx] = ir
                is_cur = (rw, rh) == resolution
                is_hov = idx == res_hovered_idx
                if is_hov or is_cur:
                    sel_ov = pygame.Surface(ir.size, pygame.SRCALPHA)
                    sel_ov.fill((76, 127, 163, 75 if is_hov else 45))
                    self._screen.blit(sel_ov, ir.topleft)
                txt_col = Palette.NAVY_DARK if (is_hov or is_cur) else Palette.BTN_TEXT
                prefix = "* " if is_cur else "  "
                item_lbl = self._font_small.render(f"{prefix}{rw} x {rh}", True, txt_col)
                self._screen.blit(item_lbl, item_lbl.get_rect(midleft=(ir.left + 10, ir.centery)))
            pygame.draw.rect(self._screen, Palette.STEEL_BLUE, (drop_x, drop_y, drop_w, drop_h), width=2)

    def draw_about(
        self,
        ai_model: str,
        menu_selected_index: int = 3,
        has_played: bool = False,
    ) -> None:
        """Renders the About & How to Play screen inside a retro white OS window."""
        w, h = self._screen.get_width(), self._screen.get_height()
        scale_y = h / 720.0
        self._draw_background(dim_alpha=0)
        self._draw_right_menu(menu_selected_index, has_played)
        self._draw_dim_overlay(155)

        area_cx = int(w * 0.38)
        panel_w = min(int(w * 0.70), int(680 * max(1.0, scale_y)))
        panel_h = min(int(h * 0.80), int(500 * max(1.0, scale_y)))
        px, py = area_cx - panel_w // 2, (h - panel_h) // 2

        if self._raw_about_win is not None:
            if self._about_win_size != (panel_w, panel_h):
                self._about_win_scaled = pygame.transform.scale(self._raw_about_win, (panel_w, panel_h))
                self._about_win_size = (panel_w, panel_h)
            self._screen.blit(self._about_win_scaled, (px, py))
        else:
            pygame.draw.rect(self._screen, Palette.PANEL_BODY, (px, py, panel_w, panel_h))
            pygame.draw.rect(self._screen, Palette.STEEL_LIGHT, (px, py, panel_w, int(panel_h * 0.125)))
            pygame.draw.rect(self._screen, Palette.BTN_BORDER, (px, py, panel_w, panel_h), width=2)

        titlebar_h = int(panel_h * 0.125)
        self.about_close_rect = pygame.Rect(px + panel_w - int(44 * scale_y), py, int(44 * scale_y), titlebar_h)
        bar_lbl = self._font_mini.render("ABOUT.EXE  -  TENTANG GAME", True, (242, 248, 252))
        self._screen.blit(bar_lbl, bar_lbl.get_rect(midleft=(px + int(16 * scale_y), py + titlebar_h // 2)))

        # Intro banner box
        pad_x = int(28 * scale_y)
        box_w = panel_w - 2 * pad_x
        cur_y = py + titlebar_h + int(16 * scale_y)

        sections = [
            (
                "The Last Code Submissions",
                [
                    "2D Forward Perspective Runner bertema kampus (Python & Pygame).",
                    "Capai Ruang Dosen sebelum waktu deadline habis!",
                ],
            ),
            (
                "Kontrol & Gameplay",
                [
                    "[A / < ] & [D / > ] : Pindah jalur   |   [P] : Pause   |   [1-4] : Jawab Kuis",
                    "Mahasiswa : Kuis Dasar (+8s deadline & +100 skor jika benar)",
                    "Dosen     : Kuis Lanjutan (+150 skor jika benar)",
                    "Penalti   : Jawaban salah atau waktu habis = Game Over!",
                    "Orb Hijau / Merah : SpeedBoost & SlowDown sementara (+25 skor)",
                ],
            ),
            (
                "Teknologi & Pengaturan",
                [
                    "PBO: Encapsulation, Inheritance, Polymorphism, & Abstraction (ABC)",
                    f"AI Quiz Engine : Ollama ({ai_model}) + Offline Fallback",
                    "Mode Layar : Windowed, Fullscreen, & Borderless (SETTINGS.EXE)",
                ],
            ),
        ]

        b = max(1, int(scale_y))
        for heading, items in sections:
            sec_h = int((32 + len(items) * 21) * scale_y)
            sec_rect = pygame.Rect(px + pad_x, cur_y, box_w, sec_h)
            pygame.draw.rect(self._screen, Palette.BTN_BG, sec_rect)
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (sec_rect.left, sec_rect.top), (sec_rect.right - 1, sec_rect.top), b)
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (sec_rect.left, sec_rect.top), (sec_rect.left, sec_rect.bottom - 1), b)
            pygame.draw.rect(self._screen, Palette.BTN_BORDER, sec_rect, width=1)

            h_surf = self._font_sub.render(heading, True, Palette.COBALT_BLUE)
            self._screen.blit(h_surf, (sec_rect.left + int(14 * scale_y), sec_rect.top + int(7 * scale_y)))

            iy = sec_rect.top + int(31 * scale_y)
            for item in items:
                i_surf = self._font_small.render(item, True, Palette.BTN_TEXT)
                self._screen.blit(i_surf, (sec_rect.left + int(16 * scale_y), iy))
                iy += int(20 * scale_y)

            cur_y += sec_h + int(10 * scale_y)

        # Centered Back button (consistent with LEVEL.EXE & SETTINGS.EXE)
        btn_w, btn_h = int(200 * scale_y), int(38 * scale_y)
        self.back_rect = pygame.Rect(area_cx - btn_w // 2, py + panel_h - int(52 * scale_y), btn_w, btn_h)
        is_back_hover = self.back_rect.collidepoint(pygame.mouse.get_pos())
        self._draw_pixel_button(self.back_rect, "Kembali [ESC]", is_selected=is_back_hover, scale=scale_y)
