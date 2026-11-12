"""
DialogueView renders the conversation panel and AI dialogue text.
"""

import math
import pygame
from ..models.npc import NPC
from ..config import (
    COLOR_WHITE,
    COLOR_PRIMARY,
    COLOR_ACCENT,
    COLOR_BORDER,
    COLOR_TEXT,
    COLOR_TEXT_MUTED,
    COLOR_ALERT,
)


class DialogueView:
    """
    Renders the bottom overlay panel for NPC conversations and AI status.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_title = pygame.font.SysFont("sans-serif", 18, bold=True)
        self._font_body = pygame.font.SysFont("sans-serif", 15)
        self._font_hint = pygame.font.SysFont("sans-serif", 13)
        self._pulse_time = 0.0

    def draw_dialogue_box(
        self,
        npc: NPC,
        is_ai_loading: bool,
        last_error: str | None = None,
        custom_input_text: str = "",
        is_typing: bool = False,
    ) -> None:
        """Draws the conversation UI panel at the bottom of the screen."""
        self._pulse_time += 0.05
        screen_w = self._screen.get_width()
        screen_h = self._screen.get_height()

        box_width = min(880, screen_w - 60)
        box_height = 200
        box_x = (screen_w - box_width) // 2
        box_y = screen_h - box_height - 24

        # Background semi-transparent surface
        panel_surf = pygame.Surface((box_width, box_height), pygame.SRCALPHA)
        panel_surf.fill((20, 22, 34, 235))
        self._screen.blit(panel_surf, (box_x, box_y))

        # Border
        border_rect = pygame.Rect(box_x, box_y, box_width, box_height)
        pygame.draw.rect(self._screen, COLOR_BORDER, border_rect, width=2, border_radius=8)

        # Speaker Header Tag
        tag_width = 240
        tag_height = 32
        tag_rect = pygame.Rect(box_x + 20, box_y - 16, tag_width, tag_height)
        pygame.draw.rect(self._screen, (35, 40, 60), tag_rect, border_radius=6)
        pygame.draw.rect(self._screen, COLOR_PRIMARY, tag_rect, width=2, border_radius=6)

        title_text = f"{npc.name}  ({npc.role})"
        title_surf = self._font_title.render(title_text, True, COLOR_PRIMARY)
        self._screen.blit(title_surf, (box_x + 30, box_y - 10))

        # Dialogue content area
        content_x = box_x + 25
        content_y = box_y + 30
        max_content_w = box_width - 50

        if is_ai_loading:
            # Pulsing "Thinking..." text
            dots = "." * (int(self._pulse_time * 2) % 4)
            pulse_alpha = int(180 + 75 * math.sin(self._pulse_time * 4))
            loading_color = (pulse_alpha, pulse_alpha, 255)
            thinking_surf = self._font_body.render(
                f"[Qwen AI is thinking{dots}] Generating in-character dialogue...",
                True,
                loading_color,
            )
            self._screen.blit(thinking_surf, (content_x, content_y + 15))
        else:
            # Render dialogue lines with word wrap
            text = npc.current_dialogue
            lines = self._wrap_text(text, self._font_body, max_content_w)
            for i, line in enumerate(lines[:4]):  # Max 4 lines
                line_surf = self._font_body.render(line, True, COLOR_TEXT)
                self._screen.blit(line_surf, (content_x, content_y + (i * 22)))

            if last_error:
                err_surf = self._font_hint.render(f"Notice: {last_error}", True, COLOR_ALERT)
                self._screen.blit(err_surf, (content_x, content_y + 90))

        # Bottom Input / Option Bar
        input_bar_y = box_y + box_height - 50
        pygame.draw.line(
            self._screen,
            COLOR_BORDER,
            (box_x + 20, input_bar_y),
            (box_x + box_width - 20, input_bar_y),
            1,
        )

        if is_typing:
            cursor = "|" if int(self._pulse_time * 3) % 2 == 0 else ""
            input_prompt = f"Ask AI: {custom_input_text}{cursor}"
            input_surf = self._font_body.render(input_prompt, True, COLOR_ACCENT)
            self._screen.blit(input_surf, (content_x, input_bar_y + 10))

            hint_surf = self._font_hint.render("[ENTER] Send   [ESC] Cancel input", True, COLOR_TEXT_MUTED)
            self._screen.blit(hint_surf, (box_x + box_width - 240, input_bar_y + 12))
        else:
            # Preset question hints
            options_text = (
                "[1] Who are you?   [2] Give quest   [3] Tell lore   [T] Type custom question   [ESC] Close"
            )
            options_surf = self._font_hint.render(options_text, True, COLOR_TEXT_MUTED)
            self._screen.blit(options_surf, (content_x, input_bar_y + 14))

    def _wrap_text(self, text: str, font: pygame.font.Font, max_width: int) -> list[str]:
        """Utility to split text into wrapped lines fitting within max_width."""
        words = text.split(" ")
        lines = []
        current_line = []

        for word in words:
            test_line = " ".join(current_line + [word])
            if font.size(test_line)[0] <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]

        if current_line:
            lines.append(" ".join(current_line))

        return lines
