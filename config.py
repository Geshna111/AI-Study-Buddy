# config.py
# Centralised configuration loader for the AI Study Buddy application.
# Reads environment variables from the .env file using python-dotenv.
# All sensitive values (e.g. API keys) are loaded from the .env file —
# never hardcoded here.

import os
from dotenv import load_dotenv

# Load key=value pairs from the project's .env file into os.environ.
# This call is safe to run even when .env does not exist (it does nothing).
load_dotenv()

# ---------------------------------------------------------------------------
# Gemini API
# ---------------------------------------------------------------------------

# Your Gemini API key, read from the .env file.
# Obtain one at: https://aistudio.google.com/app/apikey
# Never assign an actual key string here — keep it in .env only.
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

# The Gemini model to use for generating responses.
# Override by setting GEMINI_MODEL in your .env file.
# Default: gemini-3.8-flash. To use a different model, set GEMINI_MODEL in .env.
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# ---------------------------------------------------------------------------
# App metadata
# ---------------------------------------------------------------------------

APP_TITLE: str = "AI Study Buddy"
APP_ICON: str = "📚"

# Maximum number of previous conversation turns to send to the API.
# Keeping this bounded avoids excessive token usage.
MAX_HISTORY_TURNS: int = int(os.getenv("MAX_HISTORY_TURNS", "20"))

# ---------------------------------------------------------------------------
# Session-level API usage controls
# ---------------------------------------------------------------------------

# Maximum Gemini API requests allowed per individual Streamlit session.
MAX_SESSION_REQUESTS: int = int(os.getenv("MAX_SESSION_REQUESTS", "30"))

# Minimum cooldown (in seconds) between consecutive API requests in a session.
REQUEST_COOLDOWN_SECONDS: float = float(os.getenv("REQUEST_COOLDOWN_SECONDS", "3"))
