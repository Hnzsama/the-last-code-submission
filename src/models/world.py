"""
World model managing the game environment and collections of entities.
Demonstrates:
- Composition (World contains Entities)
- Polymorphism (Iterating over heterogeneous Entity instances)
"""

from typing import List, Optional
from .entity import Entity
from .player import Player
from .npc import NPC


class World:
    """
    Manages the map boundaries, player, and NPCs.
    """

    def __init__(self, width: int, height: int):
        self._width = width
        self._height = height
        self._player: Optional[Player] = None
        self._entities: List[Entity] = []

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def player(self) -> Optional[Player]:
        return self._player

    @player.setter
    def player(self, player_obj: Player) -> None:
        self._player = player_obj
        if player_obj not in self._entities:
            self._entities.append(player_obj)

    @property
    def entities(self) -> List[Entity]:
        return self._entities

    def add_entity(self, entity: Entity) -> None:
        """Adds an entity to the world."""
        if entity not in self._entities:
            self._entities.append(entity)

    def remove_entity(self, entity: Entity) -> None:
        """Removes an entity from the world."""
        if entity in self._entities:
            self._entities.remove(entity)

    def get_nearby_npc(self, player: Player) -> Optional[NPC]:
        """Finds the closest NPC within the player's interaction radius."""
        closest_npc: Optional[NPC] = None
        min_dist = float("inf")

        for entity in self._entities:
            if isinstance(entity, NPC):
                dist = player.distance_to(entity)
                if dist <= player.interaction_radius and dist < min_dist:
                    min_dist = dist
                    closest_npc = entity

        return closest_npc

    def update(self, dt: float) -> None:
        """Polymorphic update of all entities."""
        for entity in self._entities:
            entity.update(dt)

        if self._player:
            self._player.clamp_to_bounds(0, 0, self._width, self._height)
