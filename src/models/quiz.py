"""
Question and QuizManager models.
Demonstrates:
- Encapsulation (private fields: __questions, __current_question, __quiz_timer)
- List data structure for randomized questions
- Dynamic AI question integration with prefetch queue
"""

from enum import Enum
import random
from typing import List, Optional, Callable


class QuestionType(Enum):
    PILIHAN_GANDA = "pilihan_ganda"
    PEMAHAMAN = "pemahaman"
    NGODING = "ngoding"


class Question:
    """
    Represents a single quiz question.
    Encapsulates question text, code snippet (for coding questions), options, and correct answer.
    """

    def __init__(
        self,
        question_text: str,
        options: List[str],
        correct_answer: int,
        category: str = "dasar",
        question_type: QuestionType = QuestionType.PILIHAN_GANDA,
        code_snippet: str = "",
        explanation: str = "",
        is_ai_generated: bool = False,
    ):
        self._question_text = question_text
        self._options = list(options)
        self._correct_answer = int(correct_answer)
        self._category = category  # "dasar" (Student) or "lanjutan" (Professor)
        self._question_type = question_type
        self._code_snippet = code_snippet
        self._explanation = explanation
        self._is_ai_generated = is_ai_generated

    @property
    def question_text(self) -> str:
        return self._question_text

    @property
    def options(self) -> List[str]:
        return self._options

    @property
    def correct_answer(self) -> int:
        return self._correct_answer

    @property
    def category(self) -> str:
        return self._category

    @property
    def question_type(self) -> QuestionType:
        return self._question_type

    @property
    def code_snippet(self) -> str:
        return self._code_snippet

    @property
    def explanation(self) -> str:
        return self._explanation

    @property
    def is_ai_generated(self) -> bool:
        return self._is_ai_generated

    def is_correct(self, choice: int) -> bool:
        """Validates the user's choice against the correct answer index."""
        return choice == self._correct_answer


