# app.py
# Entry point for the AI Study Buddy Streamlit application.
# Run with: streamlit run app.py

from __future__ import annotations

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

MODE_DESCRIPTIONS: dict[str, str] = {
    "Explain": "📖 I'll explain concepts clearly with examples.",
    "Quiz Me": "🧠 I'll test your knowledge with questions.",
    "Hint":    "💡 I'll guide you with progressive hints.",
    "Evaluate":"✅ I'll assess your answer and give feedback.",
}

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="centered",
)

# ---------------------------------------------------------------------------
# Session-state initialisation
# ---------------------------------------------------------------------------

def _init_state() -> None:
    """Initialise all session-state keys on first load."""
    if "history" not in st.session_state:
        st.session_state.history: list[dict[str, str]] = []
    if "mode" not in st.session_state:
        st.session_state.mode: str = MODE_NAMES[0]
    if "service" not in st.session_state:
        st.session_state.service: GeminiService | None = None
    if "service_error" not in st.session_state:
        st.session_state.service_error: str = ""

_init_state()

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

# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------

def _clear_chat() -> None:
    """Reset conversation history and rerun the page."""
    st.session_state.history = []

def _render_history() -> None:
    """Render the full conversation history in the chat window."""
    for turn in st.session_state.history:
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

    # Display user message immediately.
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(user_input.strip())

    # Append to history BEFORE the API call so it persists even on error.
    st.session_state.history.append(
        {"role": "user", "content": user_input.strip()}
    )

    # Call the API with a loading spinner.
    with st.chat_message("assistant", avatar="📚"):
        with st.spinner("Thinking …"):
            try:
                reply = service.generate_response(
                    message=user_input.strip(),
                    history=st.session_state.history[:-1],  # exclude latest user turn
                    learning_mode=st.session_state.mode,
                    system_instruction=get_prompt(st.session_state.mode),
                )
            except GeminiAuthError:
                st.error(
                    "🔑 **Authentication error** — your API key is missing or invalid. "
                    "Check `GEMINI_API_KEY` in your `.env` file."
                )
                # Remove the user turn we just appended to avoid a dangling entry.
                st.session_state.history.pop()
                return
            except GeminiQuotaError:
                st.error(
                    "⏳ **Quota exceeded** — you've hit the API rate limit. "
                    "Please wait a moment and try again."
                )
                st.session_state.history.pop()
                return
            except GeminiNetworkError:
                st.error(
                    "🌐 **Network error** — couldn't reach the Gemini API. "
                    "Check your internet connection and try again."
                )
                st.session_state.history.pop()
                return
            except GeminiResponseError as exc:
                st.error(f"⚠️ **Empty response** — {exc}")
                st.session_state.history.pop()
                return
            except GeminiServiceError as exc:
                st.error(f"❌ **API error** — {exc}")
                st.session_state.history.pop()
                return
            except Exception as exc:
                st.error(
                    f"❌ **Unexpected error** — {type(exc).__name__}. "
                    "Please try again."
                )
                st.session_state.history.pop()
                return

        st.markdown(reply)

    # Persist the model reply.
    st.session_state.history.append({"role": "model", "content": reply})

# ---------------------------------------------------------------------------
# Main layout
# ---------------------------------------------------------------------------

def main() -> None:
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

        # Switching mode clears history to avoid context bleed.
        if selected_mode != st.session_state.mode:
            st.session_state.mode = selected_mode
            st.session_state.history = []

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

    # ---- Welcome message (first load only) ----
    if not st.session_state.history:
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

    # ---- Chat input ----
    user_input = st.chat_input(
        placeholder="Type your question or answer here …",
        max_chars=MAX_INPUT_CHARS,
    )

    if user_input:
        _handle_send(user_input, service)

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()
else:
    # Streamlit runs the module as a script, not via __main__, so call main()
    # unconditionally at module level too.
    main()
