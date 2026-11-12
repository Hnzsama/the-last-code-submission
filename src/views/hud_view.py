"""
HUD (Heads-Up Display) View.
Renders player info, controls hint, and AI service health status banner.
"""

import pygame
from ..models.player import Player
from ..config import (
    COLOR_WHITE,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_ALERT,
    COLOR_TEXT_MUTED,
    WINDOW_TITLE,
)


class HUDView:
    """
    Renders status overlays, banners, and control hints.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_title = pygame.font.SysFont("sans-serif", 16, bold=True)
        self._font_stats = pygame.font.SysFont("sans-serif", 13)

    def draw_hud(
        self,
        player: Player,
        fps: float,
        ai_online: bool,
        ai_model: str,
        interaction_prompt: str | None = None,
    ) -> None:
        """Draws top stats header and action prompts."""
        # Top banner background bar
        top_bar = pygame.Surface((self._screen.get_width(), 36), pygame.SRCALPHA)
        top_bar.fill((18, 20, 30, 210))
        self._screen.blit(top_bar, (0, 0))

        # 1. Game Title
        title_surf = self._font_title.render(f"🎮 {WINDOW_TITLE}", True, COLOR_PRIMARY)
        self._screen.blit(title_surf, (15, 8))

        # 2. Player info (Position & Health)
        player_info = f"Hero Pos: ({int(player.x)}, {int(player.y)}) | HP: {player.health}/{player.max_health} | FPS: {int(fps)}"
        stats_surf = self._font_stats.render(player_info, True, COLOR_WHITE)
        self._screen.blit(stats_surf, (320, 10))

        # 3. AI Service status badge (Ollama / Model)
        status_color = COLOR_SUCCESS if ai_online else COLOR_ALERT
        status_symbol = "●" if ai_online else "○"
        status_text = f"AI [{ai_model}]: {status_symbol} {'Online' if ai_online else 'Standby'}"
        ai_surf = self._font_stats.render(status_text, True, status_color)
        ai_x = self._screen.get_width() - ai_surf.get_width() - 15
        self._screen.blit(ai_surf, (ai_x, 10))

        # 4. Interaction Prompt tooltip (if player is near an NPC)
        if interaction_prompt:
            prompt_surf = self._font_title.render(f"👉 {interaction_prompt}", True, (255, 230, 100))
            box_w = prompt_surf.get_width() + 24
            box_h = 32
            box_x = (self._screen.get_width() - box_w) // 2
            box_y = 50

            bg_rect = pygame.Rect(box_x, box_y, box_w, box_h)
            pygame.draw.rect(self._screen, (24, 28, 44), bg_rect, border_radius=6)
            pygame.draw.rect(self._screen, (255, 215, 0), bg_rect, width=2, border_radius=6)
            self._screen.blit(prompt_surf, (box_x + 12, box_y + 6))