class QuizManager:
    """
    Manages question bank, quiz session, countdown timer, and AI dynamic questions.
    """

    DEFAULT_QUIZ_DURATION = 15.0  # seconds per quiz

    def __init__(self, ai_service=None):
        self._questions: List[Question] = []
        self._current_question: Optional[Question] = None
        self._quiz_timer: float = 0.0
        self._quiz_duration: float = self.DEFAULT_QUIZ_DURATION
        self._ai_service = ai_service
        self._ai_question_queue: List[Question] = []
        self._is_worker_running = True
        self._worker_thread = None

        # Load built-in fallback questions covering: Pemrograman, OOP, Basis Data, Algoritma
        self._load_default_questions()

        # Start continuous background worker to keep AI question queue full
        if self._ai_service:
            self._start_ai_worker()

    def _start_ai_worker(self) -> None:
        """Starts a background daemon thread that keeps the AI question queue filled."""
        import threading
        import time

        def _worker_loop():
            # Initial slight delay so game engine can initialize
            time.sleep(0.5)
            while self._is_worker_running:
                # Count current AI questions by category
                dasar_count = sum(1 for q in self._ai_question_queue if q.category == "dasar")
                lanjutan_count = sum(1 for q in self._ai_question_queue if q.category == "lanjutan")

                # Target at least 2 questions for each category
                if dasar_count < 2 or lanjutan_count < 2:
                    if dasar_count <= lanjutan_count:
                        cat = "dasar"
                        q_type = random.choice(["pilihan_ganda", "pemahaman"])
                    else:
                        cat = "lanjutan"
                        q_type = "ngoding"

                    # Fetch question from Ollama
                    if hasattr(self._ai_service, "fetch_question_sync"):
                        new_q = self._ai_service.fetch_question_sync(category=cat, question_type=q_type)
                        if new_q:
                            self.queue_ai_question(new_q)
                            # Small breather between requests
                            time.sleep(1.0)
                            continue

                # Sleep before checking queue again
                time.sleep(2.0)

        self._worker_thread = threading.Thread(target=_worker_loop, daemon=True)
        self._worker_thread.start()

    @property
    def ai_queue_count(self) -> int:
        return len(self._ai_question_queue)

    def has_ai_question(self, category: str = "dasar") -> bool:
        return any(q.category == category for q in self._ai_question_queue)

    @property
    def current_question(self) -> Optional[Question]:
        return self._current_question

    @property
    def quiz_timer(self) -> float:
        return self._quiz_timer

    @property
    def quiz_duration(self) -> float:
        return self._quiz_duration

    @property
    def is_time_up(self) -> bool:
        return self._quiz_timer <= 0.0

    def add_question(self, question: Question) -> None:
        """Adds a question to the active question bank."""
        self._questions.append(question)

    def queue_ai_question(self, question: Question) -> None:
        """Queues a question generated asynchronously by Ollama."""
        self._ai_question_queue.append(question)

    def start_quiz(self, category: str = "dasar") -> Question:
        """
        Starts a new quiz round for the specified category.
        Resets the quiz timer.
        """
        self._current_question = self.get_random_question(category)
        # Category "lanjutan" (Professor) gives slightly more time for coding questions
        if category == "lanjutan":
            self._quiz_duration = 18.0
        else:
            self._quiz_duration = 14.0

        self._quiz_timer = self._quiz_duration
        return self._current_question

    def get_random_question(self, category: str = "dasar") -> Question:
        """
        Retrieves a question matching the category.
        Prefers fresh AI questions if available in the queue, otherwise draws from the bank.
        """
        # 1. Check AI queue first for matching category
        for q in self._ai_question_queue:
            if q.category == category:
                self._ai_question_queue.remove(q)
                return q

        # 2. If no exact category match, use ANY ready AI question
        if self._ai_question_queue:
            return self._ai_question_queue.pop(0)

        # 3. If queue is temporarily empty, try an on-demand direct fetch from Ollama
        if self._ai_service and hasattr(self._ai_service, "fetch_question_sync"):
            q_type = "ngoding" if category == "lanjutan" else "pilihan_ganda"
            ai_q = self._ai_service.fetch_question_sync(category=category, question_type=q_type)
            if ai_q:
                return ai_q

        # 4. Fallback to pre-cached questions only if Ollama is offline/unreachable
        filtered = [q for q in self._questions if q.category == category]
        if not filtered:
            filtered = self._questions

        return random.choice(filtered)

    def check_answer(self, choice: int) -> bool:
        """Checks if the chosen answer option index is correct."""
        if not self._current_question:
            return False
        return self._current_question.is_correct(choice)

    def update_timer(self, dt: float) -> None:
        """Decrements the quiz timer."""
        if self._quiz_timer > 0:
            self._quiz_timer = max(0.0, self._quiz_timer - dt)

    def _load_default_questions(self) -> None:
        """Pre-populates the question bank with Informatika questions (3 types)."""
        # --- Tipe 1: Pilihan Ganda (Kategori Dasar - Student) ---
        self._questions.append(
            Question(
                question_text="Prinsip OOP yang membungkus data dan method dalam satu unit disebut?",
                options=["Inheritance", "Encapsulation", "Polymorphism", "Abstraction"],
                correct_answer=1,
                category="dasar",
                question_type=QuestionType.PILIHAN_GANDA,
            )
        )
        self._questions.append(
            Question(
                question_text="Perintah SQL untuk mengambil seluruh data dari tabel 'mahasiswa' adalah?",
                options=["GET * FROM mahasiswa", "SELECT * FROM mahasiswa", "PULL FROM mahasiswa", "FETCH ALL mahasiswa"],
                correct_answer=1,
                category="dasar",
                question_type=QuestionType.PILIHAN_GANDA,
            )
        )
        self._questions.append(
            Question(
                question_text="Struktur data LIFO (Last In First Out) diimplementasikan oleh?",
                options=["Queue", "Stack", "Linked List", "Binary Tree"],
                correct_answer=1,
                category="dasar",
                question_type=QuestionType.PILIHAN_GANDA,
            )
        )

        # --- Tipe 2: Pemahaman Konsep (Kategori Dasar & Lanjutan) ---
        self._questions.append(
            Question(
                question_text="Apa output dari perbandingan boolean Python berikut?",
                options=["True", "False", "None", "Error"],
                correct_answer=0,
                category="dasar",
                question_type=QuestionType.PEMAHAMAN,
                code_snippet="x = [1, 2]\ny = [1, 2]\nprint(x == y)",
            )
        )
        self._questions.append(
            Question(
                question_text="Dalam OOP, kapan polymorphism overriding terjadi?",
                options=[
                    "Saat class anak membuat method dengan nama sama seperti parent",
                    "Saat membuat multiple constructor",
                    "Saat variabel diubah menjadi private",
                    "Saat mengimpor library luar",
                ],
                correct_answer=0,
                category="lanjutan",
                question_type=QuestionType.PEMAHAMAN,
            )
        )

        # --- Tipe 3: Literally Ngoding (Kategori Lanjutan - Professor) ---
        self._questions.append(
            Question(
                question_text="Berapa output yang dicetak oleh potongan kode rekursif ini?",
                options=["120", "24", "720", "60"],
                correct_answer=0,
                category="lanjutan",
                question_type=QuestionType.NGODING,
                code_snippet="def f(n):\n    return 1 if n <= 1 else n * f(n-1)\nprint(f(5))",
            )
        )
        self._questions.append(
            Question(
                question_text="Lengkapi baris kode OOP berikut agar memanggil constructor parent:",
                options=["super().__init__()", "this.parent()", "base.init()", "parent().__init__()"],
                correct_answer=0,
                category="lanjutan",
                question_type=QuestionType.NGODING,
                code_snippet="class Student(NPC):\n    def __init__(self, lane):\n        # ??? isi di sini\n        self.lane = lane",
            )
        )
        self._questions.append(
            Question(
                question_text="Apa output dari list comprehension Python berikut?",
                options=["[0, 2, 4]", "[1, 3, 5]", "[2, 4, 6]", "[0, 1, 2, 3, 4]"],
                correct_answer=0,
                category="lanjutan",
                question_type=QuestionType.NGODING,
                code_snippet="res = [x for x in range(6) if x % 2 == 0]\nprint(res)",
            )
        )

