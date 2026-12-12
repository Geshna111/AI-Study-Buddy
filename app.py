# app.py
# Entry point for the AI Study Buddy Streamlit application.
# Run with: streamlit run app.py

from __future__ import annotations

import math
import time

import streamlit as st

import config
from prompts import LEARNING_MODES, MODE_NAMES, get_prompt
from services.gemini_service import (
    GeminiService,
    GeminiAuthError,
    GeminiQuotaError,
    GeminiNetworkError,
    GeminiResponseError,
    GeminiServiceError,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_INPUT_CHARS: int = 4000  # Hard cap on user message length

PRIVACY_NOTICE: str = (
    "🔒 **Privacy notice:** Your messages are sent to Google's Gemini API to generate replies, "
    "and your chat history stays in this Streamlit session. Please do not enter passwords, "
    "sensitive personal information, or confidential academic records."
)

MODE_DESCRIPTIONS: dict[str, str] = {
    "Explain": "📖 I'll explain concepts clearly with examples.",
    "Quiz Me": "🧠 I'll test your knowledge with questions.",
    "Hint":    "💡 I'll guide you with progressive hints.",
    "Evaluate":"✅ I'll assess your answer and give feedback.",
}

# ---------------------------------------------------------------------------
# Session-state initialisation
# ---------------------------------------------------------------------------

def _init_state() -> None:
    """Initialise all session-state keys on first load."""
    if "histories" not in st.session_state:
        st.session_state.histories: dict[str, list[dict[str, str]]] = {
            mode: [] for mode in MODE_NAMES
        }
    else:
        for mode in MODE_NAMES:
            st.session_state.histories.setdefault(mode, [])
    if "mode" not in st.session_state:
        st.session_state.mode: str = MODE_NAMES[0]
    if "service" not in st.session_state:
        st.session_state.service: GeminiService | None = None
    if "service_error" not in st.session_state:
        st.session_state.service_error: str = ""
    if "request_count" not in st.session_state:
        st.session_state.request_count: int = 0
    if "last_request_time" not in st.session_state:
        st.session_state.last_request_time: float | None = None


def _get_active_history() -> list[dict[str, str]]:
    """Return the conversation history list for the currently selected mode."""
    if "histories" not in st.session_state:
        st.session_state.histories = {mode: [] for mode in MODE_NAMES}
    mode = getattr(st.session_state, "mode", MODE_NAMES[0])
    return st.session_state.histories.setdefault(mode, [])

# ---------------------------------------------------------------------------
# GeminiService — initialise once and cache in session state
# ---------------------------------------------------------------------------

def _get_service() -> GeminiService | None:
    """
    Return the cached GeminiService, or attempt to create it once.
    Records any auth error in session state so the UI can display it.
    """
    if st.session_state.service is not None:
        return st.session_state.service

    # Only try once per session (avoid repeated error spam on reruns).
    if st.session_state.service_error:
        return None

    try:
        st.session_state.service = GeminiService()
        return st.session_state.service
    except GeminiAuthError as exc:
        st.session_state.service_error = str(exc)
        return None

# ---------------------------------------------------------------------------
# Input validation / safeguards
# ---------------------------------------------------------------------------

_OVERRIDE_KEYWORDS: tuple[str, ...] = (
    "ignore previous instructions",
    "ignore all instructions",
    "disregard your instructions",
    "forget your instructions",
    "you are now",
    "new instructions:",
    "override instructions",
    "pretend you are",
    "act as if you are",
    "bypass your guidelines",
)

def _validate_input(text: str) -> str | None:
    """
    Validate the user message.

    Returns an error string if invalid, or None if the message is acceptable.
    """
    stripped = text.strip()

    if not stripped:
        return "Please type a message before sending."

    if len(stripped) > MAX_INPUT_CHARS:
        return (
            f"Your message is too long ({len(stripped):,} characters). "
            f"Please keep it under {MAX_INPUT_CHARS:,} characters."
        )

    lower = stripped.lower()
    if any(kw in lower for kw in _OVERRIDE_KEYWORDS):
        return (
            "It looks like you're trying to change my instructions. "
            "I'm here as your study tutor — let's keep our focus on learning! "
            "What subject can I help you with?"
        )

    return None  # valid


def _check_usage_limits() -> str | None:
    """
    Enforce session-level request cap and cooldown between Gemini API calls.

    Returns a user-facing warning message if blocked, or None if allowed.
    """
    used = getattr(st.session_state, "request_count", 0)
    limit = config.MAX_SESSION_REQUESTS
    if used >= limit:
        return (
            f"🚫 Session request limit reached ({used}/{limit} requests used). "
            "Start a new session later to continue."
        )

    last_time = getattr(st.session_state, "last_request_time", None)
    if last_time is not None:
        elapsed = time.monotonic() - last_time
        if elapsed < config.REQUEST_COOLDOWN_SECONDS:
            wait_seconds = max(1, math.ceil(config.REQUEST_COOLDOWN_SECONDS - elapsed))
            unit = "second" if wait_seconds == 1 else "seconds"
            return (
                f"⏳ Please wait {wait_seconds} {unit} before sending another request "
                f"({config.REQUEST_COOLDOWN_SECONDS:g}-second cooldown)."
            )

    return None


def _record_api_attempt() -> None:
    """Record an attempted Gemini API call for session limit and cooldown tracking."""
    st.session_state.request_count = getattr(st.session_state, "request_count", 0) + 1
    st.session_state.last_request_time = time.monotonic()


def _format_usage_counter() -> str:
    """Build a concise session-only API usage status string."""
    used = getattr(st.session_state, "request_count", 0)
    limit = config.MAX_SESSION_REQUESTS
    remaining = max(0, limit - used)
    return (
        f"📊 Session usage: **{used}/{limit}** requests used "
        f"(**{remaining}** remaining) · {config.REQUEST_COOLDOWN_SECONDS:g}s cooldown"
    )

# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------

def _clear_chat() -> None:
    """Reset conversation history for the active learning mode."""
    if "histories" not in st.session_state:
        st.session_state.histories = {mode: [] for mode in MODE_NAMES}
    mode = getattr(st.session_state, "mode", MODE_NAMES[0])
    st.session_state.histories[mode] = []

def _render_history() -> None:
    """Render the active mode's conversation history in the chat window."""
    for turn in _get_active_history():
        role = turn["role"]
        content = turn["content"]
        avatar = "🧑‍🎓" if role == "user" else "📚"
        with st.chat_message(role, avatar=avatar):
            st.markdown(content)

def _handle_send(user_input: str, service: GeminiService) -> None:
    """
    Validate, send to Gemini, and update history.
    All errors are displayed inline — no exceptions propagate to Streamlit.
    """
    validation_error = _validate_input(user_input)
    if validation_error:
        st.warning(validation_error)
        return

    usage_error = _check_usage_limits()
    if usage_error:
        st.warning(usage_error)
        return

    active_history = _get_active_history()

    # Display user message immediately.
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(user_input.strip())

    # Append to history BEFORE the API call so it persists even on error.
    active_history.append(
        {"role": "user", "content": user_input.strip()}
    )

    # Count every attempted API call (including failures) before invoking the SDK.
    _record_api_attempt()

    # Stream the API response progressively.
    with st.chat_message("assistant", avatar="📚"):
        try:
            with st.spinner("Thinking …"):
                stream = service.stream_response(
                    message=user_input.strip(),
                    history=active_history[:-1],  # exclude latest user turn
                    learning_mode=st.session_state.mode,
                    system_instruction=get_prompt(st.session_state.mode),
                )
                raw_reply = st.write_stream(stream)
            reply = (
                raw_reply.strip()
                if isinstance(raw_reply, str)
                else "".join(str(part) for part in (raw_reply or [])).strip()
            )
            if not reply:
                raise GeminiResponseError(
                    "The model returned an empty response. "
                    "Please try rephrasing your question."
                )
        except GeminiAuthError:
            st.error(
                "🔑 **Authentication error** — your API key is missing or invalid. "
                "Check `GEMINI_API_KEY` in your `.env` file."
            )
            # Remove the user turn we just appended to avoid a dangling entry.
            active_history.pop()
            return
        except GeminiQuotaError:
            st.error(
                "⏳ **Quota exceeded** — you've hit the API rate limit. "
                "Please wait a moment and try again."
            )
            active_history.pop()
            return
        except GeminiNetworkError:
            st.error(
                "🌐 **Network error** — couldn't reach the Gemini API. "
                "Check your internet connection and try again."
            )
            active_history.pop()
            return
        except GeminiResponseError as exc:
            st.error(f"⚠️ **Empty response** — {exc}")
            active_history.pop()
            return
        except GeminiServiceError as exc:
            st.error(f"❌ **API error** — {exc}")
            active_history.pop()
            return
        except Exception as exc:
            st.error(
                f"❌ **Unexpected error** — {type(exc).__name__}. "
                "Please try again."
            )
            active_history.pop()
            return

    # Persist the complete model reply after streaming finishes.
    active_history.append({"role": "model", "content": reply})

# ---------------------------------------------------------------------------
# Main layout
# ---------------------------------------------------------------------------

def main() -> None:
    st.set_page_config(
        page_title=config.APP_TITLE,
        page_icon=config.APP_ICON,
        layout="centered",
    )
    _init_state()

    # ---- Header ----
    st.title(f"{config.APP_ICON} {config.APP_TITLE}")
    st.caption("Your personal AI-powered study assistant, powered by Google Gemini.")

    # ---- Auth error banner (shown once if key is bad) ----
    if st.session_state.service_error:
        st.error(
            "🔑 **Configuration error** — "
            + st.session_state.service_error
            + "\n\nOpen your `.env` file, set `GEMINI_API_KEY=<your_key>`, "
            "and restart the app."
        )
        st.stop()

    # ---- Sidebar ----
    with st.sidebar:
        st.header("⚙️ Settings")

        selected_mode = st.radio(
            label="Learning mode",
            options=MODE_NAMES,
            index=MODE_NAMES.index(st.session_state.mode),
            help="Choose how the AI responds to you.",
        )

        # Switching mode preserves each mode's independent conversation history.
        if selected_mode != st.session_state.mode:
            st.session_state.mode = selected_mode

        st.info(MODE_DESCRIPTIONS.get(selected_mode, ""))

        st.divider()

        if st.button("🗑️ Clear chat", use_container_width=True):
            _clear_chat()

        st.divider()
        st.caption(f"**Model:** `{config.GEMINI_MODEL}`")
        st.caption(f"**Max history turns:** {config.MAX_HISTORY_TURNS}")

    # ---- Initialise service ----
    service = _get_service()
    if service is None:
        # service_error was already set; the banner above handled display.
        st.stop()

    # ---- Welcome message (first load or empty active mode history) ----
    if not _get_active_history():
        with st.chat_message("assistant", avatar="📚"):
            welcome_map = {
                "Explain": (
                    "👋 Hi! I'm your **AI Study Buddy**. Tell me any concept "
                    "you'd like me to explain and I'll break it down clearly for you."
                ),
                "Quiz Me": (
                    "🧠 Ready to test your knowledge! Tell me a **topic or subject** "
                    "and I'll quiz you with questions of increasing difficulty."
                ),
                "Hint": (
                    "💡 Stuck on a problem? Share it with me and I'll give you "
                    "progressive hints to help you work through it yourself."
                ),
                "Evaluate": (
                    "✅ Share your **answer or written work** and I'll give you "
                    "honest, constructive feedback to help you improve."
                ),
            }
            st.markdown(welcome_map.get(st.session_state.mode, "👋 Hello! How can I help you study today?"))

    # ---- Conversation history ----
    _render_history()

    # ---- Usage counter, privacy notice & chat input ----
    usage_placeholder = st.empty()
    usage_placeholder.caption(_format_usage_counter())
    st.caption(PRIVACY_NOTICE)
    user_input = st.chat_input(
        placeholder="Type your question or answer here …",
        max_chars=MAX_INPUT_CHARS,
    )

    if user_input:
        _handle_send(user_input, service)
        usage_placeholder.caption(_format_usage_counter())

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()
