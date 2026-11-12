"""
AI Service module implementing OOP principles:
- Abstraction: BaseAIService defines the contract.
- Encapsulation: OllamaAIService manages network connection, threading, and state.
- Polymorphism: Can easily be swapped with MockAIService or another LLM provider.
"""

from abc import ABC, abstractmethod
import json
import threading
from typing import Callable, Optional
import requests


class BaseAIService(ABC):
    """
    Abstract Base Class for AI Services.
    Defines the standard interface for LLM interaction.
    """

    @abstractmethod
    def request_dialogue_async(
        self,
        prompt: str,
        system_prompt: str = "",
        on_success: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        """Asynchronously requests AI dialogue to avoid blocking the Pygame 60 FPS loop."""
        pass

    @abstractmethod
    def check_health(self) -> bool:
        """Checks if the AI service backend is reachable."""
        pass

    @property
    @abstractmethod
    def is_loading(self) -> bool:
        """Returns True if a request is currently being processed."""
        pass


class OllamaAIService(BaseAIService):
    """
    Concrete implementation of BaseAIService using local Ollama instance.
    Runs HTTP requests in a background thread so the Pygame main loop never stutters.
    """

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen3:4b", timeout: int = 15):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout
        self._is_loading = False
        self._last_error: Optional[str] = None
        self._active_thread: Optional[threading.Thread] = None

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
        """Check if Ollama server is running and accessible."""
        try:
            res = requests.get(f"{self._base_url}/api/tags", timeout=3)
            return res.status_code == 200
        except Exception:
            return False

    def request_dialogue_async(
        self,
        prompt: str,
        system_prompt: str = "",
        on_success: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        """
        Executes Ollama generation in a background thread.
        Calls on_success(response_text) or on_error(error_message).
        """
        if self._is_loading:
            if on_error:
                on_error("AI is currently thinking. Please wait.")
            return

        self._is_loading = True
        self._last_error = None

        def _worker():
            try:
                endpoint = f"{self._base_url}/api/generate"
                payload = {
                    "model": self._model,
                    "prompt": prompt,
                    "system": system_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 128,  # Keep game dialogues concise
                    },
                }
                response = requests.post(
                    endpoint,
                    json=payload,
                    timeout=self._timeout,
                )

                if response.status_code == 200:
                    data = response.json()
                    ai_text = data.get("response", "").strip()
                    if not ai_text:
                        ai_text = "..."
                    self._is_loading = False
                    if on_success:
                        on_success(ai_text)
                else:
                    err_msg = f"Ollama Error {response.status_code}: {response.text}"
                    self._last_error = err_msg
                    self._is_loading = False
                    if on_error:
                        on_error(err_msg)

            except requests.exceptions.ConnectionError:
                err_msg = (
                    f"Connection failed: Could not connect to Ollama at {self._base_url}. "
                    f"Make sure Ollama is running (`ollama serve` or `ollama run {self._model}`)."
                )
                self._last_error = err_msg
                self._is_loading = False
                if on_error:
                    on_error(err_msg)

            except requests.exceptions.Timeout:
                err_msg = f"Request timed out after {self._timeout}s."
                self._last_error = err_msg
                self._is_loading = False
                if on_error:
                    on_error(err_msg)

            except Exception as e:
                err_msg = f"Unexpected error: {str(e)}"
                self._last_error = err_msg
                self._is_loading = False
                if on_error:
                    on_error(err_msg)

        self._active_thread = threading.Thread(target=_worker, daemon=True)
        self._active_thread.start()


class MockAIService(BaseAIService):
    """Fallback / Mock AI service useful for testing without Ollama running."""

    def __init__(self, latency_seconds: float = 0.5):
        self._latency = latency_seconds
        self._is_loading = False

    @property
    def is_loading(self) -> bool:
        return self._is_loading

    def check_health(self) -> bool:
        return True

    def request_dialogue_async(
        self,
        prompt: str,
        system_prompt: str = "",
        on_success: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        import time

        self._is_loading = True

        def _worker():
            time.sleep(self._latency)
            self._is_loading = False
            if on_success:
                on_success(f"[Mock AI]: Greetings adventurer! You asked '{prompt}'. Safe travels!")

        threading.Thread(target=_worker, daemon=True).start()
