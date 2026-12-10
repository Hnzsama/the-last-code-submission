"""
QuizView renders the quiz challenge modal when colliding with an NPC.
Displays question text, code snippets (for ngoding questions), options, and timer bar.
"""

import pygame
from ..models.quiz import Question, QuestionType
from ..palette import Palette, load_pixel_font


class QuizView:
    """
    Renders the modal quiz interface over the game screen.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_header = load_pixel_font(17, bold=True)
        self._font_body = load_pixel_font(15)
        self._font_code = pygame.font.SysFont("consolas,couriernew,arial", 14)
        self._font_hint = load_pixel_font(13)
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
        overlay.fill((9, 32, 42, 185))
        self._screen.blit(overlay, (0, 0))

        # Modal Dimensions
        modal_w = min(860, screen_w - 48)
        modal_h = min(580, screen_h - 48)
        mx = (screen_w - modal_w) // 2
        my = (screen_h - modal_h) // 2

        # Retro White OS Window Card + Drop Shadow (matching MENU.EXE / LEVEL.EXE / SETTINGS.EXE)
        pygame.draw.rect(self._screen, Palette.TEAL_OUTLINE, (mx + 6, my + 6, modal_w, modal_h))
        card_rect = pygame.Rect(mx, my, modal_w, modal_h)
        pygame.draw.rect(self._screen, Palette.PANEL_BODY, card_rect)
        pygame.draw.rect(self._screen, Palette.BTN_BORDER, card_rect, width=2)

        # 1. Header Banner (Steel-blue OS Titlebar)
        banner_rect = pygame.Rect(mx + 2, my + 2, modal_w - 4, 44)
        pygame.draw.rect(self._screen, Palette.STEEL_BLUE, banner_rect)

        type_str = {
            QuestionType.PILIHAN_GANDA: "PILIHAN GANDA",
            QuestionType.PEMAHAMAN: "PEMAHAMAN KONSEP",
            QuestionType.NGODING: "LITERALLY NGODING",
        }.get(question.question_type, "KUIS")

        header_text = f"QUIZ.EXE  |  {type_str}  |  {interact_source_name}"
        header_surf = self._font_header.render(header_text, True, Palette.PURE_WHITE)
        self._screen.blit(header_surf, header_surf.get_rect(midleft=(mx + 16, my + 24)))

        # AI Badge Indicator
        if question.is_ai_generated:
            badge_text = "AI LIVE (qwen3:4b)"
            badge_bg = Palette.TEAL_DARK
            badge_border = Palette.WIN_ACCENT
            badge_color = Palette.WIN_TEXT
        else:
            badge_text = "OFFLINE FALLBACK"
            badge_bg = Palette.BTN_ACTIVE_BG
            badge_border = Palette.WARM_GOLD
            badge_color = Palette.CREAM_GOLD

        badge_surf = self._font_hint.render(badge_text, True, badge_color)
        badge_w = badge_surf.get_width() + 16
        badge_h = 24
        badge_rect = pygame.Rect(mx + modal_w - badge_w - 14, my + 12, badge_w, badge_h)
        pygame.draw.rect(self._screen, badge_bg, badge_rect)
        pygame.draw.rect(self._screen, badge_border, badge_rect, width=1)
        self._screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

        # 2. Quiz Timer Countdown Bar
        timer_ratio = max(0.0, min(1.0, quiz_timer / max(1.0, quiz_duration)))
        bar_w = modal_w - 40
        bar_h = 10
        bar_x = mx + 20
        bar_y = my + 58

        # Background timer bar
        pygame.draw.rect(self._screen, (176, 194, 208), (bar_x, bar_y, bar_w, bar_h))
        pygame.draw.rect(self._screen, Palette.BTN_BORDER, (bar_x, bar_y, bar_w, bar_h), width=1)

        # Foreground color (Win emerald -> Warm gold -> Lose crimson)
        if timer_ratio > 0.5:
            timer_color = Palette.WIN_ACCENT
        elif timer_ratio > 0.25:
            timer_color = Palette.WARM_GOLD
        else:
            timer_color = Palette.LOSE_ACCENT

        pygame.draw.rect(self._screen, timer_color, (bar_x, bar_y, int(bar_w * timer_ratio), bar_h))

        if remaining_time is not None:
            dl_color = (22, 118, 66) if remaining_time > 10.0 else (168, 42, 52)
            dl_surf = self._font_hint.render(f"Deadline Game: {remaining_time:.1f}s", True, dl_color)
            self._screen.blit(dl_surf, (bar_x, bar_y + 14))

        time_text = f"Sisa Waktu Kuis: {quiz_timer:.1f} detik"
        t_txt_col = Palette.BTN_TEXT if timer_ratio > 0.25 else (168, 42, 52)
        time_surf = self._font_hint.render(time_text, True, t_txt_col)
        self._screen.blit(time_surf, (bar_x + bar_w - time_surf.get_width(), bar_y + 14))

        # 3. Question Text (Wrapped, dark crisp ink on light OS window)
        cur_y = my + 94
        q_lines = self._wrap_text(question.question_text, self._font_body, modal_w - 50)
        for line in q_lines:
            q_surf = self._font_body.render(line, True, Palette.NAVY_DARK)
            self._screen.blit(q_surf, (mx + 25, cur_y))
            cur_y += 24

        cur_y += 8

        # 4. Code Snippet Box (dark terminal inset inside white OS window)
        if question.code_snippet:
            code_lines = question.code_snippet.strip().split("\n")
            code_box_h = min(150, max(60, len(code_lines) * 20 + 20))
            code_rect = pygame.Rect(mx + 25, cur_y, modal_w - 50, code_box_h)

            pygame.draw.rect(self._screen, Palette.DEEP_NIGHT, code_rect)
            pygame.draw.rect(self._screen, Palette.BTN_BORDER, code_rect, width=2)

            for i, c_line in enumerate(code_lines[:6]):
                c_surf = self._font_code.render(c_line, True, Palette.WIN_TEXT)
                self._screen.blit(c_surf, (mx + 38, cur_y + 10 + i * 20))

            cur_y += code_box_h + 16
        else:
            cur_y += 10

        # 5. Options (1 to 4) - retro OS bevel buttons
        option_letters = ["1", "2", "3", "4"]
        opt_box_w = modal_w - 50
        opt_box_h = 42
        self.option_rects.clear()
        b = 2

        for i, opt_text in enumerate(question.options[:4]):
            opt_y = cur_y + (i * (opt_box_h + 10))
            opt_rect = pygame.Rect(mx + 25, opt_y, opt_box_w, opt_box_h)
            self.option_rects.append(opt_rect)

            is_hov = (i == hovered_index)
            pygame.draw.rect(self._screen, Palette.BTN_BG, opt_rect)
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (opt_rect.left, opt_rect.top), (opt_rect.right - 1, opt_rect.top), b)
            pygame.draw.line(self._screen, Palette.BTN_HIGHLIGHT, (opt_rect.left, opt_rect.top), (opt_rect.left, opt_rect.bottom - 1), b)
            pygame.draw.line(self._screen, Palette.BTN_SHADOW, (opt_rect.left, opt_rect.bottom - b), (opt_rect.right - 1, opt_rect.bottom - b), b)
            pygame.draw.line(self._screen, Palette.BTN_SHADOW, (opt_rect.right - b, opt_rect.top), (opt_rect.right - b, opt_rect.bottom - 1), b)
            if is_hov:
                hov_ov = pygame.Surface(opt_rect.size, pygame.SRCALPHA)
                hov_ov.fill((76, 127, 163, 60))
                self._screen.blit(hov_ov, opt_rect.topleft)
            pygame.draw.rect(self._screen, Palette.STEEL_BLUE if is_hov else Palette.BTN_BORDER, opt_rect, width=b if is_hov else 1)

            # Key Badge: [1], [2], [3], [4]
            badge_rect = pygame.Rect(mx + 35, opt_y + 7, 28, 28)
            pygame.draw.rect(self._screen, Palette.BTN_ACTIVE_BG if is_hov else Palette.STEEL_BLUE, badge_rect)
            pygame.draw.rect(self._screen, Palette.TEAL_OUTLINE, badge_rect, width=1)
            badge_surf = self._font_header.render(option_letters[i], True, Palette.CREAM_GOLD if is_hov else Palette.PURE_WHITE)
            self._screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

            # Option text
            opt_surf = self._font_body.render(opt_text, True, Palette.NAVY_DARK if is_hov else Palette.BTN_TEXT)
            self._screen.blit(opt_surf, (mx + 75, opt_y + 11))

        # Bottom Instructions
        footer_text = "Tekan angka [ 1 ] - [ 4 ] atau klik opsi untuk menjawab!"
        footer_surf = self._font_hint.render(footer_text, True, (68, 90, 108))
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

