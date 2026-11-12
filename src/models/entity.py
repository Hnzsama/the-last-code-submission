"""
Base Entity class representing an abstract game object.
Demonstrates:
- Abstraction (ABC)
- Encapsulation (protected fields with getters/setters)
"""

from abc import ABC, abstractmethod
import pygame


class Entity(ABC):
    """
    Abstract Base Class for all dynamic game objects in the world.
    """

    def __init__(self, x: float, y: float, width: int, height: int, name: str = "Entity", color: tuple = (200, 200, 200)):
        self._position = pygame.Vector2(x, y)
        self._velocity = pygame.Vector2(0, 0)
        self._width = width
        self._height = height
        self._name = name
        self._color = color
        self._max_health = 100
        self._health = 100
        self._speed = 150.0  # pixels per second

    # Encapsulated Properties
    @property
    def position(self) -> pygame.Vector2:
        return self._position

    @position.setter
    def position(self, new_pos: pygame.Vector2) -> None:
        self._position = pygame.Vector2(new_pos)

    @property
    def x(self) -> float:
        return self._position.x

    @property
    def y(self) -> float:
        return self._position.y

    @property
    def velocity(self) -> pygame.Vector2:
        return self._velocity

    @velocity.setter
    def velocity(self, new_vel: pygame.Vector2) -> None:
        self._velocity = pygame.Vector2(new_vel)

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def name(self) -> str:
        return self._name

    @property
    def color(self) -> tuple:
        return self._color

    @property
    def speed(self) -> float:
        return self._speed

    @speed.setter
    def speed(self, value: float) -> None:
        self._speed = max(0.0, float(value))

    @property
    def health(self) -> int:
        return self._health

    @property
    def max_health(self) -> int:
        return self._max_health

    @property
    def is_alive(self) -> bool:
        return self._health > 0

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self._position.x), int(self._position.y), self._width, self._height)

    @property
    def center(self) -> pygame.Vector2:
        return pygame.Vector2(self._position.x + self._width / 2, self._position.y + self._height / 2)

    # Behaviors
    def distance_to(self, other: "Entity") -> float:
        """Calculates Euclidean distance to another entity."""
        return self.center.distance_to(other.center)

    def take_damage(self, amount: int) -> None:
        """Reduces health safely within [0, max_health]."""
        self._health = max(0, self._health - amount)

    def heal(self, amount: int) -> None:
        """Restores health without exceeding max_health."""
        self._health = min(self._max_health, self._health + amount)

    @abstractmethod
    def update(self, dt: float) -> None:
        """Update entity state. Must be implemented by concrete subclasses."""
        pass
