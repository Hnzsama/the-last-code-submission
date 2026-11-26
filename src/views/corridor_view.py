"""
CorridorView renders the 2D Forward Perspective campus corridor,
including 3 running lanes, converging walls, player, NPCs, and powerups.
"""

from pathlib import Path
import pygame
from ..models.player import Player
from ..models.npc import NPC, Student, Professor
from ..models.powerup import PowerUp, SpeedBoost, SlowDown
from ..palette import Palette


class CorridorView:
    """
    Renders 2D Forward Perspective corridor runner with tiled floor.png perspective projection
    and animated Dosen sprite.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_title = pygame.font.SysFont("sans-serif", 18, bold=True)
        self._font_tag = pygame.font.SysFont("sans-serif", 13, bold=True)
        self._floor_offset = 0.0

        # Logical corridor Y range (matches Game spawn & Player._y=580)
        self._logical_horizon_y = 140.0
        self._logical_bottom_y = 660.0

        assets_dir = Path(__file__).resolve().parent.parent.parent / "assets"

        # Load floor texture (256x512)
        self._floor_tex = None
        floor_path = assets_dir / "floor.png"
        if floor_path.exists():
            try:
                self._floor_tex = pygame.image.load(str(floor_path)).convert()
            except Exception:
                self._floor_tex = None

        # Load Dosen gesture sprite frames
        self._dosen_frames = []
        dosen_dir = assets_dir / "sprites" / "dosen"
        if dosen_dir.exists():
            for i in range(8):
                f_path = dosen_dir / f"frame_{i}.png"
                if f_path.exists():
                    try:
                        surf = pygame.image.load(str(f_path)).convert_alpha()
                        self._dosen_frames.append(surf)
                    except Exception:
                        pass

    def _get_geometry(self) -> tuple:
        """Returns (screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom)."""
        screen_w, screen_h = self._screen.get_size()
        center_x = screen_w / 2.0
        horizon_y = max(96.0, screen_h * 0.195)
        bottom_y = float(screen_h)
        w_horizon = screen_w * 0.215
        w_bottom = screen_w * 0.72
        return screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom

    def _logical_to_screen_y(self, logical_y: float) -> float:
        """Maps logical Y (140..660) to responsive screen Y (horizon_y..bottom_y)."""
        _, _, _, horizon_y, bottom_y, _, _ = self._get_geometry()
        t = (logical_y - self._logical_horizon_y) / (self._logical_bottom_y - self._logical_horizon_y)
        return horizon_y + t * (bottom_y - horizon_y)

    def get_lane_x(self, lane: int, logical_y: float) -> float:
        """
        Calculates horizontal X position for a lane at logical vertical height Y,
        following perspective projection towards the horizon.
        """
        _, _, center_x, horizon_y, bottom_y, w_horizon, w_bottom = self._get_geometry()
        screen_y = self._logical_to_screen_y(logical_y)

        # Progress factor from horizon (0.0) to bottom (1.0)
        t = max(0.0, min(1.0, (screen_y - horizon_y) / max(1.0, bottom_y - horizon_y)))
        corridor_width = w_horizon + (w_bottom - w_horizon) * t

        # Lane offsets: -1 (Left), 0 (Center), +1 (Right)
        lane_offset = (lane - 1)
        lane_spacing = corridor_width / 3.0

        return center_x + lane_offset * lane_spacing

    def render_corridor(self, progress: float, dt: float, player_speed: float) -> None:
        """Draws converging walls, perspective-mapped floor.png, and the lecturer's room door."""
        screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom = self._get_geometry()

        # 1. Ceiling / Back Wall
        self._screen.fill(Palette.DEEP_NIGHT)

        # Left Wall polygon (reaches full bottom_y with no footer gap)
        pygame.draw.polygon(
            self._screen,
            Palette.TEAL_DARK,
            [
                (0, 0),
                (center_x - w_horizon / 2, horizon_y),
                (center_x - w_bottom / 2, bottom_y),
                (0, screen_h),
            ],
        )
        # Right Wall polygon
        pygame.draw.polygon(
            self._screen,
            Palette.TEAL_DARK,
            [
                (screen_w, 0),
                (center_x + w_horizon / 2, horizon_y),
                (center_x + w_bottom / 2, bottom_y),
                (screen_w, screen_h),
            ],
        )

        # 2. Perspective-mapped Floor using assets/floor.png
        floor_points = [
            (center_x - w_horizon / 2, horizon_y),
            (center_x + w_horizon / 2, horizon_y),
            (center_x + w_bottom / 2, bottom_y),
            (center_x - w_bottom / 2, bottom_y),
        ]
        pygame.draw.polygon(self._screen, Palette.FLOOR_MAIN, floor_points)

        if self._floor_tex is not None:
            tex_w, tex_h = self._floor_tex.get_size()
            # Animate floor scrolling toward player
            self._floor_offset = (self._floor_offset + player_speed * dt * 0.45) % tex_h

            z_near = 1.0
            z_far = w_bottom / max(1.0, w_horizon)
            inv_z_far = 1.0 / z_far
            inv_z_near = 1.0 / z_near

            strip_h = 3
            y_start = int(horizon_y)
            y_end = int(bottom_y)
            span_y = max(1.0, bottom_y - horizon_y)

            for sy in range(y_start, y_end, strip_h):
                t = (sy - horizon_y) / span_y
                t = max(0.0, min(1.0, t))
                w_at_y = max(2, int(w_horizon + (w_bottom - w_horizon) * t))

                # True 1/z perspective depth mapping
                inv_z = inv_z_far + (inv_z_near - inv_z_far) * t
                z = 1.0 / inv_z
                tex_y = int((z * 110.0 + self._floor_offset) % tex_h)
                row_h = min(strip_h, y_end - sy)
                src_rect = pygame.Rect(0, tex_y, tex_w, 1)
                strip_surf = pygame.transform.scale(self._floor_tex.subsurface(src_rect), (w_at_y, row_h))
                self._screen.blit(strip_surf, (int(center_x - w_at_y / 2), sy))

        # 3. Wall-to-floor baseboard trim lines (clean perspective edges)
        pygame.draw.line(
            self._screen,
            Palette.SLATE_FRAME,
            (center_x - w_horizon / 2, horizon_y),
            (center_x - w_bottom / 2, bottom_y),
            3,
        )
        pygame.draw.line(
            self._screen,
            Palette.SLATE_FRAME,
            (center_x + w_horizon / 2, horizon_y),
            (center_x + w_bottom / 2, bottom_y),
            3,
        )
        # Horizon back wall seam
        pygame.draw.line(
            self._screen,
            Palette.SLATE_FRAME,
            (center_x - w_horizon / 2, horizon_y),
            (center_x + w_horizon / 2, horizon_y),
            2,
        )

        # 4. Subtle Lane divider lines
        for divider_lane in [-0.5, 0.5]:
            top_x = center_x + divider_lane * (w_horizon / 3.0)
            bot_x = center_x + divider_lane * (w_bottom / 3.0)
            pygame.draw.line(self._screen, Palette.FLOOR_SHADOW, (top_x, horizon_y), (bot_x, bottom_y), 2)

        # 5. Destination (Ruang Dosen Door at the horizon)
        scale_y = screen_h / 720.0
        door_scale = (1.0 + (progress / 100.0) * 0.4) * scale_y
        dw, dh = int(70 * door_scale), int(90 * door_scale)
        dx = int(center_x - dw / 2)
        dy = int(horizon_y - dh + 4)

        door_rect = pygame.Rect(dx, dy, dw, dh)
        pygame.draw.rect(self._screen, (140, 82, 42), door_rect, border_radius=4)
        pygame.draw.rect(self._screen, Palette.CREAM_GOLD, door_rect, width=2, border_radius=4)

        # Door Sign
        sign_surf = self._font_tag.render("RUANG DOSEN", True, Palette.PURE_WHITE)
        sign_rect = sign_surf.get_rect(center=(int(center_x), dy - 12))
        pygame.draw.rect(self._screen, Palette.TEAL_OUTLINE, sign_rect.inflate(8, 4), border_radius=3)
        self._screen.blit(sign_surf, sign_rect)

    def draw_player(self, player: Player) -> None:
        """Renders the player character on their active lane."""
        _, screen_h, _, _, _, _, _ = self._get_geometry()
        scale_y = screen_h / 720.0
        px = self.get_lane_x(player.lane, player.y)
        py = self._logical_to_screen_y(player.y)
        pw = int(player.width * scale_y)
        ph = int(player.height * scale_y)

        # Shadow
        shadow_rect = pygame.Rect(int(px - pw * 0.46), int(py + ph - 4), int(pw * 0.92), int(12 * scale_y))
        pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

        # Character Body (Mahasiswa with backpack)
        body_color = (60, 180, 110)
        if player.has_speed_effect:
            body_color = (50, 255, 150) if player.is_buff else (255, 100, 100)

        # Torso
        char_rect = pygame.Rect(int(px - pw / 2), int(py), pw, ph)
        pygame.draw.rect(self._screen, body_color, char_rect, border_radius=8)
        pygame.draw.rect(self._screen, (240, 240, 255), char_rect, width=2, border_radius=8)

        # Backpack indicator on player's back
        pack_rect = pygame.Rect(int(px - pw * 0.3), int(py + ph * 0.18), int(pw * 0.6), int(ph * 0.4))
        pygame.draw.rect(self._screen, (40, 80, 160), pack_rect, border_radius=4)

        # Label "MAHASISWA"
        tag_surf = self._font_tag.render("MAHASISWA", True, (255, 255, 255))
        self._screen.blit(tag_surf, tag_surf.get_rect(center=(int(px), int(py - 12))))

    def draw_npc(self, npc: NPC) -> None:
        """Renders an NPC (Student / Professor) with perspective scale."""
        if not npc.is_active or npc.y < self._logical_horizon_y or npc.y > self._logical_bottom_y + 40:
            return

        _, screen_h, _, horizon_y, bottom_y, _, _ = self._get_geometry()
        scale_y = screen_h / 720.0
        nx = self.get_lane_x(npc.lane, npc.y)
        ny = self._logical_to_screen_y(npc.y)

        # Perspective scale factor (0.4 near horizon, 1.0 near bottom)
        t = max(0.4, min(1.0, (ny - horizon_y) / max(1.0, bottom_y - horizon_y)))

        if isinstance(npc, Professor) and self._dosen_frames:
            frame_idx = npc.frame_index % len(self._dosen_frames)
            sprite = self._dosen_frames[frame_idx]
            scaled_w = max(1, int(sprite.get_width() * t * scale_y))
            scaled_h = max(1, int(sprite.get_height() * t * scale_y))
            scaled = pygame.transform.scale(sprite, (scaled_w, scaled_h))

            blit_x = int(nx - scaled_w / 2)
            blit_y = int(ny - scaled_h + 10 * scale_y)

            shadow_rect = pygame.Rect(int(nx - scaled_w / 2), int(ny + 6 * scale_y), scaled_w, int(10 * t * scale_y))
            pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

            self._screen.blit(scaled, (blit_x, blit_y))
        else:
            w = int(npc.width * t * scale_y)
            h = int(npc.height * t * scale_y)

            shadow_rect = pygame.Rect(int(nx - w / 2), int(ny + h - 4), w, int(10 * t * scale_y))
            pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

            body_rect = pygame.Rect(int(nx - w / 2), int(ny), w, h)
            pygame.draw.rect(self._screen, npc.color, body_rect, border_radius=6)
            pygame.draw.rect(self._screen, (240, 240, 255), body_rect, width=2, border_radius=6)

        tag_text = "DOSEN" if isinstance(npc, Professor) else "MAHASISWA"
        tag_color = (255, 230, 100) if isinstance(npc, Professor) else (180, 220, 255)
        tag_surf = self._font_tag.render(tag_text, True, tag_color)
        self._screen.blit(tag_surf, tag_surf.get_rect(center=(int(nx), int(ny - 14))))

    def draw_powerup(self, powerup: PowerUp) -> None:
        """Renders SpeedBoost or SlowDown item."""
        if not powerup.is_active or powerup.y < self._logical_horizon_y or powerup.y > self._logical_bottom_y + 40:
            return

        _, screen_h, _, horizon_y, bottom_y, _, _ = self._get_geometry()
        scale_y = screen_h / 720.0
        x = self.get_lane_x(powerup.lane, powerup.y)
        y = self._logical_to_screen_y(powerup.y)
        t = max(0.4, min(1.0, (y - horizon_y) / max(1.0, bottom_y - horizon_y)))
        rad = max(4, int(powerup.radius * t * scale_y))

        pygame.draw.circle(self._screen, powerup.color, (int(x), int(y)), rad)
        pygame.draw.circle(self._screen, (255, 255, 255), (int(x), int(y)), rad, width=2)

        symbol = "⚡" if isinstance(powerup, SpeedBoost) else "🐢"
        sym_surf = self._font_tag.render(symbol, True, (255, 255, 255))
        self._screen.blit(sym_surf, sym_surf.get_rect(center=(int(x), int(y))))

