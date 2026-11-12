"""
QuizView renders the quiz challenge modal when colliding with an NPC.
Displays question text, code snippets (for ngoding questions), options, and timer bar.
"""

import pygame
from ..models.quiz import Question, QuestionType


class QuizView:
    """
    Renders the modal quiz interface over the game screen.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_header = pygame.font.SysFont("sans-serif", 20, bold=True)
        self._font_body = pygame.font.SysFont("sans-serif", 16)
        self._font_code = pygame.font.SysFont("monospace", 14)
        self._font_hint = pygame.font.SysFont("sans-serif", 13)

    def draw_quiz_modal(
        self,
        question: Question,
        quiz_timer: float,
        quiz_duration: float,
        interact_source_name: str = "Dosen / Mahasiswa",
    ) -> None:
        """Draws the modal card with question, code snippet, options, and countdown timer."""
        screen_w = self._screen.get_width()
        screen_h = self._screen.get_height()

        # Dim background overlay
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((10, 12, 20, 210))
        self._screen.blit(overlay, (0, 0))

        # Modal Dimensions
        modal_w = 860
        modal_h = 580
        mx = (screen_w - modal_w) // 2
        my = (screen_h - modal_h) // 2

        # Card Background
        card_rect = pygame.Rect(mx, my, modal_w, modal_h)
        pygame.draw.rect(self._screen, (24, 28, 44), card_rect, border_radius=12)
        pygame.draw.rect(self._screen, (90, 110, 160), card_rect, width=2, border_radius=12)

        # 1. Header Banner
        banner_rect = pygame.Rect(mx, my, modal_w, 54)
        pygame.draw.rect(self._screen, (34, 40, 64), banner_rect, border_top_left_radius=12, border_top_right_radius=12)

        category_tag = "🎓 KUIS INFORMATIKA"
        type_str = {
            QuestionType.PILIHAN_GANDA: "PILIHAN GANDA",
            QuestionType.PEMAHAMAN: "PEMAHAMAN KONSEP",
            QuestionType.NGODING: "LITERALLY NGODING",
        }.get(question.question_type, "KUIS")

        header_text = f"{category_tag}  •  Tipe: [{type_str}]  •  Dari: {interact_source_name}"
        header_surf = self._font_header.render(header_text, True, (255, 215, 0))
        self._screen.blit(header_surf, (mx + 20, my + 15))

        # AI Badge Indicator
        if question.is_ai_generated:
            badge_text = "🤖 AI LIVE (qwen3:4b)"
            badge_bg = (16, 80, 50)
            badge_border = (60, 220, 140)
            badge_color = (120, 255, 180)
        else:
            badge_text = "💾 OFFLINE FALLBACK"
            badge_bg = (60, 40, 20)
            badge_border = (200, 140, 60)
            badge_color = (255, 200, 100)

        badge_surf = self._font_hint.render(badge_text, True, badge_color)
        badge_w = badge_surf.get_width() + 16
        badge_h = 24
        badge_rect = pygame.Rect(mx + modal_w - badge_w - 20, my + 15, badge_w, badge_h)
        pygame.draw.rect(self._screen, badge_bg, badge_rect, border_radius=5)
        pygame.draw.rect(self._screen, badge_border, badge_rect, width=1, border_radius=5)
        self._screen.blit(badge_surf, (badge_rect.x + 8, badge_rect.y + 4))

        # 2. Quiz Timer Countdown Bar
        timer_ratio = max(0.0, min(1.0, quiz_timer / max(1.0, quiz_duration)))
        bar_w = modal_w - 40
        bar_h = 10
        bar_x = mx + 20
        bar_y = my + 64

        # Background timer bar
        pygame.draw.rect(self._screen, (40, 45, 65), (bar_x, bar_y, bar_w, bar_h), border_radius=4)

        # Foreground color (Green -> Yellow -> Red)
        if timer_ratio > 0.5:
            timer_color = (80, 230, 120)
        elif timer_ratio > 0.25:
            timer_color = (255, 200, 60)
        else:
            timer_color = (255, 80, 80)

        pygame.draw.rect(self._screen, timer_color, (bar_x, bar_y, int(bar_w * timer_ratio), bar_h), border_radius=4)

        time_text = f"⏳ Sisa Waktu Kuis: {quiz_timer:.1f} detik"
        time_surf = self._font_hint.render(time_text, True, timer_color)
        self._screen.blit(time_surf, (bar_x + bar_w - time_surf.get_width(), bar_y + 14))

        # 3. Question Text (Wrapped)
        cur_y = my + 96
        q_lines = self._wrap_text(question.question_text, self._font_body, modal_w - 50)
        for line in q_lines:
            q_surf = self._font_body.render(line, True, (245, 245, 250))
            self._screen.blit(q_surf, (mx + 25, cur_y))
            cur_y += 24

        cur_y += 8

        # 4. Code Snippet Box (If type is NGODING or has code)
        if question.code_snippet:
            code_lines = question.code_snippet.strip().split("\n")
            code_box_h = min(150, max(60, len(code_lines) * 20 + 20))
            code_rect = pygame.Rect(mx + 25, cur_y, modal_w - 50, code_box_h)

            pygame.draw.rect(self._screen, (14, 16, 24), code_rect, border_radius=6)
            pygame.draw.rect(self._screen, (70, 80, 115), code_rect, width=1, border_radius=6)

            for i, c_line in enumerate(code_lines[:6]):
                c_surf = self._font_code.render(c_line, True, (120, 220, 160))
                self._screen.blit(c_surf, (mx + 38, cur_y + 10 + i * 20))

            cur_y += code_box_h + 16
        else:
            cur_y += 10

        # 5. Options (1 to 4)
        option_letters = ["1", "2", "3", "4"]
        opt_box_w = modal_w - 50
        opt_box_h = 42

        for i, opt_text in enumerate(question.options[:4]):
            opt_y = cur_y + (i * (opt_box_h + 10))
            opt_rect = pygame.Rect(mx + 25, opt_y, opt_box_w, opt_box_h)

            # Option container
            pygame.draw.rect(self._screen, (32, 38, 58), opt_rect, border_radius=6)
            pygame.draw.rect(self._screen, (65, 75, 110), opt_rect, width=1, border_radius=6)

            # Key Badge: [1], [2], [3], [4]
            badge_rect = pygame.Rect(mx + 35, opt_y + 7, 28, 28)
            pygame.draw.rect(self._screen, (100, 140, 240), badge_rect, border_radius=4)
            badge_surf = self._font_header.render(option_letters[i], True, (255, 255, 255))
            self._screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

            # Option text
            opt_surf = self._font_body.render(opt_text, True, (230, 235, 245))
            self._screen.blit(opt_surf, (mx + 75, opt_y + 11))

        # Bottom Instructions
        footer_text = "💡 Tekan angka [ 1 ], [ 2 ], [ 3 ], atau [ 4 ] pada keyboard untuk menjawab!"
        footer_surf = self._font_hint.render(footer_text, True, (160, 175, 205))
        self._screen.blit(footer_surf, footer_surf.get_rect(center=(screen_w // 2, my + modal_h - 20)))

    def _wrap_text(self, text: str, font: pygame.font.Font, max_width: int) -> list[str]:
        words = text.split(" ")
        lines = []
        current = []
        for w in words:
            test = " ".join(current + [w])
            if font.size(test)[0] <= max_width:
                current.append(w)
            else:
                if current:
                    lines.append(" ".join(current))
                current = [w]
        if current:
            lines.append(" ".join(current))
        return lines

