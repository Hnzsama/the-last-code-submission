"""
Main Entry Point for the Pygame PBO Game with Ollama AI Service.
"""

from src.core.engine import GameEngine
from src.controllers.states.menu_state import MenuState
from src.controllers.states.play_state import PlayState


def main() -> None:
    # 1. Initialize Engine
    engine = GameEngine()

    # 2. Setup States
    play_state = PlayState(
        state_machine=engine.state_machine,
        ai_service=engine.ai_service,
        screen=engine.screen,
    )

    def start_game():
        engine.state_machine.change_state(play_state)

    menu_state = MenuState(
        state_machine=engine.state_machine,
        on_start_callback=start_game,
    )

    # 3. Start at MenuState
    engine.state_machine.change_state(menu_state)

    # 4. Run Main Game Loop
    engine.run()


if __name__ == "__main__":
    main()
