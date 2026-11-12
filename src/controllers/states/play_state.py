"""
PlayState coordinates the active gameplay.
Acts as Controller in the MVC pattern:
- Updates Models (World, Player, NPCs)
- Interacts with Services (Ollama AIService)
- Instructs Views to render (GameView, HUDView, DialogueView)
"""

import threading
import pygame
from ...core.state_machine import State, StateMachine
from ...models.world import World
from ...models.player import Player
from ...models.npc import NPC
from ...views.game_view import GameView
from ...views.hud_view import HUDView
from ...views.dialogue_view import DialogueView
from ...controllers.input_controller import InputController
from ...services.ai_service import BaseAIService
from ...config import SCREEN_WIDTH, SCREEN_HEIGHT


class PlayState(State):
    """
    Main gameplay state.
    """

    def __init__(self, state_machine: StateMachine, ai_service: BaseAIService, screen: pygame.Surface):
        super().__init__(state_machine)
        self._ai_service = ai_service
        self._screen = screen

        # 1. Models setup
        self._world = World(SCREEN_WIDTH, SCREEN_HEIGHT)
        self._player = Player(x=SCREEN_WIDTH // 2 - 18, y=SCREEN_HEIGHT // 2 - 18, name="Player")
        self._world.player = self._player

        # Add NPCs with distinct AI personalities to demonstrate OOP versatility
        self._npc_sage = NPC(
            x=240,
            y=260,
            name="Eldrin",
            role="Village Elder",
            personality="Wise, mystical, philosophical, gives poetic advice about the digital realm",
            color=(224, 175, 104),
        )
        self._npc_rogue = NPC(
            x=740,
            y=380,
            name="Lyra",
            role="Rogue Scout",
            personality="Witty, energetic, sarcastic, expert on monsters and hidden treasures",
            color=(187, 154, 247),
        )

        self._world.add_entity(self._npc_sage)
        self._world.add_entity(self._npc_rogue)

        # 2. Controllers & Views setup
        self._input_controller = InputController(self._player)
        self._game_view = GameView(screen)
        self._hud_view = HUDView(screen)
        self._dialogue_view = DialogueView(screen)

        # 3. Dialogue & UI State
        self._active_npc: NPC | None = None
        self._is_dialogue_open = False
        self._is_typing = False
        self._custom_input_text = ""
        self._current_fps = 60.0

        # AI Health Cache
        self._ai_online = False
        self._health_check_timer = 0.0
        self._refresh_ai_health()

    def _refresh_ai_health(self) -> None:
        """Asynchronously checks AI backend status so game loop doesn't block."""
        def _check():
            self._ai_online = self._ai_service.check_health()

        threading.Thread(target=_check, daemon=True).start()

    def enter(self) -> None:
        pass

    def exit(self) -> None:
        self._is_dialogue_open = False

    def handle_event(self, event: pygame.event.Event) -> None:
        nearby_npc = self._world.get_nearby_npc(self._player)

        # In Dialogue Mode
        if self._is_dialogue_open and self._active_npc:
            if self._is_typing:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        if self._custom_input_text.strip():
                            self._send_ai_query(self._custom_input_text.strip())
                            self._custom_input_text = ""
                        self._is_typing = False
                    elif event.key == pygame.K_ESCAPE:
                        self._is_typing = False
                    elif event.key == pygame.K_BACKSPACE:
                        self._custom_input_text = self._custom_input_text[:-1]
                elif event.type == pygame.TEXTINPUT:
                    if len(self._custom_input_text) < 70:
                        self._custom_input_text += event.text
            else:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE or event.key == pygame.K_e:
                        self._close_dialogue()
                    elif event.key == pygame.K_1:
                        self._send_ai_query(f"Hello {self._active_npc.name}, who are you and what is your purpose?")
                    elif event.key == pygame.K_2:
                        self._send_ai_query("Do you have any mission, quest, or warning for an adventurer like me?")
                    elif event.key == pygame.K_3:
                        self._send_ai_query("Tell me secret lore or advice about surviving in this digital world.")
                    elif event.key == pygame.K_t:
                        self._is_typing = True
                        self._custom_input_text = ""
            return

        # Exploration Mode (Dialogue not open)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_e and nearby_npc:
                self._open_dialogue(nearby_npc)

    def _open_dialogue(self, npc: NPC) -> None:
        self._active_npc = npc
        self._is_dialogue_open = True
        self._player.set_move_direction(0, 0)

    def _close_dialogue(self) -> None:
        self._is_dialogue_open = False
        self._is_typing = False
        self._active_npc = None

    def _send_ai_query(self, prompt: str) -> None:
        """Dispatches prompt to AIService in the background."""
        if not self._active_npc:
            return

        target_npc = self._active_npc
        system_prompt = target_npc.build_system_prompt()

        def _on_success(response: str):
            target_npc.current_dialogue = response

        def _on_error(error_msg: str):
            target_npc.current_dialogue = (
                f"[AI Offline]: {error_msg}\n"
                f"(Make sure Ollama is running at {getattr(self._ai_service, 'base_url', 'http://localhost:11434')})"
            )

        self._ai_service.request_dialogue_async(
            prompt=prompt,
            system_prompt=system_prompt,
            on_success=_on_success,
            on_error=_on_error,
        )

    def update(self, dt: float) -> None:
        # Check AI health periodically every 8 seconds
        self._health_check_timer += dt
        if self._health_check_timer >= 8.0:
            self._health_check_timer = 0.0
            self._refresh_ai_health()

        # Update player input only when not in dialogue
        if not self._is_dialogue_open:
            self._input_controller.update()
        else:
            self._player.set_move_direction(0, 0)

        # Polymorphic update of world entities
        self._world.update(dt)

    def render(self, screen: pygame.Surface) -> None:
        nearby_npc = self._world.get_nearby_npc(self._player)

        # 1. World & Entities
        self._game_view.draw_world(self._world, active_interact_target=(nearby_npc is not None))

        # 2. HUD
        prompt_hint = f"Press [E] to talk with {nearby_npc.name}" if (nearby_npc and not self._is_dialogue_open) else None
        model_name = getattr(self._ai_service, "model_name", "AI")
        self._hud_view.draw_hud(
            player=self._player,
            fps=self._current_fps,
            ai_online=self._ai_online,
            ai_model=model_name,
            interaction_prompt=prompt_hint,
        )

        # 3. Dialogue View
        if self._is_dialogue_open and self._active_npc:
            last_err = getattr(self._ai_service, "last_error", None)
            self._dialogue_view.draw_dialogue_box(
                npc=self._active_npc,
                is_ai_loading=self._ai_service.is_loading,
                last_error=last_err,
                custom_input_text=self._custom_input_text,
                is_typing=self._is_typing,
            )
