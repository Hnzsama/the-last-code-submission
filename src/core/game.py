"""
Main Game Controller Class.
Directly implements the UML Class Diagram:
- Player player
- List<NPC> npcs
- QuizManager quiz_manager
- GameState state
- __remaining_time
- __progress
- run(), update(), handle_input(), check_collision(), draw()
"""

from pathlib import Path
import random
import sys
import threading
from typing import List, Optional
import pygame

from .game_state import GameState
from ..models.player import Player
from ..models.npc import NPC, Student, Professor
from ..models.powerup import PowerUp, SpeedBoost, SlowDown
from ..models.quiz import QuizManager, Question, QuestionType
from ..services.ai_service import BaseAIService, OllamaAIService
from ..services.save_manager import SaveManager
from ..views.corridor_view import CorridorView
from ..views.quiz_view import QuizView
from ..views.hud_view import HUDView
from ..views.menu_view import MenuView
from ..views.intro_view import IntroView
from ..config import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    WINDOW_TITLE,
    FPS,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    AI_TIMEOUT_SECONDS,
    AI_ENABLED,
)


class Game:
    """
    Central Game Orchestrator matching UML Diagram.
    """

    TOTAL_DISTANCE_PX = 12000.0  # Distance to Lecturer's room

    def __init__(self):
        pygame.init()
        pygame.font.init()
        pygame.display.set_caption(WINDOW_TITLE)

        self._screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)
        self._clock = pygame.time.Clock()
        self._fps = FPS
        self._running = False

        # --- Attributes directly from UML Diagram ---
        self.state: GameState = GameState.MENU
        self._player: Player = Player(initial_lane=1, base_speed=300.0)
        self._npcs: List[NPC] = []
        self._powerups: List[PowerUp] = []

        # AI Service initialization
        self._ai_service: BaseAIService = OllamaAIService(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
            timeout=AI_TIMEOUT_SECONDS,
        )

        self.quiz_manager: QuizManager = QuizManager(ai_service=self._ai_service)

        # Encapsulated progress and timer
        self.__remaining_time: float = 60.0    # 60s deadline
        self.__progress: float = 0.0          # 0.0% to 100.0%

        # Views
        self._corridor_view = CorridorView(self._screen)
        self._quiz_view = QuizView(self._screen)
        self._hud_view = HUDView(self._screen)
        self._menu_view = MenuView(self._screen)
        self._intro_view = IntroView(self._screen)

        # Menu, Progress & Settings State (via SaveManager)
        self._save_manager = SaveManager(Path(__file__).resolve().parent.parent.parent / "save_data.json")
        self._menu_selected_index: int = 0
        self._selected_level: int = self._save_manager.last_played_level
        self._current_level: int = self._save_manager.last_played_level
        self._has_played: bool = self._save_manager.has_played
        self._unlocked_level: int = self._save_manager.unlocked_level
        self._intro_played: bool = self._save_manager.intro_played
        self._settings_selected_index: int = 0

        saved_settings = self._save_manager.settings
        self._deadline_options = [45, 60, 90]
        dl_val = saved_settings.get("deadline_seconds", 60)
        self._deadline_idx: int = self._deadline_options.index(dl_val) if dl_val in self._deadline_options else 1

        self._quiz_duration_options = [15, 20, 30]
        qd_val = saved_settings.get("quiz_duration", 15)
        self._quiz_duration_idx: int = self._quiz_duration_options.index(qd_val) if qd_val in self._quiz_duration_options else 0

        self._ai_enabled: bool = bool(saved_settings.get("ai_enabled", AI_ENABLED))
        if not self._ai_enabled:
            self.quiz_manager._ai_service = None

        # Fonts for overlays
        self._font_title = pygame.font.SysFont("sans-serif", 36, bold=True)
        self._font_sub = pygame.font.SysFont("sans-serif", 20)
        self._font_body = pygame.font.SysFont("sans-serif", 15)

        # Spawning timers
        self._spawn_timer: float = 0.0
        self._last_dt: float = 0.016
        self._game_over_reason: str = ""
        self._current_interact_source: str = "Dosen / Mahasiswa"

        # AI Health Cache
        self._ai_online: bool = False
        self._health_check_timer: float = 0.0
        self._check_ai_connectivity()

    @property
    def remaining_time(self) -> float:
        return self.__remaining_time

    @property
    def progress(self) -> float:
        return self.__progress

    def _check_ai_connectivity(self) -> None:
        """Asynchronously checks AI backend status."""
        def _ping():
            self._ai_online = self._ai_service.check_health()
        threading.Thread(target=_ping, daemon=True).start()

    def reset_game(self, level: Optional[int] = None) -> None:
        """Resets the game state for a new run at the given level (1..10)."""
        if level is not None:
            self._current_level = max(1, min(self._unlocked_level, int(level)))
        self._save_manager.record_attempt(self._current_level)
        self._has_played = self._save_manager.has_played
        self.TOTAL_DISTANCE_PX = 12000.0 + (self._current_level - 1) * 1500.0
        base_speed = 300.0 + (self._current_level - 1) * 12.0
        self._player = Player(initial_lane=1, base_speed=base_speed)
        self._npcs.clear()
        self._powerups.clear()
        self.__remaining_time = float(self._deadline_options[self._deadline_idx])
        self.__progress = 0.0
        self._spawn_timer = 0.0
        self._game_over_reason = ""
        self._corridor_view.reset_player_anim()
        self.quiz_manager.DEFAULT_QUIZ_DURATION = float(self._quiz_duration_options[self._quiz_duration_idx])
        self.state = GameState.PLAYING

    # --- Core Loop Methods from UML ---
    def run(self) -> None:
        """Main game loop."""
        self._running = True

        while self._running:
            dt = self._clock.tick(self._fps) / 1000.0

            # 1. Input
            self.handle_input()

            # 2. Logic Update
            self.update(dt)

            # 3. Render
            self.draw()

            pygame.display.flip()

        pygame.quit()
        sys.exit(0)

    def _activate_menu_option(self, key: str) -> None:
        """Executes the selected Main Menu action."""
        if key == "start":
            if not self._intro_played:
                self._intro_played = True
                self._save_manager.mark_intro_played()
                self._intro_view.reset()
                self.state = GameState.INTRO
            else:
                self.reset_game(level=1)
        elif key == "continue":
            if not self._has_played:
                return
            self._selected_level = min(self._selected_level, self._unlocked_level)
            self.state = GameState.LEVEL_SELECT
        elif key == "settings":
            self._settings_selected_index = 0
            self.state = GameState.SETTINGS
        elif key == "about":
            self.state = GameState.ABOUT
        elif key == "quit":
            self._running = False

    def _activate_settings_option(self, key: str) -> None:
        """Toggles or applies the selected Settings option."""
        if key == "deadline":
            self._deadline_idx = (self._deadline_idx + 1) % len(self._deadline_options)
        elif key == "quiz_timer":
            self._quiz_duration_idx = (self._quiz_duration_idx + 1) % len(self._quiz_duration_options)
            self.quiz_manager.DEFAULT_QUIZ_DURATION = float(self._quiz_duration_options[self._quiz_duration_idx])
        elif key == "ai_toggle":
            self._ai_enabled = not self._ai_enabled
            if self._ai_enabled:
                self.quiz_manager._ai_service = self._ai_service
                self._check_ai_connectivity()
            else:
                self.quiz_manager._ai_service = None
        elif key == "back":
            self.state = GameState.MENU
            return

        self._save_manager.update_settings(
            deadline_seconds=self._deadline_options[self._deadline_idx],
            quiz_duration=self._quiz_duration_options[self._quiz_duration_idx],
            ai_enabled=self._ai_enabled,
        )

    def handle_input(self) -> None:
        """Processes events based on current GameState."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
                return

            if event.type == pygame.VIDEORESIZE:
                self._screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                self._corridor_view._screen = self._screen
                self._quiz_view._screen = self._screen
                self._hud_view._screen = self._screen
                self._menu_view._screen = self._screen
                self._intro_view._screen = self._screen

            if event.type == pygame.MOUSEMOTION:
                if self.state == GameState.MENU:
                    for idx, (key, _) in enumerate(self._menu_view.MENU_OPTIONS):
                        if key == "continue" and not self._has_played:
                            continue
                        rect = self._menu_view.menu_rects.get(key)
                        if rect and rect.collidepoint(event.pos):
                            self._menu_selected_index = idx
                elif self.state == GameState.LEVEL_SELECT:
                    for lvl, rect in self._menu_view.level_rects.items():
                        if lvl <= self._unlocked_level and rect.collidepoint(event.pos):
                            self._selected_level = lvl
                elif self.state == GameState.LEVEL_SELECT:
                    if self._menu_view.back_rect.collidepoint(event.pos):
                        self.state = GameState.MENU
                    else:
                        for lvl, rect in self._menu_view.level_rects.items():
                            if lvl <= self._unlocked_level and rect.collidepoint(event.pos):
                                self._selected_level = lvl
                                self.reset_game(level=lvl)
                                break
                elif self.state == GameState.SETTINGS:
                    for idx, key in enumerate(["deadline", "quiz_timer", "ai_toggle", "back"]):
                        rect = self._menu_view.settings_rects.get(key)
                        if rect and rect.collidepoint(event.pos):
                            self._settings_selected_index = idx

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == GameState.MENU:
                    for key, _ in self._menu_view.MENU_OPTIONS:
                        rect = self._menu_view.menu_rects.get(key)
                        if rect and rect.collidepoint(event.pos):
                            self._activate_menu_option(key)
                            break
                elif self.state == GameState.LEVEL_SELECT:
                    for lvl, rect in self._menu_view.level_rects.items():
                        if rect.collidepoint(event.pos):
                            self._selected_level = lvl
                elif self.state == GameState.LEVEL_SELECT:
                    if self._menu_view.back_rect.collidepoint(event.pos):
                        self.state = GameState.MENU
                    else:
                        for lvl, rect in self._menu_view.level_rects.items():
                            if lvl <= self._unlocked_level and rect.collidepoint(event.pos):
                                self._selected_level = lvl
                                self.reset_game(level=lvl)
                                break
                elif self.state == GameState.SETTINGS:
                    for key in ["deadline", "quiz_timer", "ai_toggle", "back"]:
                        rect = self._menu_view.settings_rects.get(key)
                        if rect and rect.collidepoint(event.pos):
                            self._activate_settings_option(key)
                            break
                elif self.state == GameState.ABOUT:
                    if self._menu_view.back_rect.collidepoint(event.pos):
                        self.state = GameState.MENU
                elif self.state == GameState.INTRO:
                    self.reset_game()

            if event.type == pygame.KEYDOWN:
                # --- State: MENU ---
                if self.state == GameState.MENU:
                    num_opts = len(self._menu_view.MENU_OPTIONS)
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self._menu_selected_index = (self._menu_selected_index - 1) % num_opts
                        if self._menu_view.MENU_OPTIONS[self._menu_selected_index][0] == "continue" and not self._has_played:
                            self._menu_selected_index = (self._menu_selected_index - 1) % num_opts
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self._menu_selected_index = (self._menu_selected_index + 1) % num_opts
                        if self._menu_view.MENU_OPTIONS[self._menu_selected_index][0] == "continue" and not self._has_played:
                            self._menu_selected_index = (self._menu_selected_index + 1) % num_opts
                    elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        key = self._menu_view.MENU_OPTIONS[self._menu_selected_index][0]
                        self._activate_menu_option(key)
                    elif event.key == pygame.K_1:
                        self._activate_menu_option("start")
                    elif event.key == pygame.K_2:
                        self._activate_menu_option("continue")
                    elif event.key == pygame.K_3:
                        self._activate_menu_option("settings")
                    elif event.key == pygame.K_4:
                        self._activate_menu_option("about")
                    elif event.key in (pygame.K_5, pygame.K_ESCAPE):
                        self._activate_menu_option("quit")
                    elif event.key == pygame.K_h:
                        self.state = GameState.HOW_TO_PLAY

                # --- State: LEVEL_SELECT (Continue 1..10) ---
                elif self.state == GameState.LEVEL_SELECT:
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        self._selected_level = self._unlocked_level if self._selected_level <= 1 else self._selected_level - 1
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self._selected_level = 1 if self._selected_level >= self._unlocked_level else self._selected_level + 1
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        cand = self._selected_level - 5
                        if 1 <= cand <= self._unlocked_level:
                            self._selected_level = cand
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        cand = self._selected_level + 5
                        if 1 <= cand <= self._unlocked_level:
                            self._selected_level = cand
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if self._selected_level <= self._unlocked_level:
                            self.reset_game(level=self._selected_level)
                    elif event.key == pygame.K_ESCAPE:
                        self.state = GameState.MENU

                # --- State: SETTINGS ---
                elif self.state == GameState.LEVEL_SELECT:
                    for lvl, rect in self._menu_view.level_rects.items():
                        if rect.collidepoint(event.pos):
                            self._selected_level = lvl
                elif self.state == GameState.LEVEL_SELECT:
                    if self._menu_view.back_rect.collidepoint(event.pos):
                        self.state = GameState.MENU
                    else:
                        for lvl, rect in self._menu_view.level_rects.items():
                            if lvl <= self._unlocked_level and rect.collidepoint(event.pos):
                                self._selected_level = lvl
                                self.reset_game(level=lvl)
                                break
                elif self.state == GameState.SETTINGS:
                    setting_keys = ["deadline", "quiz_timer", "ai_toggle", "back"]
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self._settings_selected_index = (self._settings_selected_index - 1) % len(setting_keys)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self._settings_selected_index = (self._settings_selected_index + 1) % len(setting_keys)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_RIGHT, pygame.K_d):
                        self._activate_settings_option(setting_keys[self._settings_selected_index])
                    elif event.key == pygame.K_ESCAPE:
                        self.state = GameState.MENU

                # --- State: ABOUT / HOW TO PLAY ---
                elif self.state in (GameState.ABOUT, GameState.HOW_TO_PLAY):
                    if event.key in (pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_RETURN):
                        self.state = GameState.MENU

                # --- State: INTRO (Comic Cutscene) ---
                elif self.state == GameState.INTRO:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                        self.reset_game()

                # --- State: PLAYING ---
                elif self.state == GameState.PLAYING:
                    if event.key in (pygame.K_a, pygame.K_LEFT):
                        self._player.move_left()
                    elif event.key in (pygame.K_d, pygame.K_RIGHT):
                        self._player.move_right()
                    elif event.key == pygame.K_p:
                        self.state = GameState.PAUSE

                # --- State: PAUSE ---
                elif self.state == GameState.PAUSE:
                    if event.key in (pygame.K_p, pygame.K_SPACE, pygame.K_ESCAPE):
                        self.state = GameState.PLAYING

                # --- State: QUIZ (Challenge Mode) ---
                elif self.state == GameState.QUIZ:
                    # Answering options: 1, 2, 3, or 4
                    choice = None
                    if event.key == pygame.K_1:
                        choice = 0
                    elif event.key == pygame.K_2:
                        choice = 1
                    elif event.key == pygame.K_3:
                        choice = 2
                    elif event.key == pygame.K_4:
                        choice = 3

                    if choice is not None:
                        is_correct = self.quiz_manager.check_answer(choice)
                        self._save_manager.record_quiz(is_correct)
                        if is_correct:
                            self._player.add_score(100)
                            # Resume running!
                            self.state = GameState.PLAYING
                        else:
                            # Wrong answer -> Game Over
                            self._game_over_reason = "Jawaban kuis salah! Tugas gagal dikumpulkan tepat waktu."
                            self.state = GameState.GAME_OVER

                # --- State: GAME_OVER / WIN ---
                elif self.state in (GameState.GAME_OVER, GameState.WIN):
                    if event.key == pygame.K_r:
                        self.reset_game()
                    elif event.key == pygame.K_m:
                        self.state = GameState.MENU
                    elif event.key == pygame.K_ESCAPE:
                        self._running = False

    def update(self, dt: float = 0.016) -> None:
        """Updates game world according to active state."""
        self._last_dt = dt
        # Periodic AI ping
        self._health_check_timer += dt
        if self._health_check_timer >= 6.0:
            self._health_check_timer = 0.0
            if self._ai_enabled:
                self._check_ai_connectivity()

        if self.state in (GameState.MENU, GameState.LEVEL_SELECT, GameState.SETTINGS, GameState.ABOUT):
            self._menu_view.update(dt)

        if self.state == GameState.INTRO:
            if self._intro_view.update(dt):
                self.reset_game(level=1)
            return

        if self.state == GameState.PLAYING:
            # 1. Update Deadline Timer
            self.__remaining_time -= dt
            if self.__remaining_time <= 0:
                self.__remaining_time = 0.0
                self._game_over_reason = "Waktu habis! Batas deadline pengumpulan tugas telah lewat."
                self.state = GameState.GAME_OVER
                return

            # 2. Update Progress towards Ruang Dosen
            self._player.update(dt)
            dist_covered = self._player.speed * dt
            self.__progress += (dist_covered / self.TOTAL_DISTANCE_PX) * 100.0

            if self.__progress >= 100.0:
                self.__progress = 100.0
                # Destination Reached! Record win & unlock next level
                self._save_manager.record_win(
                    level=self._current_level,
                    score=self._player.get_score(),
                    time_left=self.__remaining_time,
                )
                self._unlocked_level = self._save_manager.unlocked_level
                self.state = GameState.WIN
                return

            # 3. Spawn Obstacles (NPCs and PowerUps) until final approach
            self._spawn_timer += dt
            if self._spawn_timer >= 1.6:
                self._spawn_timer = 0.0
                if self.__progress < 88.0:
                    self._spawn_corridor_item()

            # 4. Update NPCs & PowerUps
            for npc in self._npcs:
                npc.update(dt)
            for p in self._powerups:
                p.update(dt)

            # Clean off-screen objects
            self._npcs = [npc for npc in self._npcs if npc.is_active and npc.y <= 700]
            self._powerups = [p for p in self._powerups if p.is_active and p.y <= 700]

            # 5. Check Collisions
            self.check_collision()

        elif self.state == GameState.QUIZ:
            # Countdown quiz timer
            self.quiz_manager.update_timer(dt)
            if self.quiz_manager.is_time_up:
                self._game_over_reason = "Waktu menjawab kuis habis! Dosen meninggalkan ruangan."
                self.state = GameState.GAME_OVER

    def _spawn_corridor_item(self) -> None:
        """Spawns an NPC or PowerUp at a random lane near the horizon."""
        lane = random.randint(0, 2)
        horizon_y = 150.0

        roll = random.random()
        if roll < 0.40:
            # Spawn Student (Kuis Dasar)
            self._npcs.append(Student(lane=lane, y=horizon_y, speed=210.0))
        elif roll < 0.70:
            # Spawn Professor (Kuis Lanjutan / Ngoding)
            self._npcs.append(Professor(lane=lane, y=horizon_y, speed=190.0))
        elif roll < 0.85:
            # Spawn SpeedBoost
            self._powerups.append(SpeedBoost(lane=lane, y=horizon_y, speed=250.0))
        else:
            # Spawn SlowDown
            self._powerups.append(SlowDown(lane=lane, y=horizon_y, speed=250.0))

    def check_collision(self) -> None:
        """
        Collision detection between Player, NPCs, and PowerUps.
        Executes polymorphic interactions:
        - npc.interact(quiz_manager)
        - powerup.apply_effect(player)
        """
        player_y = self._player.y
        hit_range_y = 38.0

        # Check collision with NPCs
        for npc in self._npcs:
            if npc.is_active and npc.lane == self._player.lane:
                if abs(npc.y - player_y) < hit_range_y:
                    self._current_interact_source = f"{npc.name} ({npc.role})"
                    # Polymorphic interaction!
                    npc.interact(self.quiz_manager)
                    self.state = GameState.QUIZ
                    return

        # Check collision with PowerUps
        for p in self._powerups:
            if p.is_active and p.lane == self._player.lane:
                if abs(p.y - player_y) < hit_range_y:
                    # Polymorphic application of effect!
                    p.apply_effect(self._player)
                    self._player.add_score(25)

    def draw(self) -> None:
        """Renders game visuals according to the current state."""
        # In PLAYING, QUIZ, or PAUSE, render corridor background and objects
        if self.state in (GameState.PLAYING, GameState.QUIZ, GameState.PAUSE):
            is_active_play = self.state == GameState.PLAYING
            self._corridor_view.render_corridor(
                progress=self.__progress,
                dt=self._last_dt if is_active_play else 0.0,
                player_speed=self._player.speed if is_active_play else 0.0,
            )

            # Draw PowerUps
            for p in self._powerups:
                self._corridor_view.draw_powerup(p)

            # Draw NPCs
            for npc in self._npcs:
                self._corridor_view.draw_npc(npc)

            # Draw Player
            self._corridor_view.draw_player(self._player, self.__progress)

            # Draw HUD
            self._hud_view.draw_hud(
                player=self._player,
                remaining_time=self.__remaining_time,
                progress=self.__progress,
                ai_online=self._ai_online,
                ai_model=getattr(self._ai_service, "model_name", "AI"),
                fps=self._clock.get_fps(),
            )

            # Overlay: Quiz Modal
            if self.state == GameState.QUIZ and self.quiz_manager.current_question:
                self._quiz_view.draw_quiz_modal(
                    question=self.quiz_manager.current_question,
                    quiz_timer=self.quiz_manager.quiz_timer,
                    quiz_duration=self.quiz_manager.quiz_duration,
                    interact_source_name=self._current_interact_source,
                )

            # Overlay: Pause Banner
            elif self.state == GameState.PAUSE:
                self._draw_pause_screen()

        elif self.state == GameState.MENU:
            self._menu_view.draw_main_menu(
                selected_index=self._menu_selected_index,
                has_played=self._has_played,
                ai_online=self._ai_online,
                ai_model=getattr(self._ai_service, "model_name", "qwen3:4b"),
            )

        elif self.state == GameState.LEVEL_SELECT:
            self._menu_view.draw_level_select(
                selected_level=self._selected_level,
                unlocked_level=self._unlocked_level,
                level_records=self._save_manager.levels,
            )

        elif self.state == GameState.INTRO:
            self._intro_view.draw()

        elif self.state == GameState.SETTINGS:
            self._menu_view.draw_settings(
                selected_index=self._settings_selected_index,
                deadline_seconds=self._deadline_options[self._deadline_idx],
                quiz_duration=self._quiz_duration_options[self._quiz_duration_idx],
                ai_enabled=self._ai_enabled,
                ai_online=self._ai_online,
            )

        elif self.state == GameState.ABOUT:
            self._menu_view.draw_about(
                ai_model=getattr(self._ai_service, "model_name", "qwen3:4b"),
            )

        elif self.state == GameState.HOW_TO_PLAY:
            self._draw_how_to_play_screen()

        elif self.state == GameState.GAME_OVER:
            self._draw_game_over_screen()

        elif self.state == GameState.WIN:
            self._draw_win_screen()

    # --- Overlay Renderers ---
    def _draw_menu_screen(self) -> None:
        w, h = self._screen.get_width(), self._screen.get_height()
        self._screen.fill((20, 24, 38))

        # Title
        t_surf = self._font_title.render("🏃 KAMPUS RUNNER: DEADLINE TUGAS", True, (100, 200, 255))
        self._screen.blit(t_surf, t_surf.get_rect(center=(w // 2, h // 2 - 130)))

        sub_surf = self._font_sub.render("2D Forward Perspective Runner (PBO & Ollama AI Quiz)", True, (255, 215, 0))
        self._screen.blit(sub_surf, sub_surf.get_rect(center=(w // 2, h // 2 - 80)))

        # Card info
        card_rect = pygame.Rect(w // 2 - 280, h // 2 - 40, 560, 110)
        pygame.draw.rect(self._screen, (28, 34, 54), card_rect, border_radius=8)
        pygame.draw.rect(self._screen, (70, 85, 130), card_rect, width=1, border_radius=8)

        ai_label = f"🧠 AI Model: {getattr(self._ai_service, 'model_name', 'qwen3:4b')} | Status: {'● Online' if self._ai_online else '○ Offline (Fallback Aktif)'}"
        self._screen.blit(self._font_body.render(ai_label, True, (90, 230, 150) if self._ai_online else (255, 140, 90)), (card_rect.x + 20, card_rect.y + 15))
        self._screen.blit(self._font_body.render("Tipe Soal: Pilihan Ganda • Pemahaman Konsep • Literally Ngoding", True, (220, 225, 240)), (card_rect.x + 20, card_rect.y + 45))
        self._screen.blit(self._font_body.render("Berlari menuju ruang dosen sebelum waktu deadline berakhir!", True, (170, 180, 205)), (card_rect.x + 20, card_rect.y + 75))

        # Buttons
        p_surf = self._font_sub.render("Tekan [ SPACE / ENTER ] untuk Mulai Berlari", True, (255, 255, 255))
        self._screen.blit(p_surf, p_surf.get_rect(center=(w // 2, h // 2 + 120)))

        h_surf = self._font_body.render("Tekan [ H ] untuk Cara Bermain   |   [ ESC ] Keluar", True, (150, 160, 190))
        self._screen.blit(h_surf, h_surf.get_rect(center=(w // 2, h // 2 + 165)))

    def _draw_how_to_play_screen(self) -> None:
        w, h = self._screen.get_width(), self._screen.get_height()
        self._screen.fill((18, 22, 34))

        title = self._font_title.render("📖 CARA BERMAIN & KONSEP PBO", True, (255, 215, 0))
        self._screen.blit(title, title.get_rect(center=(w // 2, 80)))

        lines = [
            "1. Kontrol: Gunakan tombol [A] / [◀] dan [D] / [▶] untuk berpindah di antara 3 jalur.",
            "2. Tujuan: Capai progress 100% (Ruang Dosen) sebelum timer Deadline (60 detik) habis.",
            "3. Rintangan NPC (Polymorphism):",
            "   - Mahasiswa: Menabrak akan memicu Kuis Dasar (Algoritma & Konsep OOP).",
            "   - Dosen (Prof. Budi): Menabrak akan memicu Kuis Lanjutan / Literally Ngoding.",
            "4. PowerUp (Polymorphism):",
            "   - SpeedBoost (⚡ Hijau): Meningkatkan kecepatan lari sementara.",
            "   - SlowDown (🐢 Merah): Mengurangi kecepatan lari sementara.",
            "5. AI Evaluator (Ollama qwen3:4b):",
            "   - Menghasilkan soal secara otomatis via /api/chat dalam format JSON ultra-fast.",
            "   - Jawaban BENAR: Menambah +100 Skor & melanjutkan lari.",
            "   - Jawaban SALAH atau WAKTU KUIS HABIS: Game Over!",
        ]

        cur_y = 140
        for line in lines:
            color = (255, 220, 120) if line.startswith(("1.", "2.", "3.", "4.", "5.")) else (210, 220, 240)
            surf = self._font_body.render(line, True, color)
            self._screen.blit(surf, (100, cur_y))
            cur_y += 32

        back_surf = self._font_sub.render("Tekan [ SPACE ] atau [ ESC ] untuk Kembali ke Menu", True, (100, 200, 255))
        self._screen.blit(back_surf, back_surf.get_rect(center=(w // 2, h - 70)))

    def _draw_pause_screen(self) -> None:
        w, h = self._screen.get_width(), self._screen.get_height()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((10, 12, 20, 180))
        self._screen.blit(overlay, (0, 0))

        p_surf = self._font_title.render("⏸️ PERMAINAN DIHENTIKAN (PAUSE)", True, (255, 215, 0))
        self._screen.blit(p_surf, p_surf.get_rect(center=(w // 2, h // 2 - 20)))

        c_surf = self._font_sub.render("Tekan [ P ] atau [ SPACE ] untuk Melanjutkan", True, (255, 255, 255))
        self._screen.blit(c_surf, c_surf.get_rect(center=(w // 2, h // 2 + 30)))

    def _draw_game_over_screen(self) -> None:
        w, h = self._screen.get_width(), self._screen.get_height()
        self._screen.fill((28, 14, 20))

        title = self._font_title.render("💀 GAME OVER", True, (255, 80, 80))
        self._screen.blit(title, title.get_rect(center=(w // 2, h // 2 - 100)))

        reason_surf = self._font_sub.render(self._game_over_reason, True, (255, 180, 180))
        self._screen.blit(reason_surf, reason_surf.get_rect(center=(w // 2, h // 2 - 40)))

        score_text = f"Total Skor: {self._player.get_score()}  |  Progress: {int(self.__progress)}%"
        score_surf = self._font_sub.render(score_text, True, (255, 215, 0))
        self._screen.blit(score_surf, score_surf.get_rect(center=(w // 2, h // 2 + 10)))

        retry_surf = self._font_body.render("Tekan [ R ] untuk Coba Lagi   |   [ M ] Kembali ke Menu", True, (230, 230, 240))
        self._screen.blit(retry_surf, retry_surf.get_rect(center=(w // 2, h // 2 + 80)))

    def _draw_win_screen(self) -> None:
        w, h = self._screen.get_width(), self._screen.get_height()
        self._screen.fill((16, 32, 24))

        title = self._font_title.render("🎉 TUGAS BERHASIL DIKUMPULKAN!", True, (80, 240, 140))
        self._screen.blit(title, title.get_rect(center=(w // 2, h // 2 - 100)))

        sub = self._font_sub.render("Selamat! Anda berhasil mencapai Ruang Dosen tepat waktu!", True, (220, 255, 230))
        self._screen.blit(sub, sub.get_rect(center=(w // 2, h // 2 - 45)))

        stats_text = f"Skor Akhir: {self._player.get_score()}  |  Sisa Waktu: {self.__remaining_time:.1f}s"
        stats_surf = self._font_sub.render(stats_text, True, (255, 215, 0))
        self._screen.blit(stats_surf, stats_surf.get_rect(center=(w // 2, h // 2 + 10)))

        action_surf = self._font_body.render("Tekan [ R ] untuk Main Lagi   |   [ M ] Kembali ke Menu", True, (230, 230, 240))
        self._screen.blit(action_surf, action_surf.get_rect(center=(w // 2, h // 2 + 80)))

