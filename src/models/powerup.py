"""
PowerUp hierarchy module.
Demonstrates:
- Inheritance (SpeedBoost and SlowDown inherit from PowerUp)
- Polymorphism (apply_effect overridden with different behavior)
"""

from abc import ABC, abstractmethod
import pygame


class PowerUp(ABC):
    """
    Abstract Base Class for collectible corridor items.
    """

    def __init__(self, lane: int, y: float, speed: float = 240.0, name: str = "PowerUp", color: tuple = (255, 255, 255)):
        self._lane = lane          # Protected: 0 (Left), 1 (Center), 2 (Right)
        self._y = y                # Protected: vertical position
        self._speed = speed        # Protected: movement speed
        self._name = name
        self._color = color
        self._radius = 16
        self._is_active = True

    @property
    def lane(self) -> int:
        return self._lane

    @property
    def y(self) -> float:
        return self._y

    @y.setter
    def y(self, value: float) -> None:
        self._y = value

    @property
    def speed(self) -> float:
        return self._speed

    @property
    def name(self) -> str:
        return self._name

    @property
    def color(self) -> tuple:
        return self._color

    @property
    def radius(self) -> int:
        return self._radius

    @property
    def is_active(self) -> bool:
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        self._is_active = bool(value)

    def update(self, dt: float) -> None:
        """Move downwards towards player in forward corridor runner perspective."""
        self._y += self._speed * dt

    @abstractmethod
    def apply_effect(self, player) -> str:
        """Polymorphic effect application on player."""
        pass


class SpeedBoost(PowerUp):
    """
    Increases player movement/progress speed temporarily.
    """

    def __init__(self, lane: int, y: float, speed: float = 240.0):
        super().__init__(lane=lane, y=y, speed=speed, name="SpeedBoost", color=(50, 255, 120))
        self._boost_amount = 180.0
        self._duration = 4.0

    def apply_effect(self, player) -> str:
        """Applies speed increase effect polymorphically."""
        self._is_active = False
        player.activate_speed_modifier(self._boost_amount, self._duration, is_buff=True)
        return "⚡ SPEED BOOST! Kecepatan meningkat!"


class SlowDown(PowerUp):
    """
    Slows down player movement/progress temporarily.
    """

    def __init__(self, lane: int, y: float, speed: float = 240.0):
        super().__init__(lane=lane, y=y, speed=speed, name="SlowDown", color=(255, 75, 75))
        self._slow_amount = -140.0
        self._duration = 4.0

    def apply_effect(self, player) -> str:
        """Applies slow down effect polymorphically."""
        self._is_active = False
        player.activate_speed_modifier(self._slow_amount, self._duration, is_buff=False)
        return "🐢 SLOW DOWN! Tersandung buku, kecepatan berkurang!"

