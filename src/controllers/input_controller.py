"""
InputController handles capturing keyboard state and translating to game movement.
Demonstrates separation of concerns (Controller in MVC).
"""

import pygame
from ..models.player import Player


class InputController:
    """
    Translates raw Pygame keyboard state into player movements.
    """

    def __init__(self, player: Player):
        self._player = player

    def update(self) -> None:
        """Polls current keys and updates player direction vector."""
        keys = pygame.key.get_pressed()

        dx = 0.0
        dy = 0.0

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1.0
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1.0

        self._player.set_move_direction(dx, dy)
