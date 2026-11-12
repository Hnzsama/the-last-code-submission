"""
Main Entry Point for the Campus Runner Pygame Educational Game.
Demonstrates OOP (Encapsulation, Inheritance, Polymorphism) and Ollama AI Integration.
"""

from src.core.game import Game


def main() -> None:
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
