"""
NPC Hierarchy module.
Demonstrates:
- Inheritance (Student and Professor inherit from NPC)
- Polymorphism (interact(quiz_manager) overridden with different quiz categories)
- Encapsulation (protected fields: _lane, _y, _speed)
"""

from abc import ABC, abstractmethod
import random


class NPC(ABC):
    """
    Abstract Base Class for campus corridor obstacles/characters.
    """

    def __init__(self, lane: int, y: float, speed: float = 200.0, name: str = "NPC", role: str = "Campus Member", color: tuple = (200, 200, 200)):
        self._lane: int = lane        # Protected: lane index 0, 1, 2
        self._y: float = y            # Protected: vertical position in corridor
        self._speed: float = speed    # Protected: speed coming towards the player
        self._name: str = name
        self._role: str = role
        self._color: tuple = color
        self._width: int = 48
        self._height: int = 56
        self._is_active: bool = True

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
    def role(self) -> str:
        return self._role

    @property
    def color(self) -> tuple:
        return self._color

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def is_active(self) -> bool:
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        self._is_active = bool(value)

    def update(self, dt: float) -> None:
        """Moves downward in the corridor perspective towards the runner."""
        self._y += self._speed * dt

    @abstractmethod
    def interact(self, quiz_manager):
        """
        Polymorphic method called upon collision.
        Triggers corresponding quiz category on the QuizManager.
        """
        pass


class Student(NPC):
    """
    Mahasiswa lain di lorong kampus.
    Memberikan kuis kategori 'dasar' (Algoritma, Pemrograman Dasar, Teori OOP).
    """

    def __init__(self, lane: int, y: float, speed: float = 200.0, variant: int | None = None):
        super().__init__(
            lane=lane,
            y=y,
            speed=speed,
            name="Teman Sekelas",
            role="Mahasiswa Informatika",
            color=(100, 180, 255),  # Light Blue
        )
        self.variant: int = variant if variant is not None else random.randint(0, 1)

    def interact(self, quiz_manager):
        """
        Override interact(): memicu kuis kategori dasar.
        """
        self._is_active = False
        return quiz_manager.start_quiz(category="dasar")


class Professor(NPC):
    """
    Dosen Informatika yang sedang berjalan di lorong.
    Memberikan kuis kategori 'lanjutan' (Ngoding, Code Tracing, Polymorphism Overriding, Database).
    Dilengkapi animasi gesture sprite 8 frame.
    """

    def __init__(self, lane: int, y: float, speed: float = 180.0, variant: int | None = None):
        super().__init__(
            lane=lane,
            y=y,
            speed=speed,
            name="Prof. Budi",
            role="Dosen Penguji",
            color=(255, 170, 60),  # Amber / Gold
        )
        self.variant: int = variant if variant is not None else random.randint(0, 1)
        self._width: int = 54
        self._height: int = 68
        self._frame_index: int = 0
        self._animation_timer: float = 0.0
        self._animation_speed: float = 5.0  # frames per second

    @property
    def frame_index(self) -> int:
        return self._frame_index

    def update(self, dt: float) -> None:
        super().update(dt)
        self._animation_timer += dt * self._animation_speed
        self._frame_index = int(self._animation_timer) % 8

    def interact(self, quiz_manager):
        """
        Override interact(): memicu kuis kategori lanjutan (Ngoding / Advanced).
        """
        self._is_active = False
        return quiz_manager.start_quiz(category="lanjutan")
