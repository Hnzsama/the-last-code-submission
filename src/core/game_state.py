"""
GameState enumeration.
Matches UML diagram: MENU, PLAYING, QUIZ, GAME_OVER, WIN, plus HOW_TO_PLAY and PAUSE.
"""

from enum import Enum, auto


class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    QUIZ = auto()
    PAUSE = auto()
    HOW_TO_PLAY = auto()
    GAME_OVER = auto()
    WIN = auto()

