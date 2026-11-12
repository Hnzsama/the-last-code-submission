"""
NPC (Non-Player Character) class.
Demonstrates:
- Inheritance from Entity
- Encapsulation of AI personality and dialogue states
"""

import math
import pygame
from .entity import Entity
from ..config import COLOR_NPC


class NPC(Entity):
    """
    Non-Player Character that can converse with the player via AI Service.
    """

    def __init__(
        self,
        x: float,
        y: float,
        name: str = "Eldrin",
        role: str = "Village Elder",
        personality: str = "Wise, gentle, speaks in mystical proverbs",
        color: tuple = COLOR_NPC,
    ):
        super().__init__(x=x, y=y, width=38, height=38, name=name, color=color)
        self._role = role
        self._personality = personality
        self._default_greeting = f"Greetings traveler! I am {self._name}, the {self._role}."
        self._current_dialogue = self._default_greeting
        self._is_conversing = False
        self._bobbing_timer = 0.0

    @property
    def role(self) -> str:
        return self._role

    @property
    def personality(self) -> str:
        return self._personality

    @property
    def current_dialogue(self) -> str:
        return self._current_dialogue

    @current_dialogue.setter
    def current_dialogue(self, text: str) -> None:
        self._current_dialogue = text

    @property
    def is_conversing(self) -> bool:
        return self._is_conversing

    @is_conversing.setter
    def is_conversing(self, value: bool) -> None:
        self._is_conversing = bool(value)

    def build_system_prompt(self) -> str:
        """Constructs system prompt for the AI model reflecting this NPC's role & persona."""
        return (
            f"You are {self._name}, a {self._role} in an RPG world. "
            f"Personality: {self._personality}. "
            f"Respond in character, briefly (maximum 2-3 short sentences), immersively, and friendly."
        )

    def update(self, dt: float) -> None:
        """Idle animation / bobbing effect."""
        self._bobbing_timer += dt * 3.0
        # Gentle floating offset for visual flavor
        self._velocity.y = math.sin(self._bobbing_timer) * 4.0
