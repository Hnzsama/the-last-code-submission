"""
GameState enumeration.
Matches UML diagram: MENU, PLAYING, QUIZ, GAME_OVER, WIN, plus HOW_TO_PLAY and PAUSE.
"""

from enum import Enum, auto


class GameState(Enum):
    MENU = auto()
    LEVEL_SELECT = auto()
    INTRO = auto()
    PLAYING = auto()
    QUIZ = auto()
    PAUSE = auto()
    HOW_TO_PLAY = auto()
    SETTINGS = auto()
    ABOUT = auto()
    GAME_OVER = auto()
    WIN = auto()

