"""
Player class representing the Informatics student running through the campus corridor.
Demonstrates:
- Encapsulation:
  - Private attribute `__score` accessed solely via `get_score()` and modified via `add_score()`
  - Protected attributes `_lane` and `_speed` with `set_speed()`
"""

import pygame


class Player:
    """
    Player (Mahasiswa Informatika) running to submit homework before deadline.
    """

    def __init__(self, initial_lane: int = 1, base_speed: float = 300.0):
        # Encapsulation details:
        self.__score: int = 0               # Private (-int __score)
        self._lane: int = initial_lane      # Protected (#int _lane): 0=Left, 1=Center, 2=Right
        self._visual_lane: float = float(initial_lane)
        self._lane_vel: float = 0.0
        self._speed: float = base_speed     # Protected (#float _speed)
        self._base_speed: float = base_speed

        # Speed modifier (SpeedBoost / SlowDown)
        self._speed_modifier: float = 0.0
        self._modifier_timer: float = 0.0
        self._is_buff: bool = False

        # Visual dimensions & position
        self._width: int = 48
        self._height: int = 56
        self._y: float = 650.0  # Grounded at foreground floor, synced with 1/z projection

    # --- Encapsulated Public Methods from UML ---
    def get_score(self) -> int:
        """Public getter for private __score."""
        return self.__score

    def add_score(self, amount: int) -> None:
        """Public method to safely add points to __score."""
        if amount > 0:
            self.__score += amount

    def set_speed(self, speed: float) -> None:
        """Public setter for protected _speed."""
        self._speed = max(100.0, float(speed))

    @property
    def lane(self) -> int:
        return self._lane

    @property
    def speed(self) -> float:
        return max(100.0, self._speed + self._speed_modifier)

    @property
    def y(self) -> float:
        return self._y

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def has_speed_effect(self) -> bool:
        return self._modifier_timer > 0.0

    @property
    def is_buff(self) -> bool:
        return self._is_buff

    @property
    def visual_lane(self) -> float:
        return self._visual_lane

    # --- Character Movement System ---
    def move_left(self) -> None:
        """Move one lane to the left (0 = Leftmost lane)."""
        if self._lane > 0:
            self._lane -= 1

    def move_right(self) -> None:
        """Move one lane to the right (2 = Rightmost lane)."""
        if self._lane < 2:
            self._lane += 1

    def activate_speed_modifier(self, delta: float, duration: float, is_buff: bool = True) -> None:
        """Applies temporary speed modifier from SpeedBoost / SlowDown."""
        self._speed_modifier = delta
        self._modifier_timer = duration
        self._is_buff = is_buff

    def update(self, dt: float) -> None:
        """Updates lane transition spring and internal status effects timer."""
        step_dt = min(dt, 0.05)
        diff = float(self._lane) - self._visual_lane
        if abs(diff) > 0.002 or abs(self._lane_vel) > 0.01:
            omega = 18.0
            self._lane_vel += (omega * omega * diff - 2.0 * omega * self._lane_vel) * step_dt
            self._visual_lane += self._lane_vel * step_dt
        else:
            self._visual_lane = float(self._lane)
            self._lane_vel = 0.0

        if self._modifier_timer > 0:
            self._modifier_timer -= dt
            if self._modifier_timer <= 0:
                self._speed_modifier = 0.0
                self._modifier_timer = 0.0
