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
from ..views.corridor_view import CorridorView
from ..views.quiz_view import QuizView
from ..views.hud_view import HUDView
from ..config import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    WINDOW_TITLE,
    FPS,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    AI_TIMEOUT_SECONDS,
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

        self._screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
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

        # Fonts for overlays
        self._font_title = pygame.font.SysFont("sans-serif", 36, bold=True)
        self._font_sub = pygame.font.SysFont("sans-serif", 20)
        self._font_body = pygame.font.SysFont("sans-serif", 15)

        # Spawning timers
        self._spawn_timer: float = 0.0
        self._game_over_reason: str = ""
        self._current_interact_source: str = "Dosen / Mahasiswa"

        # AI Health Cache
        self._ai_online: bool = False
        self._health_check_timer: float = 0.0
        self._check_ai_connectivity()

        # Start background pre-fetching of AI questions
        self._prefetch_ai_questions()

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

    def _prefetch_ai_questions(self) -> None:
        """Pre-fetches questions in the background using the fast JSON Ollama prompt."""
        def _fetch():
            for q_type, cat in [("pilihan_ganda", "dasar"), ("pemahaman", "dasar"), ("ngoding", "lanjutan")]:
                self._ai_service.fetch_question_async(
                    category=cat,
                    question_type=q_type,
                    on_success=lambda q: self.quiz_manager.queue_ai_question(q),
                    on_error=None,
                )
        threading.Thread(target=_fetch, daemon=True).start()

    def reset_game(self) -> None:
        """Resets the game state for a new run."""
        self._player = Player(initial_lane=1, base_speed=300.0)
        self._npcs.clear()
        self._powerups.clear()
        self.__remaining_time = 60.0
        self.__progress = 0.0
        self._spawn_timer = 0.0
        self._game_over_reason = ""
        self.state = GameState.PLAYING
        self._prefetch_ai_questions()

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

    def handle_input(self) -> None:
        """Processes events based on current GameState."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
                return

            if event.type == pygame.KEYDOWN:
                # --- State: MENU ---
                if self.state == GameState.MENU:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.reset_game()
                    elif event.key == pygame.K_h:
                        self.state = GameState.HOW_TO_PLAY
                    elif event.key == pygame.K_ESCAPE:
                        self._running = False

                # --- State: HOW TO PLAY ---
                elif self.state == GameState.HOW_TO_PLAY:
                    if event.key in (pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_RETURN):
                        self.state = GameState.MENU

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
                        if is_correct:
                            self._player.add_score(100)
                            # Resume running!
                            self.state = GameState.PLAYING
                            # Trigger pre-fetch of next fresh AI question
                            self._prefetch_ai_questions()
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
        # Periodic AI ping
        self._health_check_timer += dt
        if self._health_check_timer >= 6.0:
            self._health_check_timer = 0.0
            self._check_ai_connectivity()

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
                # Destination Reached!
                self.state = GameState.WIN
                return

            # 3. Spawn Obstacles (NPCs and PowerUps)
            self._spawn_timer += dt
            if self._spawn_timer >= 1.6:
                self._spawn_timer = 0.0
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
            self._corridor_view.render_corridor(
                progress=self.__progress,
                dt=0.016,
                player_speed=self._player.speed,
            )

            # Draw PowerUps
            for p in self._powerups:
                self._corridor_view.draw_powerup(p)

            # Draw NPCs
            for npc in self._npcs:
                self._corridor_view.draw_npc(npc)

            # Draw Player
            self._corridor_view.draw_player(self._player)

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
            self._draw_menu_screen()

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

