"""
Configuration module for the game.
Loads environment variables and defines game constants.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)

# Display Settings
WINDOW_TITLE = os.getenv("GAME_TITLE", "Realm of PBO - Pygame & AI")
SCREEN_WIDTH = int(os.getenv("SCREEN_WIDTH", 1024))
SCREEN_HEIGHT = int(os.getenv("SCREEN_HEIGHT", 720))
FPS = int(os.getenv("FPS", 60))

# AI Service Settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")
AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", 15))
AI_ENABLED = os.getenv("AI_ENABLED", "true").lower() in ("true", "1", "yes")

# Color Palette (Theme)
COLOR_BACKGROUND = (26, 27, 38)      # Dark Tokyo Night
COLOR_GROUND = (36, 40, 59)          # Slightly lighter surface
COLOR_GRID = (41, 46, 66)            # Grid line color
COLOR_WHITE = (240, 240, 245)
COLOR_BLACK = (15, 15, 20)
COLOR_PRIMARY = (122, 162, 247)      # Blue
COLOR_ACCENT = (187, 154, 247)       # Purple
COLOR_PLAYER = (158, 206, 106)       # Soft Green
COLOR_NPC = (224, 175, 104)          # Warm Amber
COLOR_PANEL_BG = (22, 22, 30, 220)   # Semi-transparent dark
COLOR_BORDER = (86, 95, 137)
COLOR_TEXT = (192, 202, 245)
COLOR_TEXT_MUTED = (120, 126, 160)
COLOR_ALERT = (247, 118, 142)        # Red / warning
COLOR_SUCCESS = (115, 218, 202)      # Teal / success

