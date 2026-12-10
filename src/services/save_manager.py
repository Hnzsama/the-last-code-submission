"""
SaveManager service for persisting player progression, per-level records,
quiz statistics, and game settings in save_data.json.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict


class SaveManager:
    """
    Manages persistent game save data with atomic writes and schema defaults.
    """

    SCHEMA_VERSION = 1
    MAX_LEVEL = 10

    def __init__(self, save_path: Path):
        self._save_path = Path(save_path)
        self._data: Dict[str, Any] = self._default_data()
        self.load()

    @classmethod
    def _default_data(cls) -> Dict[str, Any]:
        return {
            "version": cls.SCHEMA_VERSION,
            "has_played": False,
            "intro_played": False,
            "unlocked_level": 1,
            "last_played_level": 1,
            "high_score": 0,
            "stats": {
                "total_runs": 0,
                "total_wins": 0,
                "quizzes_answered": 0,
                "quizzes_correct": 0,
            },
            "settings": {
                "deadline_seconds": 60,
                "quiz_duration": 15,
                "ai_enabled": True,
                "fullscreen": False,
                "display_mode": "borderless",
                "resolution": [1024, 720],
                "volume": 80,
            },
            "levels": {
                str(lvl): {
                    "completed": False,
                    "best_score": 0,
                    "best_time_left": 0.0,
                    "attempts": 0,
                }
                for lvl in range(1, cls.MAX_LEVEL + 1)
            },
            "updated_at": "",
        }

    def load(self) -> Dict[str, Any]:
        """Loads save_data.json and merges with schema defaults."""
        defaults = self._default_data()
        if not self._save_path.exists():
            self._data = defaults
            return self._data

        try:
            raw = json.loads(self._save_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                self._data = defaults
                return self._data

            defaults["has_played"] = bool(raw.get("has_played", False))
            defaults["intro_played"] = bool(raw.get("intro_played", defaults["has_played"]))
            defaults["unlocked_level"] = max(1, min(self.MAX_LEVEL, int(raw.get("unlocked_level", 1))))
            defaults["last_played_level"] = max(
                1, min(defaults["unlocked_level"], int(raw.get("last_played_level", 1)))
            )
            defaults["high_score"] = max(0, int(raw.get("high_score", 0)))

            if isinstance(raw.get("stats"), dict):
                for k in defaults["stats"]:
                    defaults["stats"][k] = max(0, int(raw["stats"].get(k, defaults["stats"][k])))

            if isinstance(raw.get("settings"), dict):
                s = raw["settings"]
                defaults["settings"]["deadline_seconds"] = int(s.get("deadline_seconds", 60))
                defaults["settings"]["quiz_duration"] = int(s.get("quiz_duration", 15))
                defaults["settings"]["ai_enabled"] = bool(s.get("ai_enabled", True))
                defaults["settings"]["fullscreen"] = bool(s.get("fullscreen", False))
                dm = s.get("display_mode")
                if dm in ("windowed", "fullscreen", "borderless"):
                    defaults["settings"]["display_mode"] = dm
                else:
                    defaults["settings"]["display_mode"] = "fullscreen" if defaults["settings"]["fullscreen"] else "windowed"
                res = s.get("resolution", [1024, 720])
                if isinstance(res, list) and len(res) == 2:
                    defaults["settings"]["resolution"] = [int(res[0]), int(res[1])]
                defaults["settings"]["volume"] = max(0, min(100, int(s.get("volume", 80))))

            if isinstance(raw.get("levels"), dict):
                for lvl_key, lvl_defaults in defaults["levels"].items():
                    lvl_raw = raw["levels"].get(lvl_key)
                    if isinstance(lvl_raw, dict):
                        lvl_defaults["completed"] = bool(lvl_raw.get("completed", False))
                        lvl_defaults["best_score"] = max(0, int(lvl_raw.get("best_score", 0)))
                        lvl_defaults["best_time_left"] = max(0.0, float(lvl_raw.get("best_time_left", 0.0)))
                        lvl_defaults["attempts"] = max(0, int(lvl_raw.get("attempts", 0)))

            defaults["updated_at"] = str(raw.get("updated_at", ""))
            self._data = defaults
        except Exception:
            self._data = defaults

        return self._data

    def save(self) -> None:
        """Atomically writes save data to disk."""
        self._data["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        tmp_path = self._save_path.with_suffix(".json.tmp")
        try:
            self._save_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
            tmp_path.replace(self._save_path)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

    # --- Properties ---
    @property
    def has_played(self) -> bool:
        return bool(self._data["has_played"])

    @property
    def intro_played(self) -> bool:
        return bool(self._data["intro_played"])

    @property
    def unlocked_level(self) -> int:
        return int(self._data["unlocked_level"])

    @property
    def last_played_level(self) -> int:
        return int(self._data["last_played_level"])

    @property
    def high_score(self) -> int:
        return int(self._data["high_score"])

    @property
    def settings(self) -> Dict[str, Any]:
        return self._data["settings"]

    @property
    def levels(self) -> Dict[str, Dict[str, Any]]:
        return self._data["levels"]

    # --- Mutation Methods ---
    def mark_intro_played(self) -> None:
        self._data["intro_played"] = True
        self.save()

    def record_attempt(self, level: int) -> None:
        lvl = max(1, min(self.unlocked_level, int(level)))
        self._data["has_played"] = True
        self._data["last_played_level"] = lvl
        self._data["stats"]["total_runs"] += 1
        self._data["levels"][str(lvl)]["attempts"] += 1
        self.save()

    def record_quiz(self, is_correct: bool) -> None:
        self._data["stats"]["quizzes_answered"] += 1
        if is_correct:
            self._data["stats"]["quizzes_correct"] += 1
        self.save()

    def record_win(self, level: int, score: int, time_left: float) -> None:
        lvl = max(1, min(self.MAX_LEVEL, int(level)))
        lvl_entry = self._data["levels"][str(lvl)]
        lvl_entry["completed"] = True
        lvl_entry["best_score"] = max(lvl_entry["best_score"], int(score))
        lvl_entry["best_time_left"] = max(lvl_entry["best_time_left"], round(float(time_left), 2))

        self._data["stats"]["total_wins"] += 1
        self._data["high_score"] = max(self._data["high_score"], int(score))
        if lvl >= self._data["unlocked_level"] and self._data["unlocked_level"] < self.MAX_LEVEL:
            self._data["unlocked_level"] = lvl + 1
        self.save()

    def update_settings(
        self,
        deadline_seconds: int,
        quiz_duration: int,
        ai_enabled: bool,
        fullscreen: bool = False,
        display_mode: str = "borderless",
        resolution: list[int] | None = None,
        volume: int = 80,
    ) -> None:
        dm = display_mode if display_mode in ("windowed", "fullscreen", "borderless") else ("fullscreen" if fullscreen else "borderless")
        self._data["settings"] = {
            "deadline_seconds": int(deadline_seconds),
            "quiz_duration": int(quiz_duration),
            "ai_enabled": bool(ai_enabled),
            "fullscreen": dm == "fullscreen",
            "display_mode": dm,
            "resolution": list(resolution) if resolution else [1024, 720],
            "volume": max(0, min(100, int(volume))),
        }
        self.save()
