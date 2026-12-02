"""
QuizView renders the quiz challenge modal when colliding with an NPC.
Displays question text, code snippets (for ngoding questions), options, and timer bar.
"""

import pygame
from ..models.quiz import Question, QuestionType
from ..palette import Palette


class QuizView:
    """
    Renders the modal quiz interface over the game screen.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_header = pygame.font.SysFont("segoeui,tahoma,arial", 18, bold=True)
        self._font_body = pygame.font.SysFont("segoeui,tahoma,arial", 16)
        self._font_code = pygame.font.SysFont("consolas,couriernew,arial", 14)
        self._font_hint = pygame.font.SysFont("segoeui,tahoma,arial", 13)
        self.option_rects: list[pygame.Rect] = []

    def draw_quiz_modal(
        self,
        question: Question,
        quiz_timer: float,
        quiz_duration: float,
        interact_source_name: str = "Dosen / Mahasiswa",
        hovered_index: int = -1,
        remaining_time: float | None = None,
    ) -> None:
        """Draws the modal card with question, code snippet, options, and countdown timer."""
        screen_w = self._screen.get_width()
        screen_h = self._screen.get_height()

        # Dim background overlay
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((9, 32, 42, 205))
        self._screen.blit(overlay, (0, 0))

        # Modal Dimensions
        modal_w = min(860, screen_w - 48)
        modal_h = min(580, screen_h - 48)
        mx = (screen_w - modal_w) // 2
        my = (screen_h - modal_h) // 2

        # Retro OS Window Card + Shadow
        pygame.draw.rect(self._screen, Palette.TEAL_OUTLINE, (mx + 6, my + 6, modal_w, modal_h))
        card_rect = pygame.Rect(mx, my, modal_w, modal_h)
        pygame.draw.rect(self._screen, Palette.NAVY_DARK, card_rect)
        pygame.draw.rect(self._screen, Palette.STEEL_LIGHT, card_rect, width=2)

        # 1. Header Banner (OS Titlebar)
        banner_rect = pygame.Rect(mx + 2, my + 2, modal_w - 4, 48)
        pygame.draw.rect(self._screen, Palette.STEEL_BLUE, banner_rect)

        type_str = {
            QuestionType.PILIHAN_GANDA: "PILIHAN GANDA",
            QuestionType.PEMAHAMAN: "PEMAHAMAN KONSEP",
            QuestionType.NGODING: "LITERALLY NGODING",
        }.get(question.question_type, "KUIS")

        header_text = f"QUIZ.EXE  |  {type_str}  |  Dari: {interact_source_name}"
        header_surf = self._font_header.render(header_text, True, Palette.PURE_WHITE)
        self._screen.blit(header_surf, header_surf.get_rect(midleft=(mx + 18, my + 26)))

        # AI Badge Indicator
        if question.is_ai_generated:
            badge_text = "AI LIVE (qwen3:4b)"
            badge_bg = Palette.TEAL_DARK
            badge_border = Palette.WIN_ACCENT
            badge_color = Palette.WIN_TEXT
        else:
            badge_text = "OFFLINE FALLBACK"
            badge_bg = Palette.SLATE_DARK
            badge_border = Palette.WARM_GOLD
            badge_color = Palette.CREAM_GOLD

        badge_surf = self._font_hint.render(badge_text, True, badge_color)
        badge_w = badge_surf.get_width() + 16
        badge_h = 24
        badge_rect = pygame.Rect(mx + modal_w - badge_w - 16, my + 14, badge_w, badge_h)
        pygame.draw.rect(self._screen, badge_bg, badge_rect)
        pygame.draw.rect(self._screen, badge_border, badge_rect, width=1)
        self._screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

        # 2. Quiz Timer Countdown Bar
        timer_ratio = max(0.0, min(1.0, quiz_timer / max(1.0, quiz_duration)))
        bar_w = modal_w - 40
        bar_h = 10
        bar_x = mx + 20
        bar_y = my + 62

        # Background timer bar
        pygame.draw.rect(self._screen, Palette.TEAL_DARK, (bar_x, bar_y, bar_w, bar_h))
        pygame.draw.rect(self._screen, Palette.SLATE_FRAME, (bar_x, bar_y, bar_w, bar_h), width=1)

        # Foreground color (Win emerald -> Warm gold -> Lose crimson)
        if timer_ratio > 0.5:
            timer_color = Palette.WIN_ACCENT
        elif timer_ratio > 0.25:
            timer_color = Palette.GOLD_ACCENT
        else:
            timer_color = Palette.LOSE_ACCENT

        pygame.draw.rect(self._screen, timer_color, (bar_x, bar_y, int(bar_w * timer_ratio), bar_h))

        if remaining_time is not None:
            dl_color = Palette.CREAM_GOLD if remaining_time > 10.0 else Palette.LOSE_TEXT
            dl_surf = self._font_hint.render(f"Deadline Game: {remaining_time:.1f}s", True, dl_color)
            self._screen.blit(dl_surf, (bar_x, bar_y + 14))

        time_text = f"Sisa Waktu Kuis: {quiz_timer:.1f} detik"
        time_surf = self._font_hint.render(time_text, True, Palette.CREAM_GOLD if timer_ratio > 0.25 else Palette.LOSE_TEXT)
        self._screen.blit(time_surf, (bar_x + bar_w - time_surf.get_width(), bar_y + 14))

        # 3. Question Text (Wrapped)
        cur_y = my + 96
        q_lines = self._wrap_text(question.question_text, self._font_body, modal_w - 50)
        for line in q_lines:
            q_surf = self._font_body.render(line, True, Palette.SKY_WHITE)
            self._screen.blit(q_surf, (mx + 25, cur_y))
            cur_y += 24

        cur_y += 8

        # 4. Code Snippet Box (If type is NGODING or has code)
        if question.code_snippet:
            code_lines = question.code_snippet.strip().split("\n")
            code_box_h = min(150, max(60, len(code_lines) * 20 + 20))
            code_rect = pygame.Rect(mx + 25, cur_y, modal_w - 50, code_box_h)

            pygame.draw.rect(self._screen, Palette.DEEP_NIGHT, code_rect)
            pygame.draw.rect(self._screen, Palette.SLATE_FRAME, code_rect, width=1)

            for i, c_line in enumerate(code_lines[:6]):
                c_surf = self._font_code.render(c_line, True, Palette.WIN_TEXT)
                self._screen.blit(c_surf, (mx + 38, cur_y + 10 + i * 20))

            cur_y += code_box_h + 16
        else:
            cur_y += 10

        # 5. Options (1 to 4)
        option_letters = ["1", "2", "3", "4"]
        opt_box_w = modal_w - 50
        opt_box_h = 42
        self.option_rects.clear()

        for i, opt_text in enumerate(question.options[:4]):
            opt_y = cur_y + (i * (opt_box_h + 10))
            opt_rect = pygame.Rect(mx + 25, opt_y, opt_box_w, opt_box_h)
            self.option_rects.append(opt_rect)

            is_hov = (i == hovered_index)
            opt_bg = Palette.BTN_ACTIVE_BG if is_hov else Palette.SLATE_DARK
            opt_border = Palette.GOLD_ACCENT if is_hov else Palette.STEEL_LIGHT
            badge_bg_opt = Palette.GOLD_ACCENT if is_hov else Palette.STEEL_BLUE
            badge_fg_opt = Palette.NAVY_DARK if is_hov else Palette.CREAM_GOLD
            txt_color = Palette.CREAM_GOLD if is_hov else Palette.MINT_WHITE

            # Option container (teal-slate retro card)
            pygame.draw.rect(self._screen, opt_bg, opt_rect)
            pygame.draw.rect(self._screen, opt_border, opt_rect, width=2 if is_hov else 1)

            # Key Badge: [1], [2], [3], [4]
            badge_rect = pygame.Rect(mx + 35, opt_y + 7, 28, 28)
            pygame.draw.rect(self._screen, badge_bg_opt, badge_rect)
            pygame.draw.rect(self._screen, Palette.CREAM_GOLD, badge_rect, width=1)
            badge_surf = self._font_header.render(option_letters[i], True, badge_fg_opt)
            self._screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

            # Option text
            opt_surf = self._font_body.render(opt_text, True, txt_color)
            self._screen.blit(opt_surf, (mx + 75, opt_y + 11))

        # Bottom Instructions
        footer_text = "Tekan angka [ 1 ] - [ 4 ] atau klik opsi untuk menjawab!"
        footer_surf = self._font_hint.render(footer_text, True, Palette.STEEL_GREY)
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

