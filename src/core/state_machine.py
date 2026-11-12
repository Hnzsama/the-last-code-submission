"""
State Pattern implementation for Game State Management.
Demonstrates:
- Abstraction: State base class
- Polymorphism: Different states implement handle_event, update, and render
"""

from abc import ABC, abstractmethod
from typing import Optional
import pygame


class State(ABC):
    """
    Abstract Base Class for Game States (e.g. Menu, Playing, GameOver).
    """

    def __init__(self, state_machine: "StateMachine"):
        self._state_machine = state_machine

    @abstractmethod
    def enter(self) -> None:
        """Called when state becomes active."""
        pass

    @abstractmethod
    def exit(self) -> None:
        """Called when transitioning away from this state."""
        pass

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        """Handles Pygame input events."""
        pass

    @abstractmethod
    def update(self, dt: float) -> None:
        """Updates game state logic for the elapsed time dt."""
        pass

    @abstractmethod
    def render(self, screen: pygame.Surface) -> None:
        """Draws state visual elements to the screen."""
        pass


class StateMachine:
    """
    Context class managing active game state and transitions.
    """

    def __init__(self):
        self._current_state: Optional[State] = None

    @property
    def current_state(self) -> Optional[State]:
        return self._current_state

    def change_state(self, new_state: State) -> None:
        """Switches current state cleanly by calling exit() then enter()."""
        if self._current_state is not None:
            self._current_state.exit()

        self._current_state = new_state

        if self._current_state is not None:
            self._current_state.enter()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._current_state:
            self._current_state.handle_event(event)

    def update(self, dt: float) -> None:
        if self._current_state:
            self._current_state.update(dt)

    def render(self, screen: pygame.Surface) -> None:
        if self._current_state:
            self._current_state.render(screen)
