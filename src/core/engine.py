"""
GameEngine acts as the central Coordinator/Application Controller.
Manages pygame initialization, display, main loop, and state machine.
"""

import sys
import pygame
from .state_machine import StateMachine
from ..services.ai_service import BaseAIService, OllamaAIService
from ..config import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    WINDOW_TITLE,
    FPS,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    AI_TIMEOUT_SECONDS,
)


class GameEngine:
    """
    Core game engine coordinating display, clock, services, and the StateMachine.
    """

    def __init__(self):
        pygame.init()
        pygame.font.init()
        pygame.display.set_caption(WINDOW_TITLE)

        self._screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self._clock = pygame.time.Clock()
        self._running = False
        self._fps = FPS

        # Dependency Injection of Services
        self._ai_service: BaseAIService = OllamaAIService(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
            timeout=AI_TIMEOUT_SECONDS,
        )

        self._state_machine = StateMachine()

    @property
    def screen(self) -> pygame.Surface:
        return self._screen

    @property
    def clock(self) -> pygame.time.Clock:
        return self._clock

    @property
    def ai_service(self) -> BaseAIService:
        return self._ai_service

    @property
    def state_machine(self) -> StateMachine:
        return self._state_machine

    def stop(self) -> None:
        """Signals the engine to gracefully stop the main loop."""
        self._running = False

    def run(self) -> None:
        """Main game loop."""
        self._running = True

        while self._running:
            dt = self._clock.tick(self._fps) / 1000.0  # seconds elapsed

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._running = False
                else:
                    self._state_machine.handle_event(event)

            self._state_machine.update(dt)
            self._state_machine.render(self._screen)

            pygame.display.flip()

        pygame.quit()
        sys.exit(0)
