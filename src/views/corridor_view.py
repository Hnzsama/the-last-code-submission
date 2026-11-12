"""
CorridorView renders the 2D Forward Perspective campus corridor,
including 3 running lanes, converging walls, player, NPCs, and powerups.
"""

from pathlib import Path
import math
import pygame
from ..models.player import Player
from ..models.npc import NPC, Student, Professor
from ..models.powerup import PowerUp, SpeedBoost, SlowDown


class CorridorView:
    """
    Renders 2D Forward Perspective corridor runner with animated Dosen sprite.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_title = pygame.font.SysFont("sans-serif", 18, bold=True)
        self._font_tag = pygame.font.SysFont("sans-serif", 13, bold=True)
        self._floor_offset = 0.0

        # Corridor geometry (Forward perspective)
        # 3 Lanes: 0 (Left), 1 (Center), 2 (Right)
        self._horizon_y = 140
        self._bottom_y = 660

        # Load Dosen gesture sprite frames
        self._dosen_frames = []
        dosen_dir = Path(__file__).resolve().parent.parent.parent / "assets" / "sprites" / "dosen"
        if dosen_dir.exists():
            for i in range(8):
                f_path = dosen_dir / f"frame_{i}.png"
                if f_path.exists():
                    try:
                        surf = pygame.image.load(str(f_path)).convert_alpha()
                        self._dosen_frames.append(surf)
                    except Exception:
                        pass

    def get_lane_x(self, lane: int, y: float) -> float:
        """
        Calculates horizontal X position for a lane at vertical height Y,
        following perspective projection towards the horizon.
        """
        screen_w = self._screen.get_width()
        center_x = screen_w / 2

        # Progress factor from horizon (0.0) to bottom (1.0)
        t = max(0.0, min(1.0, (y - self._horizon_y) / (self._bottom_y - self._horizon_y)))

        # Corridor widths at horizon and bottom
        width_horizon = 220.0
        width_bottom = 680.0
        corridor_width = width_horizon + (width_bottom - width_horizon) * t

        # Lane offsets: -1 (Left), 0 (Center), +1 (Right)
        lane_offset = (lane - 1)
        lane_spacing = corridor_width / 3.0

        return center_x + lane_offset * lane_spacing

    def render_corridor(self, progress: float, dt: float, player_speed: float) -> None:
        """Draws converging walls, floor tiles, and the lecturer's room door."""
        screen_w = self._screen.get_width()
        screen_h = self._screen.get_height()
        center_x = screen_w / 2

        # Animate floor movement based on player speed
        self._floor_offset = (self._floor_offset + player_speed * dt * 0.7) % 60.0

        # 1. Background (Campus walls & ceiling)
        self._screen.fill((18, 20, 32))  # Dark campus hallway ceiling

        # Wall polygons (Left and Right)
        # Left wall
        pygame.draw.polygon(
            self._screen,
            (28, 32, 48),
            [
                (0, 0),
                (center_x - 110, self._horizon_y),
                (center_x - 340, self._bottom_y),
                (0, screen_h),
            ],
        )
        # Right wall
        pygame.draw.polygon(
            self._screen,
            (28, 32, 48),
            [
                (screen_w, 0),
                (center_x + 110, self._horizon_y),
                (center_x + 340, self._bottom_y),
                (screen_w, screen_h),
            ],
        )

        # 2. Corridor Floor polygon
        floor_points = [
            (center_x - 110, self._horizon_y),
            (center_x + 110, self._horizon_y),
            (center_x + 340, self._bottom_y),
            (center_x - 340, self._bottom_y),
        ]
        pygame.draw.polygon(self._screen, (38, 44, 64), floor_points)

        # 3. Floor perspective depth stripes (Moving forward animation)
        num_stripes = 8
        for i in range(num_stripes):
            base_t = (i / num_stripes + (self._floor_offset / 60.0) / num_stripes) % 1.0
            # Exponential easing for realistic depth perspective
            t = base_t * base_t
            sy = self._horizon_y + t * (self._bottom_y - self._horizon_y)
            w_at_y = 220.0 + (680.0 - 220.0) * t
            pygame.draw.line(
                self._screen,
                (55, 62, 88),
                (center_x - w_at_y / 2, sy),
                (center_x + w_at_y / 2, sy),
                2,
            )

        # 4. Lane divider lines
        for divider_lane in [-0.5, 0.5]:
            top_x = center_x + divider_lane * (220.0 / 3.0)
            bot_x = center_x + divider_lane * (680.0 / 3.0)
            pygame.draw.line(self._screen, (75, 85, 120), (top_x, self._horizon_y), (bot_x, self._bottom_y), 2)

        # 5. Destination (Ruang Dosen Door at the horizon)
        # Door grows slightly as progress nears 100%
        door_scale = 1.0 + (progress / 100.0) * 0.4
        dw, dh = int(70 * door_scale), int(90 * door_scale)
        dx = int(center_x - dw / 2)
        dy = int(self._horizon_y - dh + 8)

        door_rect = pygame.Rect(dx, dy, dw, dh)
        pygame.draw.rect(self._screen, (160, 90, 40), door_rect, border_radius=4)
        pygame.draw.rect(self._screen, (255, 215, 0), door_rect, width=2, border_radius=4)

        # Door Sign
        sign_surf = self._font_tag.render("RUANG DOSEN", True, (255, 255, 255))
        sign_rect = sign_surf.get_rect(center=(int(center_x), dy - 12))
        pygame.draw.rect(self._screen, (20, 24, 38), sign_rect.inflate(8, 4), border_radius=3)
        self._screen.blit(sign_surf, sign_rect)

    def draw_player(self, player: Player) -> None:
        """Renders the player character on their active lane."""
        px = self.get_lane_x(player.lane, player.y)
        py = player.y

        # Shadow
        shadow_rect = pygame.Rect(int(px - 22), int(py + player.height - 4), 44, 12)
        pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

        # Character Body (Mahasiswa with backpack)
        body_color = (60, 180, 110)
        if player.has_speed_effect:
            body_color = (50, 255, 150) if player.is_buff else (255, 100, 100)

        # Torso
        char_rect = pygame.Rect(int(px - player.width / 2), int(py), player.width, player.height)
        pygame.draw.rect(self._screen, body_color, char_rect, border_radius=8)
        pygame.draw.rect(self._screen, (240, 240, 255), char_rect, width=2, border_radius=8)

        # Backpack indicator on player's back
        pack_rect = pygame.Rect(int(px - 14), int(py + 10), 28, 22)
        pygame.draw.rect(self._screen, (40, 80, 160), pack_rect, border_radius=4)

        # Label "MAHASISWA"
        tag_surf = self._font_tag.render("MAHASISWA", True, (255, 255, 255))
        self._screen.blit(tag_surf, tag_surf.get_rect(center=(int(px), int(py - 12))))

    def draw_npc(self, npc: NPC) -> None:
        """Renders an NPC (Student / Professor) with perspective scale."""
        if not npc.is_active or npc.y < self._horizon_y or npc.y > self._bottom_y + 40:
            return

        nx = self.get_lane_x(npc.lane, npc.y)
        ny = npc.y

        # Perspective scale factor (0.4 near horizon, 1.0 near bottom)
        t = max(0.4, min(1.0, (ny - self._horizon_y) / (self._bottom_y - self._horizon_y)))

        if isinstance(npc, Professor) and self._dosen_frames:
            # --- Render Professor using gesture sprite frames ---
            frame_idx = npc.frame_index % len(self._dosen_frames)
            sprite = self._dosen_frames[frame_idx]
            scaled_w = max(1, int(sprite.get_width() * t))
            scaled_h = max(1, int(sprite.get_height() * t))
            scaled = pygame.transform.scale(sprite, (scaled_w, scaled_h))

            blit_x = int(nx - scaled_w / 2)
            blit_y = int(ny - scaled_h + 10)

            # Ellipse shadow under sprite feet
            shadow_rect = pygame.Rect(int(nx - scaled_w / 2), int(ny + 6), scaled_w, int(10 * t))
            pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

            self._screen.blit(scaled, (blit_x, blit_y))
        else:
            # --- Fallback rectangle for Student (or if sprites missing) ---
            w = int(npc.width * t)
            h = int(npc.height * t)

            shadow_rect = pygame.Rect(int(nx - w / 2), int(ny + h - 4), w, int(10 * t))
            pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

            body_rect = pygame.Rect(int(nx - w / 2), int(ny), w, h)
            pygame.draw.rect(self._screen, npc.color, body_rect, border_radius=6)
            pygame.draw.rect(self._screen, (240, 240, 255), body_rect, width=2, border_radius=6)

        # Role tag above NPC
        tag_text = "DOSEN" if isinstance(npc, Professor) else "MAHASISWA"
        tag_color = (255, 230, 100) if isinstance(npc, Professor) else (180, 220, 255)
        tag_surf = self._font_tag.render(tag_text, True, tag_color)
        self._screen.blit(tag_surf, tag_surf.get_rect(center=(int(nx), int(ny - 14))))

    def draw_powerup(self, powerup: PowerUp) -> None:
        """Renders SpeedBoost or SlowDown item."""
        if not powerup.is_active or powerup.y < self._horizon_y or powerup.y > self._bottom_y + 40:
            return

        x = self.get_lane_x(powerup.lane, powerup.y)
        y = powerup.y
        t = max(0.4, min(1.0, (y - self._horizon_y) / (self._bottom_y - self._horizon_y)))
        rad = int(powerup.radius * t)

        # Glow / Circle
        pygame.draw.circle(self._screen, powerup.color, (int(x), int(y)), rad)
        pygame.draw.circle(self._screen, (255, 255, 255), (int(x), int(y)), rad, width=2)

        # Symbol
        symbol = "⚡" if isinstance(powerup, SpeedBoost) else "🐢"
        sym_surf = self._font_tag.render(symbol, True, (255, 255, 255))
        self._screen.blit(sym_surf, sym_surf.get_rect(center=(int(x), int(y))))

