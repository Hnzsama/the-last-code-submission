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
from ..palette import Palette


class HUDView:
    """
    Renders top dashboard and status gauges for the runner.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_title = pygame.font.SysFont("segoeui,tahoma,arial", 15, bold=True)
        self._font_stats = pygame.font.SysFont("segoeui,tahoma,arial", 14)
        self._font_hint = pygame.font.SysFont("segoeui,tahoma,arial", 12)
        self._font_bonus = pygame.font.SysFont("segoeui,tahoma,arial", 18, bold=True)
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
    ) -> None:
        """Draws top status dashboard and progress bar."""
        screen_w = self._screen.get_width()

        # Top Bar Background
        top_bar = pygame.Surface((screen_w, 72), pygame.SRCALPHA)
        top_bar.fill((16, 20, 32, 230))
        self._screen.blit(top_bar, (0, 0))
        pygame.draw.line(self._screen, (50, 60, 90), (0, 72), (screen_w, 72), 2)

        # 1. Deadline Countdown Timer (+ glow pulse when bonus active)
        time_color = (100, 240, 140) if remaining_time > 20 else ((255, 200, 50) if remaining_time > 10 else (255, 80, 80))
        timer_text = f"DEADLINE: {remaining_time:.1f}s"
        if self._bonus_timer > 0.0:
            pulse_a = int(140 * min(1.0, self._bonus_timer / 0.6))
            glow = pygame.Surface((188, 28), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*Palette.WIN_ACCENT, pulse_a), (0, 0, 188, 28), border_radius=6)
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
        score_text = f"⭐ SKOR: {player.get_score()}"
        score_surf = self._font_title.render(score_text, True, (255, 220, 80))
        self._screen.blit(score_surf, (20, 40))

        # 3. Progress to Ruang Dosen (Bar & Percentage)
        bar_w = 340
        bar_h = 16
        bar_x = (screen_w - bar_w) // 2
        bar_y = 38

        # Label above progress bar
        prog_text = f"🏃 MENUJU RUANG DOSEN: {int(progress)}%"
        prog_surf = self._font_title.render(prog_text, True, (240, 240, 255))
        self._screen.blit(prog_surf, (bar_x, 14))

        # Progress bar container
        pygame.draw.rect(self._screen, (32, 38, 56), (bar_x, bar_y, bar_w, bar_h), border_radius=8)
        progress_fill = max(0.0, min(1.0, progress / 100.0))
        pygame.draw.rect(
            self._screen,
            (100, 180, 255),
            (bar_x, bar_y, int(bar_w * progress_fill), bar_h),
            border_radius=8,
        )
        pygame.draw.rect(self._screen, (100, 140, 210), (bar_x, bar_y, bar_w, bar_h), width=1, border_radius=8)

        # 4. Status Effect (SpeedBoost / SlowDown)
        if player.has_speed_effect:
            eff_color = (80, 240, 120) if player.is_buff else (255, 90, 90)
            eff_label = "⚡ SPEED BOOST" if player.is_buff else "🐢 SLOW DOWN"
            eff_surf = self._font_title.render(eff_label, True, eff_color)
            self._screen.blit(eff_surf, (bar_x + bar_w + 25, 40))

        # 5. AI Service Status Badge
        ai_color = (90, 230, 150) if ai_online else (240, 140, 90)
        ai_symbol = "●" if ai_online else "○"
        ai_status_str = f"🧠 AI [{ai_model}]: {ai_symbol} {'Active' if ai_online else 'Standby'}"
        ai_surf = self._font_stats.render(ai_status_str, True, ai_color)
        ai_x = screen_w - ai_surf.get_width() - 20
        self._screen.blit(ai_surf, (ai_x, 14))

        # FPS counter
        fps_surf = self._font_hint.render(f"FPS: {int(fps)}", True, (130, 140, 170))
        self._screen.blit(fps_surf, (ai_x, 42))
