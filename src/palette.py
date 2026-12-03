"""
Color Palette module for The Last Code Submissions.
Extracted from game pixel-art assets:
- assets/floor.png
- assets/menu_bg.gif
- assets/start_scene.png
"""

from pathlib import Path
from typing import Tuple
import pygame

RGB = Tuple[int, int, int]
RGBA = Tuple[int, int, int, int]

_PIXELIFY_FONT = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "PixelifySans.ttf"
_PIXEL_FONT_REG = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "Silkscreen-Regular.ttf"
_PIXEL_FONT_BOLD = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "Silkscreen-Bold.ttf"
_GEIST_FONT_PATH = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "GeistPixel-Regular-VariableFont_ELSH.ttf"


def load_pixel_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Loads Google Fonts Pixelify Sans (readable pixel font) with Silkscreen/GeistPixel fallback."""
    font_path = _PIXELIFY_FONT
    if not font_path.exists():
        font_path = _PIXEL_FONT_BOLD if (bold and _PIXEL_FONT_BOLD.exists()) else _PIXEL_FONT_REG
    if not font_path.exists():
        font_path = _GEIST_FONT_PATH
    if font_path.exists():
        try:
            f = pygame.font.Font(str(font_path), size)
            f.set_bold(bold)
            return f
        except Exception:
            pass
    return pygame.font.SysFont("consolas,couriernew", size, bold=bold)


class Palette:
    """Centralized RGB & RGBA color palette derived from game assets."""

    # --- Deep Slate & Teal (Walls, Shadows, Dark Panels) ---
    DEEP_NIGHT: RGB = (9, 32, 42)         # #09202A - Deepest room shadow
    NAVY_DARK: RGB = (17, 37, 54)         # #112536 - Dark navy (start_scene)
    TEAL_DARK: RGB = (24, 53, 62)         # #18353E - Primary dark teal wall
    TEAL_OUTLINE: RGB = (15, 33, 39)      # #0F2127 - Crisp pixel outline
    TEAL_MID: RGB = (29, 49, 55)          # #1D3137 - Mid dark teal
    SLATE_DARK: RGB = (40, 59, 69)        # #283B45 - Dark slate-blue
    SLATE_TEAL: RGB = (50, 76, 81)        # #324C51 - Window frame / desk teal
    SLATE_FRAME: RGB = (53, 81, 87)       # #355157 - Desk & window mullion
    CHARCOAL: RGB = (48, 47, 53)          # #302F35 - Charcoal grey

    # --- Steel Blue & Cool Grey (Floor, UI Windows, Accents) ---
    STEEL_BLUE: RGB = (76, 127, 163)      # #4C7FA3 - Monitor & OS titlebar
    COBALT_BLUE: RGB = (26, 108, 183)     # #1A6CB7 - Bright screen blue
    STEEL_LIGHT: RGB = (119, 163, 193)    # #77A3C1 - Window bevel & highlight
    STEEL_GREY: RGB = (126, 141, 155)     # #7E8D9B - Muted steel grey
    FLOOR_SHADOW: RGB = (118, 144, 154)   # #76909A - Floor tile grout/shadow
    FLOOR_MID: RGB = (145, 166, 171)      # #91A6AB - Floor tile midtone
    FLOOR_MAIN: RGB = (162, 179, 183)     # #A2B3B7 - Primary corridor floor
    FLOOR_HIGHLIGHT: RGB = (182, 194, 197)  # #B6C2C5 - Floor tile highlight

    # --- Light Surfaces & Highlights (Window Sky, OS Panel, Text) ---
    SAGE_MID: RGB = (196, 204, 183)       # #C4CCB7 - Distant buildings
    CREAM_GREY: RGB = (212, 215, 199)     # #D4D7C7 - Light warm grey
    PANEL_BODY: RGB = (217, 229, 237)     # #D9E5ED - OS menu window fill
    MINT_WHITE: RGB = (224, 234, 231)     # #E0EAE7 - Soft mint highlight
    SKY_WHITE: RGB = (233, 240, 237)      # #E9F0ED - Bright window sky
    PURE_WHITE: RGB = (255, 255, 255)     # #FFFFFF - Pure white
    PURE_BLACK: RGB = (0, 0, 0)           # #000000 - Pure black

    # --- Warm Accents (Character Hair, Title Highlight, Selection) ---
    CREAM_GOLD: RGB = (247, 235, 183)     # #F7EBB7 - Soft cream-gold
    WARM_GOLD: RGB = (216, 178, 92)       # #D8B25C - Muted warm gold
    GOLD_ACCENT: RGB = (236, 198, 108)    # #ECC66C - Selected button accent

    # --- Semantic UI Aliases ---
    BTN_BG: RGB = (202, 217, 229)
    BTN_HIGHLIGHT: RGB = (238, 246, 252)
    BTN_SHADOW: RGB = STEEL_LIGHT
    BTN_BORDER: RGB = (74, 104, 128)
    BTN_TEXT: RGB = (24, 42, 60)

    BTN_ACTIVE_BG: RGB = (24, 48, 72)
    BTN_ACTIVE_TEXT: RGB = CREAM_GOLD
    BTN_DROP_SHADOW: RGB = (145, 174, 196)

    TITLE_TOP: RGB = MINT_WHITE
    TITLE_BOTTOM: RGB = STEEL_LIGHT
    SUBTITLE_TOP: RGB = CREAM_GOLD
    SUBTITLE_BOTTOM: RGB = WARM_GOLD
    TITLE_SHADOW: RGB = (36, 62, 74)

    # --- End-Scene Status Accents ---
    WIN_ACCENT: RGB = (58, 168, 114)      # Muted emerald matching teal palette
    WIN_TEXT: RGB = (162, 236, 194)       # Soft mint-green text
    LOSE_ACCENT: RGB = (190, 68, 78)      # Muted crimson matching slate palette
    LOSE_TEXT: RGB = (244, 182, 186)      # Soft rose-white text
