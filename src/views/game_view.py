"""
GameView handles rendering the world, background grid, and entities.
Demonstrates:
- View responsibility in MVC: separating rendering logic from model data.
"""

import pygame
from ..models.world import World
from ..models.player import Player
from ..models.npc import NPC
from ..config import COLOR_BACKGROUND, COLOR_GRID, COLOR_WHITE, COLOR_PRIMARY, COLOR_BORDER


class GameView:
    """
    Renders the game space and entities.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font = pygame.font.SysFont("sans-serif", 16)
        self._font_small = pygame.font.SysFont("sans-serif", 12)

    def draw_background(self, width: int, height: int, grid_size: int = 40) -> None:
        """Draws a clean grid background."""
        self._screen.fill(COLOR_BACKGROUND)

        # Subtle grid lines
        for x in range(0, width, grid_size):
            pygame.draw.line(self._screen, COLOR_GRID, (x, 0), (x, height), 1)
        for y in range(0, height, grid_size):
            pygame.draw.line(self._screen, COLOR_GRID, (0, y), (width, y), 1)

    def draw_world(self, world: World, active_interact_target: bool = False) -> None:
        """Renders all entities in the world."""
        # 1. Background
        self.draw_background(world.width, world.height)

        # 2. Draw interaction radius ring around player
        if world.player:
            player_center = (int(world.player.center.x), int(world.player.center.y))
            ring_color = COLOR_PRIMARY if not active_interact_target else (255, 215, 0)
            pygame.draw.circle(
                self._screen,
                ring_color,
                player_center,
                int(world.player.interaction_radius),
                width=1,
            )

        # 3. Draw Entities
        for entity in world.entities:
            # Draw shadow
            shadow_rect = pygame.Rect(
                int(entity.x + 3),
                int(entity.y + entity.height - 4),
                int(entity.width - 6),
                8,
            )
            pygame.draw.ellipse(self._screen, (15, 16, 24), shadow_rect)

            # Draw body rectangle
            rect = entity.rect
            pygame.draw.rect(self._screen, entity.color, rect, border_radius=6)
            pygame.draw.rect(self._screen, COLOR_BORDER, rect, width=2, border_radius=6)

            # Draw name tag above entity
            name_surf = self._font_small.render(entity.name, True, COLOR_WHITE)
            name_rect = name_surf.get_rect(center=(int(entity.center.x), int(entity.y - 10)))
            self._screen.blit(name_surf, name_rect)

            # If NPC has interaction indicator
            if isinstance(entity, NPC):
                role_surf = self._font_small.render(f"[{entity.role}]", True, (180, 190, 210))
                role_rect = role_surf.get_rect(center=(int(entity.center.x), int(entity.y - 22)))
                self._screen.blit(role_surf, role_rect)
