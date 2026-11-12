"""
AI Service module utilizing Ollama (qwen3:4b) via /api/chat.
Features:
- Fast JSON generation with `think: false`, `stream: false`, and `format: "json"`
- 3 Question types: 'pilihan_ganda', 'pemahaman', and 'ngoding'
- Background prefetching so questions are ready instantly when collision occurs
- Graceful offline fallback
"""

from abc import ABC, abstractmethod
import json
import random
import threading
from typing import Callable, Optional, Dict, Any
import requests

from ..models.quiz import Question, QuestionType


class BaseAIService(ABC):
    """
    Abstract Base Class for AI Question Generator & Evaluator.
    """

    @abstractmethod
    def fetch_question_async(
        self,
        category: str = "dasar",
        question_type: str = "pilihan_ganda",
        on_success: Optional[Callable[[Question], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        """Asynchronously requests a question from the AI model."""
        pass

    @abstractmethod
    def check_health(self) -> bool:
        """Checks if Ollama backend is running and reachable."""
        pass

    @property
    @abstractmethod
    def is_loading(self) -> bool:
        pass


class OllamaAIService(BaseAIService):
    """
    Ollama implementation for ultra-fast generation of Informatika quizzes.
    Uses /api/chat with think=False, stream=False, format='json'.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen3:4b",
        timeout: int = 10,
    ):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout
        self._is_loading = False
        self._last_error: Optional[str] = None

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def is_loading(self) -> bool:
        return self._is_loading

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    def check_health(self) -> bool:
        """Pings Ollama server."""
        try:
            res = requests.get(f"{self._base_url}/api/tags", timeout=2.5)
            return res.status_code == 200
        except Exception:
            return False

    def fetch_question_async(
        self,
        category: str = "dasar",
        question_type: str = "pilihan_ganda",
        on_success: Optional[Callable[[Question], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        """
        Generates a question using Ollama in a background thread.
        Matches the exact fast JSON parameters from the user specification.
        """
        def _worker():
            self._is_loading = True
            try:
                prompt_content = self._build_prompt(category, question_type)
                endpoint = f"{self._base_url}/api/chat"

                # Ultra-fast payload format requested by user
                payload = {
                    "model": self._model,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt_content,
                        }
                    ],
                    "think": False,
                    "stream": False,
                    "format": "json",
                    "options": {
                        "temperature": 0.4,
                        "num_predict": 220,
                    },
                }

                resp = requests.post(endpoint, json=payload, timeout=self._timeout)

                if resp.status_code == 200:
                    data = resp.json()
                    content_str = data.get("message", {}).get("content", "{}")
                    parsed_json = json.loads(content_str)
                    question_obj = self._parse_json_to_question(parsed_json, category, question_type)
                    self._is_loading = False
                    if on_success and question_obj:
                        on_success(question_obj)
                else:
                    self._is_loading = False
                    if on_error:
                        on_error(f"HTTP {resp.status_code}: {resp.text}")

            except Exception as e:
                self._is_loading = False
                if on_error:
                    on_error(str(e))

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

    def _build_prompt(self, category: str, q_type: str) -> str:
        """Crafts a compact prompt instructing Qwen to output clean JSON."""
        topics = ["Pemrograman Python", "Prinsip OOP", "Basis Data SQL", "Algoritma dan Struktur Data"]
        topic = random.choice(topics)

        if q_type == "ngoding":
            instruction = (
                f"Buat 1 soal tipe 'NGODING' (tebak output / lengkapi baris kode Python) tentang {topic}. "
                "Tingkat: lanjutan. Berikan potongan kode pendek pada field 'code'. "
                "Berikan 4 pilihan jawaban singkat di 'options', dan 'correct_index' (0, 1, 2, atau 3). "
                "Jawab HANYA JSON: {\"question\": \"...\", \"code\": \"...\", \"options\": [\"...\",\"...\",\"...\",\"...\"], \"correct_index\": 0, \"explanation\": \"...\"}"
            )
        elif q_type == "pemahaman":
            instruction = (
                f"Buat 1 soal tipe 'PEMAHAMAN KONSEP' tentang {topic} untuk mahasiswa Informatika. "
                "Berikan 4 pilihan jawaban di 'options' dan 'correct_index' (0-3). "
                "Jawab HANYA JSON: {\"question\": \"...\", \"code\": \"\", \"options\": [\"...\",\"...\",\"...\",\"...\"], \"correct_index\": 0, \"explanation\": \"...\"}"
            )
        else:  # pilihan_ganda
            instruction = (
                f"Buat 1 soal kuis pilihan ganda dasar tentang {topic} untuk mahasiswa Informatika. "
                "Berikan 4 pilihan jawaban di 'options' dan 'correct_index' (0-3). "
                "Jawab HANYA JSON: {\"question\": \"...\", \"code\": \"\", \"options\": [\"...\",\"...\",\"...\",\"...\"], \"correct_index\": 0, \"explanation\": \"...\"}"
            )

        return instruction

    def _parse_json_to_question(self, data: Dict[str, Any], category: str, q_type: str) -> Optional[Question]:
        """Validates and converts parsed JSON response into a Question model."""
        try:
            q_text = data.get("question", "").strip()
            options = data.get("options", [])
            correct_index = int(data.get("correct_index", 0))
            code = data.get("code", "").strip()
            explanation = data.get("explanation", "").strip()

            if not q_text or len(options) < 2:
                return None

            # Safe clamp
            if correct_index < 0 or correct_index >= len(options):
                correct_index = 0

            type_enum = QuestionType.PILIHAN_GANDA
            if q_type == "ngoding" or code:
                type_enum = QuestionType.NGODING
            elif q_type == "pemahaman":
                type_enum = QuestionType.PEMAHAMAN

            return Question(
                question_text=q_text,
                options=options,
                correct_answer=correct_index,
                category=category,
                question_type=type_enum,
                code_snippet=code,
                explanation=explanation,
            )
        except Exception:
            return None


class MockAIService(BaseAIService):
    """
    Mock AI Service for testing or offline demonstrations.
    Inherits from BaseAIService.
    """

    def __init__(self):
        self._is_loading = False

    @property
    def is_loading(self) -> bool:
        return self._is_loading

    def check_health(self) -> bool:
        return True

    def fetch_question_async(
        self,
        category: str = "dasar",
        question_type: str = "pilihan_ganda",
        on_success: Optional[Callable[[Question], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        if on_success:
            q = Question(
                question_text="[Mock AI] Apa output dari print(type([]))?",
                options=["<class 'list'>", "<class 'dict'>", "<class 'tuple'>", "<class 'set'>"],
                correct_answer=0,
                category=category,
                question_type=QuestionType.PILIHAN_GANDA,
            )
            on_success(q)

