"""
HUD View for Campus Corridor Runner.
Displays:
- Deadline Countdown Timer
- Progress Bar to Ruang Dosen (0 - 100%)
- Player Score
- Speed Buff/Debuff active status
- AI Service connectivity badge
"""

import pygame
from ..models.player import Player
from ..palette import Palette, load_pixel_font


class HUDView:
    """
    Renders top dashboard and status gauges for the runner.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_title = load_pixel_font(15, bold=True)
        self._font_stats = load_pixel_font(13)
        self._font_hint = load_pixel_font(12)
        self._font_bonus = load_pixel_font(18, bold=True)
        self._bonus_timer: float = 0.0
        self._bonus_duration: float = 1.4
        self._bonus_amount: float = 0.0

    def trigger_deadline_bonus(self, seconds: float) -> None:
        """Starts the floating +Xs deadline bonus animation."""
        self._bonus_amount = seconds
        self._bonus_timer = self._bonus_duration

    def update(self, dt: float) -> None:
        if self._bonus_timer > 0.0:
            self._bonus_timer = max(0.0, self._bonus_timer - dt)

    def draw_hud(
        self,
        player: Player,
        remaining_time: float,
        progress: float,
        ai_online: bool,
        ai_model: str,
        fps: float,
        level: int = 1,
        max_level: int = 10,
    ) -> None:
        """Draws top status dashboard and progress bar."""
        screen_w = self._screen.get_width()

        # Top Bar Background (retro OS navy-teal bar matching Palette)
        top_bar = pygame.Surface((screen_w, 72), pygame.SRCALPHA)
        top_bar.fill((*Palette.NAVY_DARK, 236))
        self._screen.blit(top_bar, (0, 0))
        pygame.draw.rect(self._screen, Palette.STEEL_BLUE, (0, 0, screen_w, 3))
        pygame.draw.line(self._screen, Palette.STEEL_LIGHT, (0, 71), (screen_w, 71), 2)

        # 1. Deadline Countdown Timer (+ glow pulse when bonus active)
        time_color = Palette.WIN_TEXT if remaining_time > 20 else (Palette.GOLD_ACCENT if remaining_time > 10 else Palette.LOSE_TEXT)
        timer_text = f"DEADLINE: {remaining_time:.1f}s"
        if self._bonus_timer > 0.0:
            pulse_a = int(140 * min(1.0, self._bonus_timer / 0.6))
            glow = pygame.Surface((188, 28), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*Palette.WIN_ACCENT, pulse_a), (0, 0, 188, 28), border_radius=4)
            self._screen.blit(glow, (14, 8))
            time_color = Palette.WIN_TEXT
        timer_surf = self._font_title.render(timer_text, True, time_color)
        self._screen.blit(timer_surf, (20, 12))

        if self._bonus_timer > 0.0:
            prog = 1.0 - (self._bonus_timer / self._bonus_duration)
            fade = int(255 * min(1.0, self._bonus_timer / 0.45))
            float_y = int(42 - prog * 28)
            bonus_surf = self._font_bonus.render(f"+{self._bonus_amount:.0f}s!", True, Palette.WIN_TEXT)
            bonus_surf.set_alpha(fade)
            self._screen.blit(bonus_surf, (196, float_y))

        # 2. Player Score
        score_text = f"SKOR: {player.get_score()}"
        score_surf = self._font_title.render(score_text, True, Palette.CREAM_GOLD)
        self._screen.blit(score_surf, (20, 41))

        # 3. Progress to Ruang Dosen (Bar & Percentage)
        bar_w = min(340, max(200, screen_w // 3))
        bar_h = 16
        bar_x = (screen_w - bar_w) // 2
        bar_y = 39

        # Stage/Level badge + Label above progress bar
        stage_surf = self._font_hint.render(f"STAGE {level}/{max_level}", True, Palette.CREAM_GOLD)
        badge_w = stage_surf.get_width() + 14
        badge_h = 20
        prog_text = f"MENUJU RUANG DOSEN: {int(progress)}%"
        prog_surf = self._font_title.render(prog_text, True, Palette.SKY_WHITE)
        gap = 10
        total_top_w = badge_w + gap + prog_surf.get_width()
        top_x = (screen_w - total_top_w) // 2
        badge_rect = pygame.Rect(top_x, 10, badge_w, badge_h)
        pygame.draw.rect(self._screen, Palette.DEEP_NIGHT, badge_rect)
        pygame.draw.rect(self._screen, Palette.STEEL_LIGHT, badge_rect, width=1)
        self._screen.blit(stage_surf, stage_surf.get_rect(center=badge_rect.center))
        self._screen.blit(prog_surf, (badge_rect.right + gap, 12))

        # Progress bar container (crisp pixel bevel)
        pygame.draw.rect(self._screen, Palette.DEEP_NIGHT, (bar_x, bar_y, bar_w, bar_h))
        progress_fill = max(0.0, min(1.0, progress / 100.0))
        fill_w = int(bar_w * progress_fill)
        if fill_w > 0:
            pygame.draw.rect(self._screen, Palette.STEEL_BLUE, (bar_x, bar_y, fill_w, bar_h))
            pygame.draw.rect(self._screen, Palette.STEEL_LIGHT, (bar_x, bar_y, fill_w, 4))
            if fill_w >= 4:
                pygame.draw.rect(self._screen, Palette.CREAM_GOLD, (bar_x + fill_w - 3, bar_y, 3, bar_h))
        pygame.draw.rect(self._screen, Palette.STEEL_LIGHT, (bar_x, bar_y, bar_w, bar_h), width=1)

        # 4. Status Effect (SpeedBoost / SlowDown)
        if player.has_speed_effect:
            eff_bg = Palette.TEAL_DARK if player.is_buff else (64, 24, 30)
            eff_border = Palette.WIN_ACCENT if player.is_buff else Palette.LOSE_ACCENT
            eff_color = Palette.WIN_TEXT if player.is_buff else Palette.LOSE_TEXT
            eff_label = "SPEED UP!" if player.is_buff else "SLOW DOWN!"
            eff_surf = self._font_hint.render(eff_label, True, eff_color)
            pill = pygame.Rect(bar_x + bar_w + 16, 37, eff_surf.get_width() + 16, 22)
            pygame.draw.rect(self._screen, eff_bg, pill)
            pygame.draw.rect(self._screen, eff_border, pill, width=1)
            self._screen.blit(eff_surf, eff_surf.get_rect(center=pill.center))

        # 5. AI Service Status Badge
        ai_color = Palette.WIN_TEXT if ai_online else Palette.WARM_GOLD
        ai_status_str = f"AI [{ai_model}]: {'ON' if ai_online else 'STANDBY'}"
        ai_surf = self._font_stats.render(ai_status_str, True, ai_color)
        ai_x = screen_w - ai_surf.get_width() - 20
        self._screen.blit(ai_surf, (ai_x, 12))

        # FPS counter
        fps_surf = self._font_hint.render(f"FPS: {int(fps)}", True, Palette.STEEL_GREY)
        self._screen.blit(fps_surf, (screen_w - fps_surf.get_width() - 20, 42))
