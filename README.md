# AI Study Buddy

### Live Application: https://ai-study-buddy-geshna.streamlit.app/

An AI-powered study assistant built with [Streamlit](https://streamlit.io/) and
[Google Gemini](https://ai.google.dev/). It helps students understand concepts,
practise their knowledge, work through problems step by step, and get constructive
feedback — all through natural conversation.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Objectives](#objectives)
3. [Features](#features)
4. [Technology Stack](#technology-stack)
5. [Project Structure](#project-structure)
6. [Setup Instructions](#setup-instructions)
7. [How to Run](#how-to-run)
8. [Learning Modes](#learning-modes)
9. [Testing](#testing)
10. [Limitations](#limitations)
11. [Future Improvements](#future-improvements)
12. [License](#license)

---

## Project Overview

AI Study Buddy is a conversational learning tool that acts as a patient, encouraging
tutor. Unlike a search engine, it adapts its responses to the way you are trying to
learn — whether you want a clear explanation, a knowledge check, a guiding hint, or
honest feedback on your work.

The assistant is intentionally honest: it acknowledges uncertainty rather than
inventing facts, and it encourages students to think rather than simply handing over
answers.

---

## Objectives

- Provide students with an accessible, always-available study companion.
- Support four distinct learning strategies through dedicated prompting.
- Maintain conversation context across multiple turns in a single session.
- Handle API, network, and configuration errors gracefully.
- Keep the API key and all credentials secure and out of version control.

---

## Features

- **Multi-turn conversation** — the assistant remembers your earlier messages
  within a session, so follow-up questions make sense in context.
- **Four learning modes** — Explain, Quiz Me, Hint, and Evaluate (see below).
- **Persistent chat history** — history is kept in `st.session_state` for the
  duration of your browser session.
- **Clear Chat** — reset the conversation at any time from the sidebar.
- **Loading indicator** — a spinner appears while the AI is generating a response.
- **Input safeguards** — empty messages, excessively long inputs, and prompt
  injection attempts are caught before reaching the API.
- **Graceful error handling** — authentication, quota, network, and server errors
  display a clear, friendly message rather than a crash.
- **Secure API key handling** — the key is read from a local `.env` file and
  never logged, printed, or committed to version control.

---

## Technology Stack

| Component | Technology | Version |
|---|---|---|
| UI framework | [Streamlit](https://streamlit.io/) | 1.67.0 |
| AI model | Google Gemini via [google-genai SDK](https://pypi.org/project/google-genai/) | SDK 3.1.0 |
| Default model | `gemini-3.5-flash-lite` | — |
| Config / secrets | [python-dotenv](https://pypi.org/project/python-dotenv/) | 1.2.4 |
| Language | Python | 3.10+ |

---

## Project Structure

```
AI-Study-Buddy/
├── app.py                  # Streamlit UI — entry point
├── config.py               # Settings and environment variable loader
├── prompts.py              # System prompts for all four learning modes
├── requirements.txt        # Pinned Python dependencies
├── .env                    # Your API key (NOT committed — see .gitignore)
├── .env.example            # Safe template to share in version control
├── .gitignore              # Excludes .env, venv/, __pycache__/, etc.
├── README.md               # This file
├── services/
│   ├── __init__.py         # Makes services/ a Python package
│   └── gemini_service.py   # Gemini API wrapper with error handling
└── tests/
    ├── test_cases.md       # 15 structured test cases across 5 categories
    └── test_log.md         # Execution log and results
```

---

## Setup Instructions

> **Prerequisites:** Python 3.10 or later must be installed.
> Verify with: `python --version`

### 1. Get the project

If you have Git installed:

```powershell
git clone <your-repo-url>
cd AI-Study-Buddy
```

Or download and extract the ZIP from GitHub, then open a PowerShell window inside
the `AI-Study-Buddy` folder.

---

### 2. Create the virtual environment

A virtual environment keeps this project's dependencies separate from other Python
projects on your computer.

```powershell
python -m venv venv
```

This creates a `venv/` folder inside the project directory.

---

### 3. Activate the virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

You will see `(venv)` at the start of your terminal prompt when it is active.

> **Every time you open a new terminal** to work on this project, run this command
> again before doing anything else.

**If you see an error about execution policy**, run this once and then retry:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

### 4. Install dependencies

```powershell
pip install -r requirements.txt
```

This installs Streamlit, the Google Gemini SDK, and python-dotenv at the pinned
versions listed in `requirements.txt`.

---

### 5. Configure your Gemini API key

The application requires a free Gemini API key from Google AI Studio.

**Step 1 — Get your key:**
Visit [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
and create a free API key.

**Step 2 — Create your `.env` file:**

```powershell
copy .env.example .env
```

**Step 3 — Add your key:**
Open `.env` in any text editor and replace `your_gemini_api_key_here` with your
actual key:

```
GEMINI_API_KEY=your_actual_key_here
```

> ⚠️ **Never share your `.env` file or commit it to GitHub.**
> It is already listed in `.gitignore` to prevent accidental commits.

**Optional — Override the model:**
By default the app uses `gemini-3.5-flash-lite`. To use a different model, add a
`GEMINI_MODEL` override — for example:

```
```

Replace the value with any supported Gemini model name.

---

## How to Run

Make sure your virtual environment is active (`(venv)` shown in the prompt), then:

```powershell
streamlit run app.py
```

Streamlit will print a local URL — open it in your browser:

```
Local URL:  http://localhost:8501
```

The app will load automatically. If it does not, copy the URL and paste it into
your browser manually.

**To stop the app**, press `Ctrl + C` in the terminal.

---

## Learning Modes

Select a mode from the sidebar before starting a conversation. Switching mode clears
the chat history to avoid context bleed between different learning strategies.

### Explain
*"I want to understand a concept."*

The assistant explains topics clearly, starting with a simple summary and building
to a fuller explanation with examples and analogies. Best for learning something new
or revisiting something confusing.

**Example input:** `Explain what the mitochondria does.`

---

### Quiz Me
*"Test my knowledge."*

The assistant asks one question at a time and waits for your answer before
continuing. It evaluates correct, partially correct, and incorrect answers
individually — affirming what you got right and explaining what needs work.

**Example input:** `Quiz me on the periodic table.`

---

### Hint
*"I'm stuck — help me think, don't just give me the answer."*

The assistant gives progressive hints rather than the answer directly. The first
hint is subtle, the second more specific, and the third near-revealing. This builds
problem-solving skills and deeper understanding.

**Example input:** `I need a hint for: what is the speed of a car that travels 120 km in 2 hours?`

---

### Evaluate
*"Check my work and give me feedback."*

The assistant reads your answer or written work and provides structured feedback:
what you got right, what could be improved, and specific suggestions. It always
starts with strengths before addressing corrections.

**Example input:** `Evaluate this answer — Question: What causes seasons? My answer: Seasons are caused by the Earth's tilt as it orbits the sun.`

---

## Testing

AI Study Buddy uses two separate layers of testing: **automated unit tests** (fast, mocked, zero quota) and **manual integration tests** (live Streamlit + Gemini API).

### 1. Automated Unit Tests (Mocked)

The automated test suite uses Python's built-in `unittest` and `unittest.mock` frameworks — no extra test packages are required.

**Run all automated tests (Windows PowerShell, with `venv` active):**

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

**What is tested:**
- **Prompt templates (`tests/test_prompts.py`):** Verifies all four learning modes (`Explain`, `Quiz Me`, `Hint`, `Evaluate`), key instructions in each prompt, and `get_prompt()` fallback behaviour.
- **Gemini service (`tests/test_gemini_service.py`):** Verifies missing-key detection, empty-message validation, conversation history trimming (`MAX_HISTORY_TURNS`), system instruction building, candidate fallback parsing, and error classification (`GeminiAuthError`, `GeminiQuotaError`, `GeminiNetworkError`, `GeminiResponseError`, `GeminiServiceError`).
- **App safeguards (`tests/test_app_safeguards.py`):** Verifies `app.py` imports cleanly without running UI code, validates empty/over-length/override inputs in `_validate_input()`, and tests `_handle_send()` history persistence and error rollback.

**What is mocked:**
- `google.genai.Client` and API responses are replaced with `unittest.mock` fakes.
- `config.GEMINI_API_KEY` and `config.GEMINI_MODEL` are patched in tests, so **no real API key, `.env` file, or internet connection is needed**, and **zero API quota is consumed**.
- Streamlit UI calls (`st.chat_message`, `st.spinner`, `st.markdown`, `st.warning`, `st.error`) and `st.session_state` are mocked in app tests.

### 2. GitHub Actions CI

The workflow at `.github/workflows/tests.yml` runs automatically on every `push` and `pull_request`:
1. Checks out the repository.
2. Sets up Python `3.13` on `ubuntu-latest`.
3. Installs dependencies from `requirements.txt`.
4. Runs `python -m unittest discover -s tests -p "test_*.py" -v` and reports pass/fail status.

### 3. Automated Tests vs. Real Gemini API Testing

| Aspect | Automated Unit Tests | Manual Integration Tests (`tests/test_cases.md`) |
|---|---|---|
| **API Calls** | Mocked (`unittest.mock`) — no network or quota used | Real requests to `gemini-3.5-flash-lite` via `streamlit run app.py` |
| **API Key Needed** | No | Yes (`.env` must contain a valid `GEMINI_API_KEY`) |
| **What It Proves** | Code logic, prompt wiring, trimming, safeguards, error handling work deterministically | Live response quality, tone, factuality, multi-turn context retention, UI rendering |

### 4. Manual Integration Test Status

The 15 manual scenarios in `tests/test_cases.md` and their observed outcomes are logged separately in `tests/test_log.md` (`7 PASS`, `2 FAIL`, `6 NOT RUN` against `gemini-3.5-flash-lite`).

To run manual tests yourself:
1. Launch the app: `streamlit run app.py`
2. Select the mode from `tests/test_cases.md`, enter the exact User Input, and record results in `tests/test_log.md`.

---

## Limitations

### 1. Hallucination risk
The Gemini model may occasionally produce plausible-sounding but incorrect
information, particularly for specific facts, dates, statistics, or citations. The
system prompts instruct the model to acknowledge uncertainty, but this cannot be
fully enforced. **Always verify critical factual claims against authoritative sources.**

### 2. Model dependency
The application is tightly coupled to the Google Gemini API and the `gemini-3.5-flash-lite`
model. If Google changes the model's behaviour, deprecates it, or modifies the API,
the application may need updates. The model name is overridable via `.env` without
code changes.

### 3. API quota and network dependency
Every conversation turn requires a live internet connection and consumes Gemini API
quota. The free tier has rate limits. If quota is exhausted or the network is
unavailable, the app displays an error and cannot respond until the issue resolves.

### 4. No retrieval-augmented generation (RAG)
The assistant has no access to your textbooks, course notes, syllabuses, or any
external documents. All responses come from the model's training data alone. It
cannot answer questions about content specific to your course materials.

### 5. Prompt-injection safeguard limitations
Input validation in `app.py` (`_validate_input()`) uses basic keyword-based
checks (`_OVERRIDE_KEYWORDS`) alongside empty-input and length checks (`4,000`
characters). While this blocks certain common instruction-override attempts before
calling the API, it is **not** comprehensive protection against prompt injection:
- Unfamiliar, rephrased, or cleverly worded attacks can bypass keyword matching
  (and benign study prompts containing similar phrases may occasionally be
  flagged).
- System prompts in `prompts.py` guide model behaviour, but model compliance
  against adversarial prompts is not guaranteed.
- Consequently, the application is neither injection-proof nor fully secure, and
  students should not treat it as a secure environment for confidential,
  sensitive, or private information.

### 6. Conversation history limitations
History is stored in browser session state only. It is lost when you close the
browser tab or restart the app. Additionally, only the most recent
`MAX_HISTORY_TURNS` turns (default: 20) are sent to the API, so very long
conversations lose early context.

### 7. Privacy considerations
Every message you type is sent to Google's Gemini API over the internet. Do not
enter personally identifiable information, sensitive personal data, passwords,
confidential school records, or any information you would not be comfortable sharing
with a third-party AI provider. Review [Google's AI privacy policy](https://policies.google.com/privacy)
before use in institutional or regulated environments.

---

## Future Improvements

- **RAG / document upload** — allow students to upload notes or PDFs so the
  assistant can answer questions about their specific course materials.
- **Persistent history** — save conversations to a local database (e.g. SQLite)
  so sessions can be resumed.
- **Automated testing with mocks** — use `pytest` with a mock Gemini client to
  enable fast, quota-free regression testing.
- **Multi-language support** — extend prompts to support languages other than
  English.
- **Progress tracking** — record quiz scores and track improvement over time.
- **Subject-specific modes** — specialised prompts for maths (with equation
  rendering), coding (with syntax-highlighted output), and essay writing.
- **User accounts** — allow multiple users on a shared deployment with individual
  history and settings.
- **GitHub Actions CI** — run syntax checks and import tests automatically on
  every push.

---

## License

MIT
