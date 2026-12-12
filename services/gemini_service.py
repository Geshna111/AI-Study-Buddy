# services/gemini_service.py
# Wrapper around the Google Gemini API (google-genai SDK).
# All Gemini API calls are centralised here so that app.py stays clean
# and focused on the user interface.
#
# SDK used: google-genai (google.genai) — the current, supported package.
# Do NOT use google.generativeai — that package is deprecated.

from __future__ import annotations

import time
from typing import Iterator, Optional

# google-genai SDK — installed via: pip install google-genai
try:
    from google import genai
    from google.genai import types as genai_types
except ImportError as exc:
    raise ImportError(
        "The google-genai package is not installed. "
        "Run: pip install google-genai"
    ) from exc

# Project configuration — reads GEMINI_API_KEY and GEMINI_MODEL from .env
import config


# ---------------------------------------------------------------------------
# Custom exception types
# ---------------------------------------------------------------------------

class GeminiServiceError(Exception):
    """Base exception for all GeminiService errors."""


class GeminiAuthError(GeminiServiceError):
    """Raised when the API key is missing or rejected by the API."""


class GeminiQuotaError(GeminiServiceError):
    """Raised when the API quota or rate limit is exceeded."""


class GeminiNetworkError(GeminiServiceError):
    """Raised when a network or connectivity problem prevents an API call."""


class GeminiResponseError(GeminiServiceError):
    """Raised when the API returns an empty or unusable response."""


# ---------------------------------------------------------------------------
# Retry configuration
# ---------------------------------------------------------------------------

MAX_RETRY_ATTEMPTS: int = 3
RETRY_BASE_DELAY_SECONDS: float = 0.5


# ---------------------------------------------------------------------------
# Main service class
# ---------------------------------------------------------------------------

