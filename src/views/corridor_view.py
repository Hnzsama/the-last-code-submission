"""
CorridorView renders the 2D Forward Perspective campus corridor,
including 3 running lanes, converging walls, player, NPCs, and powerups.
"""

from pathlib import Path
from typing import Dict, List, Tuple
import pygame
from PIL import Image, ImageSequence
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

        # Load wall texture (512x256) + mirrored copy for right wall
        self._wall_tex_left = None
        self._wall_tex_right = None
        wall_path = assets_dir / "wall.png"
        if wall_path.exists():
            try:
                wall_surf = pygame.image.load(str(wall_path)).convert()
                self._wall_tex_left = wall_surf
                self._wall_tex_right = pygame.transform.flip(wall_surf, True, False)
            except Exception:
                self._wall_tex_left = None
                self._wall_tex_right = None

        # Load finish door textures (finish1 = closed, finish2 = open)
        self._finish_closed = None
        self._finish_open = None
        f1_path = assets_dir / "finish1.png"
        f2_path = assets_dir / "finish2.png"
        if f1_path.exists():
            try:
                self._finish_closed = pygame.image.load(str(f1_path)).convert()
            except Exception:
                pass
        if f2_path.exists():
            try:
                self._finish_open = pygame.image.load(str(f2_path)).convert()
            except Exception:
                pass

        # Load animated player GIFs (start, run, finish)
        self._player_anims: Dict[str, Tuple[List[pygame.Surface], List[float]]] = {
            "start": self._load_gif_frames(assets_dir / "player" / "playerStart.gif"),
            "run": self._load_gif_frames(assets_dir / "player" / "playerRun.gif"),
            "finish": self._load_gif_frames(assets_dir / "player" / "playerFinish.gif"),
        }
        self._player_anim_state: str = "start"
        self._player_anim_idx: int = 0
        self._player_anim_timer: float = 0.0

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

    @staticmethod
    def _load_gif_frames(gif_path: Path) -> Tuple[List[pygame.Surface], List[float]]:
        """Loads all RGBA frames and frame durations (seconds) from a GIF file."""
        frames: List[pygame.Surface] = []
        durations: List[float] = []
        if not gif_path.exists():
            return frames, durations
        try:
            with Image.open(gif_path) as im:
                for frame in ImageSequence.Iterator(im):
                    rgba = frame.convert("RGBA")
                    surf = pygame.image.fromstring(rgba.tobytes(), rgba.size, "RGBA").convert_alpha()
                    frames.append(surf)
                    durations.append(max(0.03, frame.info.get("duration", 100) / 1000.0))
        except Exception:
            frames.clear()
            durations.clear()
        return frames, durations

    def reset_player_anim(self) -> None:
        """Resets player animation to playerStart.gif at the start of a run."""
        self._player_anim_state = "start" if self._player_anims["start"][0] else "run"
        self._player_anim_idx = 0
        self._player_anim_timer = 0.0

    def _update_player_anim(self, progress: float, dt: float) -> None:
        """Advances player GIF animation (start -> run -> finish)."""
        if dt <= 0.0:
            return

        if progress >= 90.0 and self._player_anims["finish"][0]:
            if self._player_anim_state != "finish":
                self._player_anim_state = "finish"
                self._player_anim_idx = 0
                self._player_anim_timer = 0.0

        frames, durations = self._player_anims.get(self._player_anim_state, ([], []))
        if not frames:
            return

        self._player_anim_timer += dt
        cur_dur = durations[self._player_anim_idx]
        if self._player_anim_timer >= cur_dur:
            self._player_anim_timer -= cur_dur
            if self._player_anim_state == "start":
                if self._player_anim_idx + 1 < len(frames):
                    self._player_anim_idx += 1
                else:
                    # Transition from playerStart -> playerRun
                    self._player_anim_state = "run"
                    self._player_anim_idx = 0
                    self._player_anim_timer = 0.0
            else:
                self._player_anim_idx = (self._player_anim_idx + 1) % len(frames)

    def _get_geometry(self) -> tuple:
        """Returns (screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom)."""
        screen_w, screen_h = self._screen.get_size()
        center_x = screen_w / 2.0
        horizon_y = max(160.0, screen_h * 0.25)
        bottom_y = float(screen_h)
        w_horizon = screen_w * 0.20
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

    def _draw_perspective_walls(
        self,
        screen_w: int,
        screen_h: int,
        center_x: float,
        horizon_y: float,
        bottom_y: float,
        w_horizon: float,
        w_bottom: float,
        wall_h_far: float,
    ) -> None:
        """Renders left and right corridor walls using 1/z perspective strips from wall.png."""
        x_far_l = center_x - w_horizon / 2.0
        x_far_r = center_x + w_horizon / 2.0
        x_near_l = center_x - w_bottom / 2.0
        x_near_r = center_x + w_bottom / 2.0

        # Single true 1-point perspective vanishing point (center_x, vp_y)
        # where the floor-wall edges intersect
        vp_y = horizon_y - (bottom_y - horizon_y) * w_horizon / max(1.0, w_bottom - w_horizon)
        y_top_far = horizon_y - wall_h_far
        # Wall top edge radiates from (center_x, vp_y) through (x_far, y_top_far)
        y_top_near = vp_y + (y_top_far - vp_y) * (w_bottom / max(1.0, w_horizon))

        # Fallback solid wall polygons
        pygame.draw.polygon(
            self._screen,
            Palette.TEAL_DARK,
            [(0, 0), (x_far_l, y_top_far), (x_far_l, horizon_y), (x_near_l, bottom_y), (0, screen_h)],
        )
        pygame.draw.polygon(
            self._screen,
            Palette.TEAL_DARK,
            [(screen_w, 0), (x_far_r, y_top_far), (x_far_r, horizon_y), (x_near_r, bottom_y), (screen_w, screen_h)],
        )

        strip_w = 2
        z_far = w_bottom / max(1.0, w_horizon)
        z_near = 1.0
        wall_z_scale = 300.0
        wall_scroll = self._floor_offset * (wall_z_scale / 110.0)

        # Left Wall: sx from 0 to int(x_far_l)
        if self._wall_tex_left is not None and x_far_l > x_near_l:
            tex_w, tex_h = self._wall_tex_left.get_size()
            span_x = x_far_l - x_near_l
            for sx in range(0, int(x_far_l), strip_w):
                # u=0 at x_far_l (horizon), u=1 at x_near_l (bottom), u>1 towards x=0
                u = (x_far_l - sx) / span_x
                y_bot = horizon_y + (bottom_y - horizon_y) * u
                y_top = y_top_far + (y_top_near - y_top_far) * u
                col_h = max(2, int(y_bot - y_top))

                # 1/z depth along wall
                inv_z = (1.0 / z_far) + (1.0 / z_near - 1.0 / z_far) * u
                z = 1.0 / max(0.08, inv_z)
                tex_x = int((z * wall_z_scale + wall_scroll) % tex_w)

                col_w = min(strip_w, int(x_far_l) - sx)
                if col_w <= 0:
                    continue
                src_rect = pygame.Rect(tex_x, 0, 1, tex_h)
                strip_surf = pygame.transform.scale(self._wall_tex_left.subsurface(src_rect), (col_w, col_h))
                self._screen.blit(strip_surf, (sx, int(y_top)))

        # Right Wall: sx from int(x_far_r) to screen_w (mirrored texture)
        if self._wall_tex_right is not None and x_near_r > x_far_r:
            tex_w, tex_h = self._wall_tex_right.get_size()
            span_x = x_near_r - x_far_r
            for sx in range(int(x_far_r), screen_w, strip_w):
                u = (sx - x_far_r) / span_x
                y_bot = horizon_y + (bottom_y - horizon_y) * u
                y_top = y_top_far + (y_top_near - y_top_far) * u
                col_h = max(2, int(y_bot - y_top))

                inv_z = (1.0 / z_far) + (1.0 / z_near - 1.0 / z_far) * u
                z = 1.0 / max(0.08, inv_z)
                tex_x = int((tex_w - 1 - ((z * wall_z_scale + wall_scroll) % tex_w)) % tex_w)

                col_w = min(strip_w, screen_w - sx)
                if col_w <= 0:
                    continue
                src_rect = pygame.Rect(tex_x, 0, 1, tex_h)
                strip_surf = pygame.transform.scale(self._wall_tex_right.subsurface(src_rect), (col_w, col_h))
                self._screen.blit(strip_surf, (sx, int(y_top)))

    def render_corridor(self, progress: float, dt: float, player_speed: float) -> None:
        """Draws converging walls (wall.png), perspective-mapped floor.png, and finish1/finish2 door."""
        screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom = self._get_geometry()

        # Advance scroll offset & player animation only while moving
        scroll_tex_h = self._floor_tex.get_height() if self._floor_tex is not None else 512
        self._floor_offset = (self._floor_offset + player_speed * dt * 0.45) % scroll_tex_h
        self._update_player_anim(progress, dt)

        # 1. Ceiling / Back Wall
        self._screen.fill((221, 228, 220))  # Matches top ceiling tone of wall.png & finish1/2.png

        # Wall height at horizon matches 2:1 aspect of finish1/finish2.png (512x256)
        wall_h_far = w_horizon * 0.5

        # 2. Perspective-mapped Left & Right Walls
        self._draw_perspective_walls(
            screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom, wall_h_far
        )

        # 3. Perspective-mapped Floor using assets/floor.png
        floor_points = [
            (center_x - w_horizon / 2, horizon_y),
            (center_x + w_horizon / 2, horizon_y),
            (center_x + w_bottom / 2, bottom_y),
            (center_x - w_bottom / 2, bottom_y),
        ]
        pygame.draw.polygon(self._screen, Palette.FLOOR_MAIN, floor_points)

        if self._floor_tex is not None:
            tex_w, tex_h = self._floor_tex.get_size()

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

        # 4. Wall-to-floor baseboard trim lines
        pygame.draw.line(
            self._screen,
            Palette.SLATE_FRAME,
            (center_x - w_horizon / 2, horizon_y),
            (center_x - w_bottom / 2, bottom_y),
            2,
        )
        pygame.draw.line(
            self._screen,
            Palette.SLATE_FRAME,
            (center_x + w_horizon / 2, horizon_y),
            (center_x + w_bottom / 2, bottom_y),
            2,
        )

        # 5. Subtle Lane divider lines
        for divider_lane in [-0.5, 0.5]:
            top_x = center_x + divider_lane * (w_horizon / 3.0)
            bot_x = center_x + divider_lane * (w_bottom / 3.0)
            pygame.draw.line(self._screen, Palette.FLOOR_SHADOW, (top_x, horizon_y), (bot_x, bottom_y), 2)

        # 6. Deep Continuing Corridor Vanishing Point / Approaching Finish Door
        full_dw = max(2, int(w_horizon))
        full_dh = max(2, int(wall_h_far))
        full_dx = int(center_x - full_dw / 2)
        full_dy = int(horizon_y - full_dh)

        # Compute inner corridor rectangle using the EXACT same vanishing point (center_x, vp_y)
        # so there is zero perspective kink at horizon_y!
        vp_y = horizon_y - (bottom_y - horizon_y) * w_horizon / max(1.0, w_bottom - w_horizon)
        deep_ratio = 0.42
        deep_w = max(4, int(full_dw * deep_ratio))
        deep_x = int(center_x - deep_w / 2)
        deep_y = int(vp_y + (full_dy - vp_y) * deep_ratio)
        deep_bot = int(vp_y + (horizon_y - vp_y) * deep_ratio)
        deep_h = max(2, deep_bot - deep_y)

        # Inner ceiling
        pygame.draw.polygon(
            self._screen,
            (176, 186, 182),
            [(full_dx, full_dy), (full_dx + full_dw, full_dy), (deep_x + deep_w, deep_y), (deep_x, deep_y)],
        )
        # Inner left & right walls
        pygame.draw.polygon(
            self._screen,
            (142, 158, 156),
            [(full_dx, full_dy), (deep_x, deep_y), (deep_x, deep_bot), (full_dx, horizon_y)],
        )
        pygame.draw.polygon(
            self._screen,
            (142, 158, 156),
            [(full_dx + full_dw, full_dy), (deep_x + deep_w, deep_y), (deep_x + deep_w, deep_bot), (full_dx + full_dw, horizon_y)],
        )
        # Inner floor continuation
        pygame.draw.polygon(
            self._screen,
            (122, 140, 146),
            [(deep_x, deep_bot), (deep_x + deep_w, deep_bot), (full_dx + full_dw, horizon_y), (full_dx, horizon_y)],
        )
        # Inner lane lines continuing straight toward (center_x, vp_y)
        for dl in [-0.5, 0.5]:
            ix_top = center_x + dl * (deep_w / 3.0)
            ix_bot = center_x + dl * (full_dw / 3.0)
            pygame.draw.line(self._screen, (96, 114, 122), (ix_top, deep_bot), (ix_bot, horizon_y), 1)
        # Deepest vanishing-point shadow core
        pygame.draw.rect(self._screen, (62, 82, 90), (deep_x, deep_y, deep_w, deep_h))
        # Soft atmospheric depth haze over the distant corridor
        mist_surf = pygame.Surface((full_dw, full_dh), pygame.SRCALPHA)
        mist_surf.fill((110, 130, 134, 70))
        self._screen.blit(mist_surf, (full_dx, full_dy))

        if progress >= 75.0:
            approach = max(0.0, min(1.0, (progress - 75.0) / 25.0))
            door_scale = 0.35 + 0.65 * approach
            dw = max(2, int(full_dw * door_scale))
            dh = max(2, int(full_dh * door_scale))
            dx = int(center_x - dw / 2)
            dy = int(horizon_y - dh)

            finish_tex = self._finish_open if (progress >= 90.0 and self._finish_open is not None) else self._finish_closed
            if finish_tex is not None:
                scaled_finish = pygame.transform.scale(finish_tex, (dw, dh))
                # Fade in smoothly as it emerges from the horizon mist (75% -> 82%)
                fade_alpha = int(255 * min(1.0, (progress - 75.0) / 7.0))
                scaled_finish.set_alpha(fade_alpha)
                self._screen.blit(scaled_finish, (dx, dy))
            else:
                door_rect = pygame.Rect(dx, dy, dw, dh)
                pygame.draw.rect(self._screen, (140, 82, 42), door_rect, border_radius=4)
                pygame.draw.rect(self._screen, Palette.CREAM_GOLD, door_rect, width=2, border_radius=4)

    def draw_player(self, player: Player, progress: float = 0.0) -> None:
        """Renders the animated player character, running toward the open door near 100%."""
        _, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom = self._get_geometry()
        scale_y = screen_h / 720.0

        # Near finish (>= 90%), player runs forward toward the open Ruang Dosen door at the horizon
        if progress >= 90.0:
            finish_t = max(0.0, min(1.0, (progress - 90.0) / 10.0))
            logical_y = player.y + (self._logical_horizon_y + 30.0 - player.y) * finish_t
            py = self._logical_to_screen_y(logical_y)
            persp_t = max(0.28, min(1.0, (py - horizon_y) / max(1.0, bottom_y - horizon_y)))
            corridor_w = w_horizon + (w_bottom - w_horizon) * max(0.0, min(1.0, (py - horizon_y) / max(1.0, bottom_y - horizon_y)))
            # Smoothly steer from current lane toward center door (lane 1)
            lane_f = player.lane + (1.0 - player.lane) * finish_t
            px = center_x + (lane_f - 1.0) * (corridor_w / 3.0)
        else:
            persp_t = 1.0
            px = self.get_lane_x(player.lane, player.y)
            py = self._logical_to_screen_y(player.y)

        pw = int(player.width * scale_y * persp_t)
        ph = int(player.height * scale_y * persp_t)
        feet_y = int(py + ph)

        frames, _ = self._player_anims.get(self._player_anim_state, ([], []))
        if frames:
            sprite = frames[self._player_anim_idx % len(frames)]
            sprite_scale = scale_y * 0.85 * persp_t
            sw = max(1, int(sprite.get_width() * sprite_scale))
            sh = max(1, int(sprite.get_height() * sprite_scale))
            scaled = pygame.transform.scale(sprite, (sw, sh))

            # Shadow at feet
            shadow_rect = pygame.Rect(int(px - sw * 0.42), feet_y - int(6 * scale_y * persp_t), int(sw * 0.84), max(2, int(14 * scale_y * persp_t)))
            pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

            # SpeedBuff / SlowDown ring at feet if active
            if player.has_speed_effect and progress < 90.0:
                ring_color = (50, 255, 150) if player.is_buff else (255, 90, 90)
                pygame.draw.ellipse(self._screen, ring_color, shadow_rect.inflate(8, 4), width=2)

            blit_x = int(px - sw / 2)
            blit_y = int(feet_y - sh + 16 * scale_y * persp_t)
            self._screen.blit(scaled, (blit_x, blit_y))

            tag_surf = self._font_tag.render("MAHASISWA", True, (255, 255, 255))
            self._screen.blit(tag_surf, tag_surf.get_rect(center=(int(px), int(blit_y - 10))))
            return

        # Fallback rectangle if GIFs missing
        shadow_rect = pygame.Rect(int(px - pw * 0.46), int(py + ph - 4), int(pw * 0.92), int(12 * scale_y))
        pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

        body_color = (60, 180, 110)
        if player.has_speed_effect:
            body_color = (50, 255, 150) if player.is_buff else (255, 100, 100)

        char_rect = pygame.Rect(int(px - pw / 2), int(py), pw, ph)
        pygame.draw.rect(self._screen, body_color, char_rect, border_radius=8)
        pygame.draw.rect(self._screen, (240, 240, 255), char_rect, width=2, border_radius=8)

        pack_rect = pygame.Rect(int(px - pw * 0.3), int(py + ph * 0.18), int(pw * 0.6), int(ph * 0.4))
        pygame.draw.rect(self._screen, (40, 80, 160), pack_rect, border_radius=4)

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

