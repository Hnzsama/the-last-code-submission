"""
MenuState for the initial start screen.
Demonstrates State Pattern transitions.
"""

import math
import pygame
from ...core.state_machine import State, StateMachine
from ...config import (
    COLOR_BACKGROUND,
    COLOR_PRIMARY,
    COLOR_ACCENT,
    COLOR_WHITE,
    COLOR_TEXT_MUTED,
    WINDOW_TITLE,
    OLLAMA_MODEL,
    OLLAMA_BASE_URL,
)


class MenuState(State):
    """
    Main Menu State.
    """

    def __init__(self, state_machine: StateMachine, on_start_callback):
        super().__init__(state_machine)
        self._on_start_callback = on_start_callback
        self._font_title = pygame.font.SysFont("sans-serif", 36, bold=True)
        self._font_subtitle = pygame.font.SysFont("sans-serif", 18)
        self._font_hint = pygame.font.SysFont("sans-serif", 16)
        self._timer = 0.0

    def enter(self) -> None:
        self._timer = 0.0

    def exit(self) -> None:
        pass

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self._on_start_callback()
            elif event.key == pygame.K_ESCAPE:
                pygame.event.post(pygame.event.Event(pygame.QUIT))

    def update(self, dt: float) -> None:
        self._timer += dt

    def render(self, screen: pygame.Surface) -> None:
        screen.fill(COLOR_BACKGROUND)
        w, h = screen.get_width(), screen.get_height()

        # Title
        title_surf = self._font_title.render(WINDOW_TITLE, True, COLOR_PRIMARY)
        title_rect = title_surf.get_rect(center=(w // 2, h // 2 - 120))
        screen.blit(title_surf, title_rect)

        # Subtitle / PBO explanation
        subtitle_text = "Object-Oriented Pygame Architecture (MVC + State Pattern + AI Service)"
        sub_surf = self._font_subtitle.render(subtitle_text, True, COLOR_ACCENT)
        sub_rect = sub_surf.get_rect(center=(w // 2, h // 2 - 70))
        screen.blit(sub_surf, sub_rect)

        # AI Configuration Info Card
        card_w, card_h = 560, 110
        card_x = (w - card_w) // 2
        card_y = h // 2 - 20
        pygame.draw.rect(screen, (30, 33, 48), (card_x, card_y, card_w, card_h), border_radius=8)
        pygame.draw.rect(screen, (70, 80, 110), (card_x, card_y, card_w, card_h), width=1, border_radius=8)

        ai_info1 = self._font_subtitle.render("🧠 AI Integration: Local Ollama LLM", True, COLOR_WHITE)
        ai_info2 = self._font_hint.render(f"Endpoint: {OLLAMA_BASE_URL}  |  Model: {OLLAMA_MODEL}", True, (160, 175, 210))
        ai_info3 = self._font_hint.render("Asynchronous non-blocking threaded requests (Smooth 60 FPS)", True, COLOR_TEXT_MUTED)

        screen.blit(ai_info1, (card_x + 20, card_y + 15))
        screen.blit(ai_info2, (card_x + 20, card_y + 45))
        screen.blit(ai_info3, (card_x + 20, card_y + 75))

        # Blinking "Press SPACE to start"
        alpha = int(127 + 127 * math.sin(self._timer * 4))
        blink_color = (alpha, alpha, 255)
        start_surf = self._font_hint.render("Press [ SPACE ] or [ ENTER ] to Enter the World", True, blink_color)
        start_rect = start_surf.get_rect(center=(w // 2, h // 2 + 130))
        screen.blit(start_surf, start_rect)

        # Controls summary
        controls_text = "Controls: WASD / Arrows to Move | [E] Interact | [ESC] Exit"
        ctrl_surf = self._font_hint.render(controls_text, True, COLOR_TEXT_MUTED)
        ctrl_rect = ctrl_surf.get_rect(center=(w // 2, h // 2 + 180))
        screen.blit(ctrl_surf, ctrl_rect)
