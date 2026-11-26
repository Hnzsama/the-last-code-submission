# Changelog

All notable changes to **The Last Code Submissions** are documented in this file.

## [2026-11-26]

### Added
- **Animated Main Menu (`MenuView`)**: Uses animated 4-frame `assets/menu_bg.gif`, `GeistPixel-Regular-VariableFont_ELSH.ttf` pixel font, gradient 3D pixel-shadow title (*"The Last Code Submissions"*), and retro OS bevel buttons (`New Game`, `Continue`, `Settings`, `About`, `Quit`) placed inside the right-side pixel window (`258bb94`).
- **4-Panel Comic Intro (`IntroView`)**: Sequential slide-in cutscene from `assets/start_scene.png` (top-left, top-right, bottom-left, bottom-right) with brief pause before auto-starting Level 1; plays once on first `New Game` (`258bb94`).
- **Continue & Level Select (1–10)**: Placeholder 5×2 level selection grid (`GameState.LEVEL_SELECT`) with level locking (`Level 2–10` locked until prior levels are completed) and muted/disabled `Continue` before first play (`258bb94`).
- **Save System (`SaveManager`)**: Persistent `save_data.json` with atomic writes storing progression (`has_played`, `intro_played`, `unlocked_level`, `last_played_level`, `high_score`), quiz/run stats, per-level records (`completed`, `best_score`, `best_time_left`, `attempts`), and settings (`258bb94`).
- **Color Palette (`Palette`)**: Centralized `src/palette.py` extracted from `assets/floor.png`, `assets/menu_bg.gif`, and `assets/start_scene.png` (`258bb94`).

### Changed
- **Perspective Corridor & Floor**: `CorridorView` projects `assets/floor.png` with `1/z` perspective depth mapping and forward scrolling, removes the bottom HUD footer, adapts responsively to window resizing (`pygame.RESIZABLE`), and freezes floor scrolling during `PAUSE` and `QUIZ` (`258bb94`).
- **Window Title**: Updated default title to `The Last Code Submissions` (`258bb94`).

---

## [2026-11-13]

### Added
- **Dosen Sprite Animation**: Added 8-frame transparent gesture sprite (`assets/sprites/dosen/frame_0..7.png`) and spritesheet (`dosen_gesture_sheet.png`), wired into `CorridorView.draw_npc()` (`e538bca`).
- **Core Game & OOP Hierarchy**: Implemented 2D Forward Perspective campus runner (`Game`, `Player`, `NPC` -> `Student`/`Professor`, `PowerUp` -> `SpeedBoost`/`SlowDown`, `QuizManager`) with Ollama `qwen3:4b` `/api/chat` quiz generation (`e6652fd`, `f4776f3`).

### Fixed
- Removed leftover grey divider line on `frame_6.png` and `frame_7.png` (`5d9b7c7`).
- Enforced strict JSON quality guards and increased `num_predict` to prevent truncated AI responses, missing code snippets, and dummy A/B/C/D options (`6d35c22`, `828462e`).
