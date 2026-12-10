"""
CorridorView renders the 2D Forward Perspective campus corridor,
including 3 running lanes, converging walls, player, NPCs, and powerups.
"""

import math
from pathlib import Path
from typing import Dict, List, Tuple
import pygame
from PIL import Image, ImageSequence
from ..models.player import Player
from ..models.npc import NPC, Student, Professor
from ..models.powerup import PowerUp, SpeedBoost, SlowDown
from ..palette import Palette, load_pixel_font


class CorridorView:
    """
    Renders 2D Forward Perspective corridor runner with tiled floor.png perspective projection
    and animated Dosen sprite.
    """

    def __init__(self, screen: pygame.Surface):
        self._screen = screen
        self._font_title = load_pixel_font(16, bold=True)
        self._font_tag = load_pixel_font(12, bold=True)
        self._scroll_dist = 0.0
        self._floor_offset = 0.0

        # Logical corridor Y range (matches Game spawn & Player._y=580)
        self._logical_horizon_y = 140.0
        self._logical_bottom_y = 660.0

        assets_dir = Path(__file__).resolve().parent.parent.parent / "assets"

        # Load floor texture (256x512) + mipmaps for flicker-free perspective sampling
        self._floor_tex = None
        self._floor_mips: List[pygame.Surface] = []
        floor_path = assets_dir / "floor.png"
        if floor_path.exists():
            try:
                self._floor_tex = pygame.image.load(str(floor_path)).convert()
                self._floor_mips = self._build_mipmaps(self._floor_tex)
            except Exception:
                self._floor_tex = None

        # Load wall texture (512x256) + mirrored copy + mipmaps
        self._wall_tex_left = None
        self._wall_tex_right = None
        self._wall_left_mips: List[pygame.Surface] = []
        self._wall_right_mips: List[pygame.Surface] = []
        wall_path = assets_dir / "wall.png"
        if wall_path.exists():
            try:
                wall_surf = pygame.image.load(str(wall_path)).convert()
                self._wall_tex_left = wall_surf
                self._wall_tex_right = pygame.transform.flip(wall_surf, True, False)
                self._wall_left_mips = self._build_mipmaps(self._wall_tex_left)
                self._wall_right_mips = self._build_mipmaps(self._wall_tex_right)
            except Exception:
                self._wall_tex_left = None
                self._wall_tex_right = None

        # Cached 3D depth-fog & vignette overlay per screen size
        self._depth_overlay: pygame.Surface | None = None
        self._depth_overlay_size: Tuple[int, int] = (0, 0)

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

        # Load powerup chevron icons
        self._powerup_icons: Dict[str, pygame.Surface] = {}
        for key, fname in (("speed_up", "speed_up.png"), ("slow_down", "slow_down.png")):
            p = assets_dir / "powerups" / fname
            if p.exists():
                try:
                    self._powerup_icons[key] = pygame.image.load(str(p)).convert_alpha()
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

        # Load Dosen animated GIFs (Lecture1.gif & Lecture2.gif, fallback to static frames)
        self._lecture_anims: List[Tuple[List[pygame.Surface], List[float]]] = []
        for fname in ("Lecture1.gif", "Lecture2.gif"):
            frames, durs = self._load_gif_frames(assets_dir / fname)
            if frames:
                self._lecture_anims.append((frames, durs))
        self._lecture_anim_state: List[List[float]] = [[0, 0.0] for _ in self._lecture_anims]

        self._dosen_frames = []
        if not self._lecture_anims:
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

        # Load Mahasiswa NPC animated GIFs (playerFr1.gif & playerFr2.gif, fallback to mahasiswa.png)
        self._student_anims: List[Tuple[List[pygame.Surface], List[float]]] = []
        for fname in ("playerFr1.gif", "playerFr2.gif"):
            frames, durs = self._load_gif_frames(assets_dir / fname)
            if frames:
                self._student_anims.append((frames, durs))
        if not self._student_anims:
            mhs_path = assets_dir / "sprites" / "mahasiswa" / "mahasiswa.png"
            if mhs_path.exists():
                try:
                    self._student_anims.append(([pygame.image.load(str(mhs_path)).convert_alpha()], [0.2]))
                except Exception:
                    pass
        self._student_anim_state: List[List[float]] = [[0, 0.0] for _ in self._student_anims]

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
        """Maps logical Y (140..660) using true 1/z perspective matching the floor & walls."""
        _, _, _, horizon_y, bottom_y, w_horizon, w_bottom = self._get_geometry()
        u = (logical_y - self._logical_horizon_y) / (self._logical_bottom_y - self._logical_horizon_y)
        z_far = w_bottom / max(1.0, w_horizon)
        z_near = 1.0
        z = max(0.25, z_far + (z_near - z_far) * u)
        inv_z_far = 1.0 / z_far
        inv_z_near = 1.0 / z_near
        t_screen = ((1.0 / z) - inv_z_far) / max(1e-6, inv_z_near - inv_z_far)
        return horizon_y + t_screen * (bottom_y - horizon_y)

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
        wall_scroll = self._scroll_dist * (wall_z_scale / 110.0)

        # Left Wall: sx from 0 to int(x_far_l)
        if self._wall_left_mips and x_far_l > x_near_l:
            base_w, _ = self._wall_left_mips[0].get_size()
            span_x = x_far_l - x_near_l
            for sx in range(0, int(x_far_l), strip_w):
                u = (x_far_l - sx) / span_x
                u_next = (x_far_l - min(int(x_far_l), sx + strip_w)) / span_x
                y_bot = horizon_y + (bottom_y - horizon_y) * u
                y_top = y_top_far + (y_top_near - y_top_far) * u
                col_h = max(2, int(y_bot - y_top))

                inv_z = (1.0 / z_far) + (1.0 / z_near - 1.0 / z_far) * u
                inv_z_next = (1.0 / z_far) + (1.0 / z_near - 1.0 / z_far) * u_next
                z = 1.0 / max(0.08, inv_z)
                z_next = 1.0 / max(0.08, inv_z_next)
                d_tex = abs(z - z_next) * wall_z_scale

                mip = self._pick_mip(self._wall_left_mips, d_tex, strip_w)
                mw, mh = mip.get_size()
                tex_x = int(((z * wall_z_scale + wall_scroll) * (mw / base_w)) % mw)

                col_w = min(strip_w, int(x_far_l) - sx)
                if col_w <= 0:
                    continue
                src_rect = pygame.Rect(tex_x, 0, 1, mh)
                strip_surf = pygame.transform.scale(mip.subsurface(src_rect), (col_w, col_h))
                self._screen.blit(strip_surf, (sx, int(y_top)))

        # Right Wall: sx from int(x_far_r) to screen_w (mirrored texture)
        if self._wall_right_mips and x_near_r > x_far_r:
            base_w, _ = self._wall_right_mips[0].get_size()
            span_x = x_near_r - x_far_r
            for sx in range(int(x_far_r), screen_w, strip_w):
                u = (sx - x_far_r) / span_x
                u_next = (min(screen_w, sx + strip_w) - x_far_r) / span_x
                y_bot = horizon_y + (bottom_y - horizon_y) * u
                y_top = y_top_far + (y_top_near - y_top_far) * u
                col_h = max(2, int(y_bot - y_top))

                inv_z = (1.0 / z_far) + (1.0 / z_near - 1.0 / z_far) * u
                inv_z_next = (1.0 / z_far) + (1.0 / z_near - 1.0 / z_far) * u_next
                z = 1.0 / max(0.08, inv_z)
                z_next = 1.0 / max(0.08, inv_z_next)
                d_tex = abs(z_next - z) * wall_z_scale

                mip = self._pick_mip(self._wall_right_mips, d_tex, strip_w)
                mw, mh = mip.get_size()
                pos_m = ((z * wall_z_scale + wall_scroll) * (mw / base_w)) % mw
                tex_x = int((mw - 1 - pos_m) % mw)

                col_w = min(strip_w, screen_w - sx)
                if col_w <= 0:
                    continue
                src_rect = pygame.Rect(tex_x, 0, 1, mh)
                strip_surf = pygame.transform.scale(mip.subsurface(src_rect), (col_w, col_h))
                self._screen.blit(strip_surf, (sx, int(y_top)))

    @staticmethod
    def _build_mipmaps(surf: pygame.Surface) -> List[pygame.Surface]:
        """Builds 4 pre-filtered mipmap levels (1x, 1/2x, 1/4x, 1/8x) to prevent texture blinking."""
        mips = [surf]
        cur = surf
        for _ in range(3):
            w, h = cur.get_size()
            nw, nh = max(8, w // 2), max(8, h // 2)
            cur = pygame.transform.smoothscale(cur, (nw, nh))
            mips.append(cur)
        return mips

    @staticmethod
    def _pick_mip(mips: List[pygame.Surface], d_tex: float, step_px: float) -> pygame.Surface:
        ratio = d_tex / max(1.0, step_px)
        if ratio >= 6.0 and len(mips) > 3:
            return mips[3]
        if ratio >= 3.0 and len(mips) > 2:
            return mips[2]
        if ratio >= 1.5 and len(mips) > 1:
            return mips[1]
        return mips[0]

    def _draw_3d_ceiling(
        self,
        screen_w: int,
        screen_h: int,
        center_x: float,
        horizon_y: float,
        w_horizon: float,
        w_bottom: float,
        wall_h_far: float,
    ) -> None:
        """Draws a 3D perspective ceiling with recessed beams and receding overhead lights."""
        vp_y = horizon_y * 0.65
        y_top_far = horizon_y - wall_h_far
        y_top_near = vp_y + (y_top_far - vp_y) * (w_bottom / max(1.0, w_horizon))
        x_far_l = center_x - w_horizon / 2
        x_far_r = center_x + w_horizon / 2
        x_near_l = center_x - w_bottom / 2
        x_near_r = center_x + w_bottom / 2

        # Ceiling trapezoid
        pygame.draw.polygon(
            self._screen,
            (182, 196, 194),
            [(0, min(0, y_top_near)), (screen_w, min(0, y_top_near)), (x_far_r, y_top_far), (x_far_l, y_top_far)],
        )
        # Side ceiling bevel edges
        pygame.draw.line(self._screen, Palette.SLATE_FRAME, (x_far_l, y_top_far), (x_near_l, y_top_near), 2)
        pygame.draw.line(self._screen, Palette.SLATE_FRAME, (x_far_r, y_top_far), (x_near_r, y_top_near), 2)

        # Receding 3D ceiling ribs & fluorescent light panels synced with scroll
        z_far = w_bottom / max(1.0, w_horizon)
        phase = (self._scroll_dist * 0.008) % 1.0
        for i in range(6):
            # Exponential depth spacing for 3D perspective
            frac = ((i + (1.0 - phase)) / 6.0) ** 1.7
            if frac <= 0.03 or frac >= 1.0:
                continue
            y_rib = y_top_far * (1.0 - frac) + max(-40.0, y_top_near) * frac
            if y_rib < 0 or y_rib > y_top_far + 2:
                continue
            half_w = (w_horizon * 0.5) + (w_bottom * 0.5 - w_horizon * 0.5) * frac
            lx, rx = int(center_x - half_w), int(center_x + half_w)
            pygame.draw.line(self._screen, (148, 166, 168), (lx, int(y_rib)), (rx, int(y_rib)), max(1, int(2 * frac)))

            # Glowing light strip in center of ceiling bay
            lw = max(8, int(half_w * 0.42))
            lh = max(2, int(6 * frac))
            light_rect = pygame.Rect(int(center_x - lw // 2), int(y_rib - lh // 2), lw, lh)
            pygame.draw.rect(self._screen, Palette.SKY_WHITE, light_rect)

    def _draw_depth_fog(self, screen_w: int, screen_h: int, center_x: float, horizon_y: float, bottom_y: float, w_horizon: float, w_bottom: float) -> None:
        """Applies cached 3D depth fog near the horizon and corner AO along wall-floor seams."""
        if self._depth_overlay is None or self._depth_overlay_size != (screen_w, screen_h):
            ov = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
            # Horizon depth shadow band (darkens far walls & floor into vanishing point)
            fog_top = max(0, int(horizon_y - w_horizon * 0.52))
            fog_bot = min(screen_h, int(horizon_y + (bottom_y - horizon_y) * 0.48))
            for sy in range(fog_top, fog_bot):
                if sy < horizon_y:
                    dist = (horizon_y - sy) / max(1.0, horizon_y - fog_top)
                else:
                    dist = (sy - horizon_y) / max(1.0, fog_bot - horizon_y)
                alpha = int(105 * max(0.0, 1.0 - dist) ** 1.6)
                if alpha > 0:
                    pygame.draw.line(ov, (*Palette.DEEP_NIGHT, alpha), (0, sy), (screen_w, sy))

            # Subtle wall-floor corner ambient occlusion
            for off, alpha in ((0, 75), (4, 42), (9, 20)):
                pygame.draw.line(
                    ov,
                    (*Palette.DEEP_NIGHT, alpha),
                    (center_x - w_horizon / 2 + off, horizon_y),
                    (center_x - w_bottom / 2 + off * 2, bottom_y),
                    4,
                )
                pygame.draw.line(
                    ov,
                    (*Palette.DEEP_NIGHT, alpha),
                    (center_x + w_horizon / 2 - off, horizon_y),
                    (center_x + w_bottom / 2 - off * 2, bottom_y),
                    4,
                )

            self._depth_overlay = ov
            self._depth_overlay_size = (screen_w, screen_h)

        self._screen.blit(self._depth_overlay, (0, 0))

    def render_corridor(self, progress: float, dt: float, player_speed: float) -> None:
        """Draws 3D ceiling, converging walls (wall.png), perspective-mapped floor.png, and finish1/finish2 door."""
        screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom = self._get_geometry()

        # Advance continuous scroll distance (prevents wall/floor wrap desync blink)
        scroll_tex_h = self._floor_tex.get_height() if self._floor_tex is not None else 512
        self._scroll_dist += player_speed * dt * 0.45
        self._floor_offset = self._scroll_dist % scroll_tex_h
        self._update_player_anim(progress, dt)
        if dt > 0.0:
            for anims, states in (
                (self._lecture_anims, self._lecture_anim_state),
                (self._student_anims, self._student_anim_state),
            ):
                for (frames, durs), st in zip(anims, states):
                    if len(frames) > 1:
                        st[1] += dt
                        dur = durs[int(st[0]) % len(durs)]
                        if st[1] >= dur:
                            st[1] -= dur
                            st[0] = (int(st[0]) + 1) % len(frames)

        # 1. Ceiling / Back Wall (3D perspective ceiling + recessed lights)
        self._screen.fill((198, 210, 208))
        wall_h_far = w_horizon * 0.5
        self._draw_3d_ceiling(screen_w, screen_h, center_x, horizon_y, w_horizon, w_bottom, wall_h_far)

        # 2. Perspective-mapped Left & Right Walls (mipmapped)
        self._draw_perspective_walls(
            screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom, wall_h_far
        )

        # 3. Perspective-mapped Floor using mipmapped assets/floor.png
        floor_points = [
            (center_x - w_horizon / 2, horizon_y),
            (center_x + w_horizon / 2, horizon_y),
            (center_x + w_bottom / 2, bottom_y),
            (center_x - w_bottom / 2, bottom_y),
        ]
        pygame.draw.polygon(self._screen, Palette.FLOOR_MAIN, floor_points)

        if self._floor_mips:
            base_w, base_h = self._floor_mips[0].get_size()

            z_near = 1.0
            z_far = w_bottom / max(1.0, w_horizon)
            inv_z_far = 1.0 / z_far
            inv_z_near = 1.0 / z_near

            strip_h = 3
            y_start = int(horizon_y)
            y_end = int(bottom_y)
            span_y = max(1.0, bottom_y - horizon_y)

            for sy in range(y_start, y_end, strip_h):
                t = max(0.0, min(1.0, (sy - horizon_y) / span_y))
                t_next = max(0.0, min(1.0, (min(y_end, sy + strip_h) - horizon_y) / span_y))
                w_at_y = max(2, int(w_horizon + (w_bottom - w_horizon) * t))

                inv_z = inv_z_far + (inv_z_near - inv_z_far) * t
                inv_z_next = inv_z_far + (inv_z_near - inv_z_far) * t_next
                z = 1.0 / inv_z
                z_next = 1.0 / inv_z_next
                d_tex = abs(z - z_next) * 110.0

                mip = self._pick_mip(self._floor_mips, d_tex, strip_h)
                mw, mh = mip.get_size()
                tex_y = int(((z * 110.0 + self._scroll_dist) * (mh / base_h)) % mh)
                row_h = min(strip_h, y_end - sy)
                src_rect = pygame.Rect(0, tex_y, mw, 1)
                strip_surf = pygame.transform.scale(mip.subsurface(src_rect), (w_at_y, row_h))
                self._screen.blit(strip_surf, (int(center_x - w_at_y / 2), sy))

        # 3b. 3D Depth Fog & Wall-Floor Ambient Occlusion
        self._draw_depth_fog(screen_w, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom)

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
            # 1/z perspective door growth (slow far away, looms naturally as you approach)
            door_scale = (1.0 / (2.8 - 1.8 * approach))
            dw = max(2, int(full_dw * door_scale))
            dh = max(2, int(full_dh * door_scale))
            dx = int(center_x - dw / 2)
            dy = int(horizon_y - dh)

            fade_alpha = int(255 * min(1.0, (progress - 75.0) / 7.0))
            if self._finish_closed is not None and self._finish_open is not None:
                if progress < 88.0:
                    surf = pygame.transform.scale(self._finish_closed, (dw, dh))
                    surf.set_alpha(fade_alpha)
                    self._screen.blit(surf, (dx, dy))
                elif progress < 92.0:
                    # Smooth cross-fade from closed -> open door
                    open_ratio = (progress - 88.0) / 4.0
                    closed_s = pygame.transform.scale(self._finish_closed, (dw, dh))
                    open_s = pygame.transform.scale(self._finish_open, (dw, dh))
                    closed_s.set_alpha(int(fade_alpha * (1.0 - open_ratio)))
                    open_s.set_alpha(int(fade_alpha * open_ratio))
                    self._screen.blit(closed_s, (dx, dy))
                    self._screen.blit(open_s, (dx, dy))
                else:
                    surf = pygame.transform.scale(self._finish_open, (dw, dh))
                    surf.set_alpha(fade_alpha)
                    self._screen.blit(surf, (dx, dy))

                # Warm interior light spill onto corridor floor as door opens
                if progress >= 88.0:
                    spill_t = min(1.0, (progress - 88.0) / 6.0)
                    spill_h = max(8, int((bottom_y - horizon_y) * 0.24 * door_scale))
                    top_lw = max(4, int(dw * 0.22))
                    bot_lw = max(8, int(dw * 0.42))
                    spill_surf = pygame.Surface((bot_lw + 4, spill_h + 2), pygame.SRCALPHA)
                    cx_s = spill_surf.get_width() // 2
                    pygame.draw.polygon(
                        spill_surf,
                        (255, 244, 198, int(75 * spill_t)),
                        [(cx_s - top_lw // 2, 0), (cx_s + top_lw // 2, 0), (cx_s + bot_lw // 2, spill_h), (cx_s - bot_lw // 2, spill_h)],
                    )
                    self._screen.blit(spill_surf, (int(center_x - cx_s), int(horizon_y)))
            elif self._finish_open is not None or self._finish_closed is not None:
                tex = self._finish_open if (progress >= 90.0 and self._finish_open is not None) else self._finish_closed
                surf = pygame.transform.scale(tex, (dw, dh))
                surf.set_alpha(fade_alpha)
                self._screen.blit(surf, (dx, dy))
            else:
                door_rect = pygame.Rect(dx, dy, dw, dh)
                pygame.draw.rect(self._screen, (140, 82, 42), door_rect, border_radius=4)
                pygame.draw.rect(self._screen, Palette.CREAM_GOLD, door_rect, width=2, border_radius=4)

    def get_player_logical_pos(self, player: Player, progress: float) -> Tuple[float, float]:
        """Returns (logical_y, visual_lane) of the player, following finish-line run-up."""
        vis_lane = player.visual_lane
        if progress >= 90.0:
            finish_t = max(0.0, min(1.0, (progress - 90.0) / 10.0))
            ease_t = finish_t * finish_t * (3.0 - 2.0 * finish_t)
            logical_y = player.y + (self._logical_horizon_y - player.y) * finish_t
            lane_f = vis_lane + (1.0 - vis_lane) * ease_t
            return logical_y, lane_f
        return player.y, vis_lane

    def draw_player(self, player: Player, progress: float = 0.0) -> None:
        """Renders the animated player character, running toward the open door near 100%."""
        _, screen_h, center_x, horizon_y, bottom_y, w_horizon, w_bottom = self._get_geometry()
        scale_y = screen_h / 720.0

        vis_lane = player.visual_lane
        logical_y, lane_f = self.get_player_logical_pos(player, progress)
        feet_y = self._logical_to_screen_y(logical_y)
        t_pos = max(0.0, min(1.0, (feet_y - horizon_y) / max(1.0, bottom_y - horizon_y)))
        corridor_w = w_horizon + (w_bottom - w_horizon) * t_pos
        px = center_x + (lane_f - 1.0) * (corridor_w / 3.0)

        # Near finish (>= 90%), player runs forward in 1/z perspective toward the open door
        if progress >= 90.0:
            persp_t = max(0.28, 0.28 + 0.72 * t_pos)
            entry_alpha = int(255 * max(0.0, min(1.0, (100.0 - progress) / 2.0))) if progress >= 98.0 else 255
            lean_deg = 0.0
            hop_y = 0.0
        else:
            persp_t = 1.0
            entry_alpha = 255
            lane_diff = vis_lane - float(player.lane)
            lean_deg = max(-7.0, min(7.0, lane_diff * 10.0))
            hop_y = math.sin(min(1.0, abs(lane_diff)) * math.pi) * 5.0 * scale_y

        pw = int(player.width * scale_y * persp_t)
        ph = int(player.height * scale_y * persp_t)
        feet_yi = int(feet_y)

        frames, _ = self._player_anims.get(self._player_anim_state, ([], []))
        if frames:
            sprite = frames[self._player_anim_idx % len(frames)]
            sprite_scale = scale_y * 0.90 * persp_t
            sw = max(1, int(sprite.get_width() * sprite_scale))
            sh = max(1, int(sprite.get_height() * sprite_scale))
            scaled = pygame.transform.scale(sprite, (sw, sh))

            # Shadow directly under her shoes on the floor
            shadow_h = max(3, int(14 * scale_y * persp_t))
            shadow_rect = pygame.Rect(int(px - sw * 0.38), feet_yi - shadow_h // 2, int(sw * 0.76), shadow_h)
            shadow_surf = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(shadow_surf, (9, 20, 26, 150), (0, 0, shadow_rect.width, shadow_rect.height))
            self._screen.blit(shadow_surf, shadow_rect.topleft)

            # SpeedBuff / SlowDown ring at feet if active
            if player.has_speed_effect and progress < 90.0:
                ring_color = (50, 255, 150) if player.is_buff else (255, 90, 90)
                pygame.draw.ellipse(self._screen, ring_color, shadow_rect.inflate(10, 4), width=2)

            # playerRun/Start/Finish GIFs have ~20% transparent padding below the shoes
            bottom_pad = int(sh * 0.20)
            if abs(lean_deg) > 0.4:
                scaled = pygame.transform.rotate(scaled, lean_deg)
                blit_x = int(px - scaled.get_width() / 2)
                blit_y = int(feet_yi - scaled.get_height() + bottom_pad - hop_y)
            else:
                blit_x = int(px - sw / 2)
                blit_y = int(feet_yi - sh + bottom_pad - hop_y)
            if entry_alpha < 255:
                scaled.set_alpha(entry_alpha)
            self._screen.blit(scaled, (blit_x, blit_y))
            return

        # Fallback rectangle if GIFs missing
        shadow_rect = pygame.Rect(int(px - pw * 0.46), feet_yi - 6, int(pw * 0.92), int(12 * scale_y))
        pygame.draw.ellipse(self._screen, (12, 14, 22), shadow_rect)

        body_color = (60, 180, 110)
        if player.has_speed_effect:
            body_color = (50, 255, 150) if player.is_buff else (255, 100, 100)

        char_rect = pygame.Rect(int(px - pw / 2), feet_yi - ph, pw, ph)
        pygame.draw.rect(self._screen, body_color, char_rect, border_radius=8)
        pygame.draw.rect(self._screen, (240, 240, 255), char_rect, width=2, border_radius=8)

        pack_rect = pygame.Rect(int(px - pw * 0.3), char_rect.top + int(ph * 0.18), int(pw * 0.6), int(ph * 0.4))
        pygame.draw.rect(self._screen, (40, 80, 160), pack_rect, border_radius=4)

    def draw_npc(self, npc: NPC) -> None:
        """Renders an NPC (Student / Professor) with true perspective scale and grounded feet."""
        if not npc.is_active or npc.y < self._logical_horizon_y or npc.y > self._logical_bottom_y + 40:
            return

        _, screen_h, _, horizon_y, bottom_y, _, _ = self._get_geometry()
        scale_y = screen_h / 720.0
        nx = self.get_lane_x(npc.lane, npc.y)
        ny = self._logical_to_screen_y(npc.y)

        # True perspective scale factor (0.28 at horizon -> 1.0 at bottom)
        t_pos = max(0.0, min(1.0, (ny - horizon_y) / max(1.0, bottom_y - horizon_y)))
        t = 0.28 + 0.72 * t_pos

        sprite = None
        bottom_pad_ratio = 0.0
        top_pad_ratio = 0.0
        if isinstance(npc, Professor) and self._lecture_anims:
            v_idx = getattr(npc, "variant", 0) % len(self._lecture_anims)
            frames, _ = self._lecture_anims[v_idx]
            frame_idx = int(self._lecture_anim_state[v_idx][0]) % len(frames)
            sprite = frames[frame_idx]
            scaled_h = max(1, int(198 * t * scale_y))
            scaled_w = max(1, int(scaled_h * sprite.get_width() / max(1, sprite.get_height())))
            bottom_pad_ratio = 0.195
            top_pad_ratio = 0.11
        elif isinstance(npc, Professor) and self._dosen_frames:
            sprite = self._dosen_frames[npc.frame_index % len(self._dosen_frames)]
            scaled_w = max(1, int(sprite.get_width() * t * scale_y))
            scaled_h = max(1, int(sprite.get_height() * t * scale_y))
            bottom_pad_ratio = 0.03
        elif isinstance(npc, Student) and self._student_anims:
            v_idx = getattr(npc, "variant", 0) % len(self._student_anims)
            frames, _ = self._student_anims[v_idx]
            frame_idx = int(self._student_anim_state[v_idx][0]) % len(frames)
            sprite = frames[frame_idx]
            if sprite.get_height() >= 190:
                scaled_h = max(1, int(195 * t * scale_y))
                scaled_w = max(1, int(scaled_h * sprite.get_width() / max(1, sprite.get_height())))
                bottom_pad_ratio = 0.215
                top_pad_ratio = 0.19 if v_idx == 1 else 0.075
            else:
                scaled_h = max(1, int(155 * t * scale_y))
                scaled_w = max(1, int(scaled_h * sprite.get_width() / max(1, sprite.get_height())))

        if sprite is not None:
            scaled = pygame.transform.scale(sprite, (scaled_w, scaled_h))

            shadow_h = max(3, int(10 * t * scale_y))
            shadow_rect = pygame.Rect(int(nx - scaled_w * 0.42), int(ny - shadow_h // 2), int(scaled_w * 0.84), shadow_h)
            shadow_surf = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(shadow_surf, (9, 20, 26, 145), (0, 0, shadow_rect.width, shadow_rect.height))
            self._screen.blit(shadow_surf, shadow_rect.topleft)

            blit_x = int(nx - scaled_w / 2)
            blit_y = int(ny - scaled_h + int(scaled_h * bottom_pad_ratio))
            self._screen.blit(scaled, (blit_x, blit_y))
            head_y = blit_y + int(scaled_h * top_pad_ratio)
        else:
            w = max(8, int(npc.width * t * scale_y))
            h = max(16, int(npc.height * t * scale_y))

            shadow_h = max(3, int(10 * t * scale_y))
            shadow_rect = pygame.Rect(int(nx - w * 0.5), int(ny - shadow_h // 2), w, shadow_h)
            shadow_surf = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(shadow_surf, (9, 20, 26, 145), (0, 0, shadow_rect.width, shadow_rect.height))
            self._screen.blit(shadow_surf, shadow_rect.topleft)

            body_rect = pygame.Rect(int(nx - w / 2), int(ny - h), w, h)
            pygame.draw.rect(self._screen, npc.color, body_rect, border_radius=6)
            pygame.draw.rect(self._screen, (240, 240, 255), body_rect, width=2, border_radius=6)
            head_y = body_rect.top

        tag_text = "DOSEN" if isinstance(npc, Professor) else "MAHASISWA"
        tag_color = (255, 230, 100) if isinstance(npc, Professor) else (180, 220, 255)
        tag_surf = self._font_tag.render(tag_text, True, tag_color)
        self._screen.blit(tag_surf, tag_surf.get_rect(center=(int(nx), int(head_y - 12))))

    def draw_powerup(self, powerup: PowerUp) -> None:
        """Renders SpeedBoost or SlowDown item inside a glowing animated orb."""
        if not powerup.is_active or powerup.y < self._logical_horizon_y or powerup.y > self._logical_bottom_y + 40:
            return

        _, screen_h, _, horizon_y, bottom_y, _, _ = self._get_geometry()
        scale_y = screen_h / 720.0
        x = self.get_lane_x(powerup.lane, powerup.y)
        y = self._logical_to_screen_y(powerup.y)
        t_pos = max(0.0, min(1.0, (y - horizon_y) / max(1.0, bottom_y - horizon_y)))
        t = 0.28 + 0.72 * t_pos
        rad = max(10, int(powerup.radius * 1.6 * t * scale_y))

        # Floor shadow beneath hovering orb
        sh_w = max(10, int(rad * 1.3))
        sh_h = max(3, int(rad * 0.35))
        sh_surf = pygame.Surface((sh_w, sh_h), pygame.SRCALPHA)
        pygame.draw.ellipse(sh_surf, (9, 20, 26, 95), (0, 0, sh_w, sh_h))
        self._screen.blit(sh_surf, (int(x - sh_w // 2), int(y - sh_h // 2)))

        # Gentle floating & pulse animation above floor contact point
        ticks = pygame.time.get_ticks() * 0.006
        bob_y = math.sin(ticks + powerup.lane) * 4.0 * t * scale_y
        pulse = 0.88 + 0.12 * math.sin(ticks * 1.6 + powerup.lane)
        cx, cy = int(x), int(y - rad * 0.85 + bob_y)

        is_speed = isinstance(powerup, SpeedBoost)
        glow_rgb = (90, 235, 155) if is_speed else (235, 92, 102)
        ring_rgb = Palette.WIN_TEXT if is_speed else Palette.LOSE_TEXT

        # Subtle, highly-transparent layered orb aura so the icon stays crisp & appealing
        outer_r = max(14, int(rad * 1.65 * pulse))
        orb_surf = pygame.Surface((outer_r * 2 + 4, outer_r * 2 + 4), pygame.SRCALPHA)
        oc = outer_r + 2
        pygame.draw.circle(orb_surf, (*glow_rgb, 26), (oc, oc), outer_r)
        pygame.draw.circle(orb_surf, (*glow_rgb, 48), (oc, oc), max(8, int(rad * 1.25)))
        pygame.draw.circle(orb_surf, (*glow_rgb, 72), (oc, oc), rad)
        pygame.draw.circle(orb_surf, (*ring_rgb, 150), (oc, oc), rad, width=max(1, int(1.5 * t)))
        # Soft glass highlight arc
        spec_r = max(2, rad // 4)
        pygame.draw.circle(orb_surf, (255, 255, 255, 70), (oc - rad // 3, oc - rad // 3), spec_r)
        self._screen.blit(orb_surf, (cx - oc, cy - oc))

        icon_key = "speed_up" if is_speed else "slow_down"
        icon = self._powerup_icons.get(icon_key)
        if icon is not None:
            ih = max(14, int(rad * 1.48))
            iw = max(10, int(ih * icon.get_width() / max(1, icon.get_height())))
            scaled_icon = pygame.transform.smoothscale(icon, (iw, ih))
            self._screen.blit(scaled_icon, scaled_icon.get_rect(center=(cx, cy)))
        else:
            symbol = ">>" if is_speed else "<<"
            sym_surf = self._font_tag.render(symbol, True, (255, 255, 255))
            self._screen.blit(sym_surf, sym_surf.get_rect(center=(cx, cy)))

