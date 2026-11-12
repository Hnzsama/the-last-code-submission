"""
Player class representing the user-controlled character.
Demonstrates:
- Inheritance from Entity
- Polymorphic update implementation
"""

import pygame
from .entity import Entity
from ..config import COLOR_PLAYER


class Player(Entity):
    """
    Concrete Player Entity controlled by user inputs.
    """

    def __init__(self, x: float, y: float, name: str = "Hero"):
        super().__init__(x=x, y=y, width=36, height=36, name=name, color=COLOR_PLAYER)
        self._speed = 220.0
        self._direction = pygame.Vector2(0, 0)
        self._interaction_radius = 80.0

    @property
    def direction(self) -> pygame.Vector2:
        return self._direction

    @property
    def interaction_radius(self) -> float:
        return self._interaction_radius

    def set_move_direction(self, x: float, y: float) -> None:
        """Sets the movement vector normalized to prevent faster diagonal moving."""
        direction = pygame.Vector2(x, y)
        if direction.length_squared() > 0:
            direction = direction.normalize()
        self._direction = direction

    def update(self, dt: float) -> None:
        """Updates player position based on velocity and delta time."""
        self._velocity = self._direction * self._speed
        self._position += self._velocity * dt

    def clamp_to_bounds(self, min_x: float, min_y: float, max_x: float, max_y: float) -> None:
        """Keeps player within the world boundary."""
        self._position.x = max(min_x, min(self._position.x, max_x - self._width))
        self._position.y = max(min_y, min(self._position.y, max_y - self._height))
