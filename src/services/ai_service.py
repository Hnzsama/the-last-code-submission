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

    def fetch_question_sync(
        self,
        category: str = "dasar",
        question_type: str = "pilihan_ganda",
    ) -> Optional[Question]:
        """
        Synchronously fetches a question from Ollama.
        Useful for worker threads or on-demand loading modals.
        """
        try:
            prompt_content = self._build_prompt(category, question_type)
            endpoint = f"{self._base_url}/api/chat"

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
                    "temperature": 0.35,
                    "num_predict": 600,
                },
            }

            resp = requests.post(endpoint, json=payload, timeout=self._timeout)
            if resp.status_code == 200:
                data = resp.json()
                content_str = data.get("message", {}).get("content", "{}")
                parsed_json = json.loads(content_str)
                return self._parse_json_to_question(parsed_json, category, question_type)
        except Exception as e:
            self._last_error = str(e)
            return None
        return None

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
            question = self.fetch_question_sync(category, question_type)
            self._is_loading = False
            if question:
                if on_success:
                    on_success(question)
            else:
                if on_error:
                    on_error(self._last_error or "Gagal membuat soal dari AI")

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

    def _build_prompt(self, category: str, q_type: str) -> str:
        """Crafts a few-shot prompt with strict rules so Qwen never produces dummy letters."""
        topics = [
            "Pemrograman Python dan Logika Sintaks",
            "Prinsip OOP (Encapsulation, Inheritance, Polymorphism, Abstraction)",
            "Basis Data Relasional dan Query SQL",
            "Struktur Data (Stack, Queue, List, Tree, Dictionary)",
            "Algoritma Pencarian dan Kompleksitas Waktu (Big-O)",
        ]
        topic = random.choice(topics)

        if q_type == "ngoding":
            return (
                f"Kamu adalah dosen penguji Informatika. Buat 1 soal kuis tipe LITERALLY NGODING tentang {topic}.\n"
                "ATURAN WAJIB:\n"
                "1. Field 'code': Wajib cantumkan 2-5 baris kode Python yang valid.\n"
                "2. Field 'question': Tanyakan output kode atau nilai variabel, misal: 'Berapa output yang dicetak oleh potongan kode Python berikut?'.\n"
                "3. Field 'options': Wajib berupa array 4 NILAI NYATA/ANGKA HASIL OUTPUT (DILARANG KERAS menulis huruf 'A','B','C','D').\n"
                "4. Field 'correct_index': Indeks jawaban benar (0, 1, 2, atau 3).\n"
                "Jawab HANYA JSON persis format ini:\n"
                "{\n"
                "  \"question\": \"Berapa output yang dicetak oleh kode Python berikut?\",\n"
                "  \"code\": \"x = [1, 2, 3]\\nx.append(4)\\nprint(len(x))\",\n"
                "  \"options\": [\"3\", \"4\", \"5\", \"Error\"],\n"
                "  \"correct_index\": 1\n"
                "}"
            )
        elif q_type == "pemahaman":
            return (
                f"Kamu adalah dosen Informatika. Buat 1 soal kuis tipe PEMAHAMAN KONSEP tentang {topic}.\n"
                "ATURAN WAJIB:\n"
                "1. Field 'question': Pertanyaan konseptual analisis logika yang jelas. JANGAN sebut 'kode berikut'.\n"
                "2. Field 'code': Kosongkan string (\"\").\n"
                "3. Field 'options': Wajib berupa array 4 penjelasan/opsi deskriptif yang bermakna (DILARANG KERAS menulis huruf 'A','B','C','D').\n"
                "4. Field 'correct_index': Indeks jawaban benar (0, 1, 2, atau 3).\n"
                "Jawab HANYA JSON persis format ini:\n"
                "{\n"
                "  \"question\": \"Apa keuntungan utama dari penerapan prinsip Encapsulation dalam OOP?\",\n"
                "  \"code\": \"\",\n"
                "  \"options\": [\"Melindungi integritas data internal dari manipulasi luar secara bebas\", \"Membuat program berjalan lebih cepat tanpa kompilasi\", \"Menghapus seluruh variabel global otomatis\", \"Menggabungkan semua class menjadi satu file\"],\n"
                "  \"correct_index\": 0\n"
                "}"
            )
        else:  # pilihan_ganda
            return (
                f"Kamu adalah dosen Informatika. Buat 1 soal kuis pilihan ganda dasar tentang {topic}.\n"
                "ATURAN WAJIB:\n"
                "1. Field 'question': Pertanyaan teori Informatika dasar yang lengkap. JANGAN sebut 'kode berikut'.\n"
                "2. Field 'code': Kosongkan string (\"\").\n"
                "3. Field 'options': Wajib berupa array 4 istilah/pilihan jawaban yang bermakna (DILARANG KERAS menulis huruf 'A','B','C','D').\n"
                "4. Field 'correct_index': Indeks jawaban benar (0, 1, 2, atau 3).\n"
                "Jawab HANYA JSON persis format ini:\n"
                "{\n"
                "  \"question\": \"Struktur data yang menerapkan prinsip Last-In First-Out (LIFO) adalah?\",\n"
                "  \"code\": \"\",\n"
                "  \"options\": [\"Queue\", \"Stack\", \"Array\", \"Linked List\"],\n"
                "  \"correct_index\": 1\n"
                "}"
            )

    def _parse_json_to_question(self, data: Dict[str, Any], category: str, q_type: str) -> Optional[Question]:
        """Validates and converts parsed JSON response into a Question model with strict quality checks."""
        try:
            q_text = data.get("question", "").strip()
            raw_options = data.get("options", [])
            correct_index = int(data.get("correct_index", 0))
            code = data.get("code", "").strip()
            explanation = data.get("explanation", "").strip()

            # Clean markdown formatting from code if present
            if code.startswith("```"):
                lines = code.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                code = "\n".join(lines).strip()

            if not q_text or len(raw_options) < 4:
                return None

            options = [str(opt).strip() for opt in raw_options[:4]]

            # Strict Guard 1: Reject dummy options (e.g. ['A', 'B', 'C', 'D'], single characters)
            dummy_tokens = {"a", "b", "c", "d", "option a", "option b", "pilihan a", "pilihan b"}
            for opt in options:
                clean_opt = opt.lower().strip()
                if clean_opt in dummy_tokens or len(clean_opt) == 1:
                    # Single digit numbers (e.g. '0', '1', '2', '5') are allowed ONLY for ngoding
                    if clean_opt.isdigit() and code:
                        continue
                    return None  # REJECT dummy options!

            # Strict Guard 2: Reject questions referencing code when code is missing
            code_keywords = ["kode berikut", "output dari", "program berikut", "fungsi berikut", "snippet berikut"]
            if any(kw in q_text.lower() for kw in code_keywords) and not code:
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
                is_ai_generated=True,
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

