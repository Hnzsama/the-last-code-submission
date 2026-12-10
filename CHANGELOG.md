# Changelog

All notable changes to **The Last Code Submissions** are documented in this file.

## [2026-12-02]

### Added
- **Retro OS Sub-Menu Windows**: Added `assets/level_window.png` (`LEVEL.EXE`) and `assets/ui/settings_window.png` (`SETTINGS.EXE`) with clickable close (`X`) buttons (`level_close_rect`, `settings_close_rect`), plus folder lock/unlock icons (`assets/ui/folder_locked.png`, `assets/ui/folder_unlocked.png`) for Level 1–10 selection (`MenuView`).
- **Powerup Orb Icons**: Added `assets/powerups/speed_up.png` and `assets/powerups/slow_down.png` rendered inside pulsing, translucent floating orbs with floor shadows (`CorridorView.draw_powerup`).
- **Display & Audio Settings (`Game`, `SaveManager`, `MenuView`)**: Added `Fullscreen` (`ON/OFF`), `Resolusi` dropdown (`1024x720`–`1920x1080`), and `Volume Audio` slider (`0%–100%`) with arrow-key (`◀/▶`), mousewheel, and click/slider controls; enabled Windows DPI awareness (`SetProcessDPIAware`) for sharp rendering.
- **Next Level Progression (`Game`)**: Added clickable `Lanjut Lvl X [N]` button and `[N]` / `[Enter]` / `[Space]` shortcut on `WIN` screen (`_draw_end_card`).
- **Mouse Quiz & End-Screen Interaction (`QuizView`, `Game`)**: Added option hover highlights, click-to-answer in `GameState.QUIZ`, clickable end-screen buttons, and hand-cursor feedback (`_update_mouse_cursor`).
- **Quiz Deadline Urgency & Student Bonus (`Game`, `QuizView`, `HUDView`)**: Deadline now keeps ticking during `GameState.QUIZ` (displayed live inside `QuizView`); answering `Student` quizzes correctly awards `+8.0s` deadline with a floating `+8s!` HUD pulse animation (`HUDView.trigger_deadline_bonus`), while `Professor` quizzes award `+150` score only. Level deadlines are now balanced per level so Levels 1–10 are completable without RNG buffs.

### Changed
- **3D Perspective Corridor & Finish Smoothness (`CorridorView`)**: Added 4-level mipmaps for `floor.png` / `wall.png`, continuous `_scroll_dist` (eliminating wrap-around blinking), 3D perspective ceiling with receding light strips, horizon depth fog + corner ambient occlusion, `1/z` entity depth projection (`_logical_to_screen_y`), and cross-faded finish door + smoothstep player entry (`progress >= 75%`).
- **Palette-Matched End Screens & Quiz UI (`Palette`, `Game`, `QuizView`)**: Styled `WIN` (`SUBMISSION_OK.EXE`), `GAME_OVER` (`SUBMISSION_FAILED.EXE`), and `QUIZ.EXE` modal using `Palette` colors; replaced missing `"sans-serif"`/`"monospace"` fonts with `segoeui,tahoma,arial` and `consolas,couriernew,arial`.
- **Settings Cleanup**: Removed player-editable deadline/quiz timer options from Settings (now managed per level difficulty) and aligned Settings hover/selected styling with Level Select.

### Fixed
- **Main Menu Buttons Visibility**: Kept `MENU.EXE` buttons visible (dimmed beneath modal overlay) and clickable when `LEVEL_SELECT`, `SETTINGS`, or `ABOUT` is open (`MenuView._draw_right_menu`, `Game`).
- **Player Grounding & Hitbox Sync**: Compensated `20%` bottom transparent padding in `playerRun.gif` so the MC's feet touch the floor shadow, removed the `MAHASISWA` tag above the MC, synced `Player._y = 650.0` with visual feet, and tightened `hit_range_y` to `22.0` (`Player`, `CorridorView`, `Game`).
- **Git Ignore**: Added AI agent, plugin, skill, and `graphify-out/` ignore rules to `.gitignore`.

---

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