class GeminiService:
    """
    Manages all communication between AI Study Buddy and the Gemini API.

    Usage example
    -------------
    service = GeminiService()
    reply = service.generate_response(
        message="What is photosynthesis?",
        history=[],
        learning_mode="Explain",
        system_instruction="You are a friendly study assistant.",
    )
    print(reply)
    """

    def __init__(self) -> None:
        """
        Initialise the Gemini client using the API key from config.py.

        Raises
        ------
        GeminiAuthError
            If GEMINI_API_KEY is missing from the .env file.
        """
        api_key: str = config.GEMINI_API_KEY

        if not api_key or not api_key.strip():
            raise GeminiAuthError(
                "GEMINI_API_KEY is not set. "
                "Add it to your .env file: GEMINI_API_KEY=your_key_here\n"
                "Get a free key at https://aistudio.google.com/app/apikey"
            )

        # Create the official google-genai Client.
        # The client is reused for every request — no need to recreate it.
        self._client: genai.Client = genai.Client(api_key=api_key)

        # Store the model name for use in every generate call.
        self._model: str = config.GEMINI_MODEL

        # Maximum number of history turns to include in a single request.
        self._max_history_turns: int = config.MAX_HISTORY_TURNS

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_response(
        self,
        message: str,
        history: Optional[list[dict[str, str]]] = None,
        learning_mode: str = "General",
        system_instruction: Optional[str] = None,
    ) -> str:
        """
        Send the student's message to Gemini and return the reply.

        Parameters
        ----------
        message : str
            The student's latest question or statement.
        history : list[dict[str, str]], optional
            Previous conversation turns. Each turn is a dict with keys
            ``"role"`` (``"user"`` or ``"model"``) and ``"content"`` (str).
            Older turns beyond MAX_HISTORY_TURNS are automatically trimmed.
        learning_mode : str, optional
            A label describing how the AI should respond
            (e.g. "Explain", "Quiz Me", "Summarise"). Appended to the
            system instruction so the model adapts its style.
        system_instruction : str, optional
            The system prompt that sets the AI's behaviour and persona.
            Falls back to a simple default if not provided.

        Returns
        -------
        str
            The model's plain-text reply.

        Raises
        ------
        ValueError
            If ``message`` is empty or contains only whitespace.
        GeminiAuthError
            If the API key is invalid or rejected.
        GeminiQuotaError
            If the API quota or rate limit is exceeded.
        GeminiNetworkError
            If a network error prevents the request from reaching the API.
        GeminiResponseError
            If the API returns an empty or malformed response.
        GeminiServiceError
            For any other unexpected API error.
        """
        # --- Validate input --------------------------------------------------
        if not message or not message.strip():
            raise ValueError("Message cannot be empty.")

        # --- Build the system instruction ------------------------------------
        effective_system = self._build_system_instruction(
            system_instruction, learning_mode
        )

        # --- Convert history to SDK Content objects --------------------------
        contents = self._build_contents(history or [], message)

        # --- Call the Gemini API with bounded retries -------------------------
        response = self._call_with_retry(effective_system, contents)

        # --- Extract and validate the text response --------------------------
        return self._extract_text(response)

    def stream_response(
        self,
        message: str,
        history: Optional[list[dict[str, str]]] = None,
        learning_mode: str = "General",
        system_instruction: Optional[str] = None,
    ) -> Iterator[str]:
        """
        Stream the model's reply chunks from Gemini with bounded retries.

        Retries up to ``MAX_RETRY_ATTEMPTS`` on temporary network or 5xx
        server errors before any text has been emitted.
        """
        if not message or not message.strip():
            raise ValueError("Message cannot be empty.")

        effective_system = self._build_system_instruction(
            system_instruction, learning_mode
        )
        contents = self._build_contents(history or [], message)
        return self._stream_chunks(effective_system, contents)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _call_with_retry(
        self,
        effective_system: str,
        contents: list[genai_types.Content],
    ) -> object:
        """Invoke generate_content with exponential-backoff retry on transient failures."""
        config_obj = genai_types.GenerateContentConfig(
            system_instruction=effective_system,
        )
        for attempt in range(1, MAX_RETRY_ATTEMPTS + 1):
            try:
                return self._client.models.generate_content(
                    model=self._model,
                    contents=contents,
                    config=config_obj,
                )
            except Exception as exc:
                classified = self._classify_error(exc)
                if (
                    attempt < MAX_RETRY_ATTEMPTS
                    and self._is_retryable_error(exc, classified)
                ):
                    time.sleep(self._backoff_delay(attempt))
                    continue
                raise classified from exc

        raise GeminiServiceError("Request failed after maximum retry attempts.")

    def _stream_chunks(
        self,
        effective_system: str,
        contents: list[genai_types.Content],
    ) -> Iterator[str]:
        """Yield non-empty text chunks from generate_content_stream with retries."""
        config_obj = genai_types.GenerateContentConfig(
            system_instruction=effective_system,
        )
        for attempt in range(1, MAX_RETRY_ATTEMPTS + 1):
            yielded_any = False
            has_non_whitespace = False
            try:
                stream = self._client.models.generate_content_stream(
                    model=self._model,
                    contents=contents,
                    config=config_obj,
                )
                for chunk in stream:
                    chunk_text = self._extract_chunk_text(chunk)
                    if chunk_text:
                        yielded_any = True
                        if chunk_text.strip():
                            has_non_whitespace = True
                        yield chunk_text

                if not has_non_whitespace:
                    raise GeminiResponseError(
                        "The model returned an empty response. "
                        "This can happen when content is blocked by safety filters. "
                        "Please try rephrasing your question."
                    )
                return
            except GeminiResponseError:
                raise
            except Exception as exc:
                classified = self._classify_error(exc)
                if (
                    not yielded_any
                    and attempt < MAX_RETRY_ATTEMPTS
                    and self._is_retryable_error(exc, classified)
                ):
                    time.sleep(self._backoff_delay(attempt))
                    continue
                raise classified from exc

    @staticmethod
    def _backoff_delay(attempt: int) -> float:
        """Return exponential backoff delay in seconds for 1-based attempt number."""
        return RETRY_BASE_DELAY_SECONDS * (2 ** (attempt - 1))

    @staticmethod
    def _is_retryable_error(
        raw_exc: Exception,
        classified: GeminiServiceError,
    ) -> bool:
        """
        Return True only for temporary network errors and 5xx server-side errors.

        Authentication, quota/rate-limit, and non-5xx client errors are never retried.
        """
        if isinstance(classified, (GeminiAuthError, GeminiQuotaError, GeminiResponseError)):
            return False
        if isinstance(classified, GeminiNetworkError):
            return True

        for attr in ("code", "status_code"):
            status = getattr(raw_exc, attr, None)
            if isinstance(status, int) and 500 <= status < 600:
                return True

        exc_name = type(raw_exc).__name__.lower()
        msg = str(raw_exc).lower()
        return exc_name == "servererror" or any(
            marker in msg
            for marker in (
                "servererror",
                "server error",
                "internal error",
                "service unavailable",
                "bad gateway",
                "gateway timeout",
                "500",
                "502",
                "503",
                "504",
            )
        )

    def _build_system_instruction(
        self,
        base_instruction: Optional[str],
        learning_mode: str,
    ) -> str:
        """
        Combine the base system prompt with the active learning mode.

        Parameters
        ----------
        base_instruction : str or None
            The caller-supplied system prompt, or None to use a default.
        learning_mode : str
            The active learning mode label.

        Returns
        -------
        str
            The final system instruction string sent to the model.
        """
        default = (
            "You are AI Study Buddy, a friendly and knowledgeable academic "
            "assistant. Help students understand concepts clearly, "
            "encouragingly, and at an appropriate level."
        )
        base = (base_instruction or default).strip()
        mode_note = f"\n\nActive learning mode: {learning_mode}."
        return base + mode_note

    def _build_contents(
        self,
        history: list[dict[str, str]],
        new_message: str,
    ) -> list[genai_types.Content]:
        """
        Convert the conversation history and the latest message into the
        list of ``Content`` objects that the google-genai SDK expects.

        The history list is trimmed to at most ``MAX_HISTORY_TURNS`` complete
        turns (user + model pairs) to stay within token limits.

        Parameters
        ----------
        history : list[dict[str, str]]
            Prior conversation turns with ``"role"`` and ``"content"`` keys.
        new_message : str
            The student's latest message to append at the end.

        Returns
        -------
        list[genai_types.Content]
            Ready-to-send content list for the SDK.
        """
        contents: list[genai_types.Content] = []

        # Keep only the most recent N turns to avoid runaway token usage.
        # Each "turn" = one user message + one model reply = 2 entries.
        max_entries = self._max_history_turns * 2
        trimmed_history = history[-max_entries:] if history else []

        for turn in trimmed_history:
            role = turn.get("role", "user")
            text = turn.get("content", "")

            # The SDK accepts "user" and "model" roles only.
            if role not in ("user", "model"):
                continue
            if not text.strip():
                continue

            contents.append(
                genai_types.Content(
                    role=role,
                    parts=[genai_types.Part(text=text)],
                )
            )

        # Append the student's current message as the final user turn.
        contents.append(
            genai_types.Content(
                role="user",
                parts=[genai_types.Part(text=new_message.strip())],
            )
        )

        return contents

    @staticmethod
    def _extract_text(response: object) -> str:
        """
        Pull the plain-text reply out of the API response object.

        Parameters
        ----------
        response : GenerateContentResponse
            The raw response returned by the SDK.

        Returns
        -------
        str
            The model's reply as a plain string.

        Raises
        ------
        GeminiResponseError
            If the response contains no usable text.
        """
        # The SDK exposes a convenience .text property on the response.
        try:
            text: str = response.text  # type: ignore[attr-defined]
            if text and text.strip():
                return text.strip()
        except (AttributeError, ValueError):
            pass

        # Fallback: walk candidates → content → parts manually.
        try:
            for candidate in response.candidates:  # type: ignore[attr-defined]
                for part in candidate.content.parts:
                    if hasattr(part, "text") and part.text.strip():
                        return part.text.strip()
        except (AttributeError, TypeError):
            pass

        raise GeminiResponseError(
            "The model returned an empty response. "
            "This can happen when content is blocked by safety filters. "
            "Please try rephrasing your question."
        )

    @staticmethod
    def _extract_chunk_text(chunk: object) -> str:
        """Extract raw text from a streaming chunk without stripping spacing."""
        try:
            text = chunk.text  # type: ignore[attr-defined]
            if isinstance(text, str) and text:
                return text
        except (AttributeError, ValueError):
            pass

        pieces: list[str] = []
        try:
            for candidate in chunk.candidates:  # type: ignore[attr-defined]
                for part in candidate.content.parts:
                    part_text = getattr(part, "text", None)
                    if isinstance(part_text, str) and part_text:
                        pieces.append(part_text)
        except (AttributeError, TypeError):
            pass

        return "".join(pieces)

    @staticmethod
    def _classify_error(exc: Exception) -> GeminiServiceError:
        """
        Map a raw SDK exception to an appropriate GeminiServiceError subclass.

        The original exception message is included for debugging, but API
        keys and sensitive tokens are never re-exposed to callers.

        Parameters
        ----------
        exc : Exception
            The exception caught during the API call.

        Returns
        -------
        GeminiServiceError
            The most specific matching subclass.
        """
        message = str(exc).lower()

        # Authentication / invalid key
        if any(kw in message for kw in ("api key", "api_key", "unauthorized",
                                         "unauthenticated", "403", "401",
                                         "permission denied")):
            return GeminiAuthError(
                "API authentication failed. "
                "Please check that your GEMINI_API_KEY in .env is correct."
            )

        # Quota / rate limiting
        if any(kw in message for kw in ("quota", "rate limit", "rate_limit",
                                         "resource exhausted", "429", "too many")):
            return GeminiQuotaError(
                "API quota or rate limit reached. "
                "Please wait a moment and try again."
            )

        # Network / connectivity
        if any(kw in message for kw in ("connection", "timeout", "network",
                                         "unreachable", "ssl", "socket",
                                         "connectionerror", "connecttimeout")):
            return GeminiNetworkError(
                "Could not reach the Gemini API. "
                "Please check your internet connection and try again."
            )

        # Catch-all
        return GeminiServiceError(
            f"An unexpected error occurred while contacting the AI: {type(exc).__name__}. "
            "Please try again."
        )
