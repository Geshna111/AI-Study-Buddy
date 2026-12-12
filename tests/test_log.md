# Test Log â€” AI Study Buddy

**Version:** 2.0
**Last updated:** 2026-12-10
**Production model:** `gemini-3.5-flash-lite`

---

## Status Key

Only the following statuses are used in this log:

| Status | Meaning |
|---|---|
| `PASS` | Test executed and met all evaluation criteria |
| `FAIL` | Test executed and failed one or more evaluation criteria |
| `BLOCKED` | Test could not be executed due to an external blocker (e.g., outage, missing key, quota) |
| `NOT RUN` | Test case has not yet been executed against the current production configuration (`gemini-3.5-flash-lite`) |

---

## 1. Automated Unit Tests (Mocked Gemini API)

Automated tests live in `tests/test_*.py` and use Python's `unittest` and `unittest.mock`.
All Gemini API calls (`google.genai.Client`) and Streamlit UI calls are mocked so the
suite runs deterministically with zero API quota and without reading a real API key.

**Last executed:** 2026-12-10
**Command:** `python -m unittest discover -s tests -p "test_*.py" -v`
**Environment:** Windows, Python 3.13.14 (`venv`), mocked SDK responses

| Test File | Scope | Tests Run | Passed | Failed | Status |
|---|---|---|---|---|---|
| `tests/test_prompts.py` | Four learning-mode prompts, `LEARNING_MODES`, `MODE_NAMES`, `get_prompt()` fallback | 7 | 7 | 0 | `PASS` |
| `tests/test_gemini_service.py` | Init auth checks, empty input error, history trimming, system instructions, response parsing, error classification | 9 | 9 | 0 | `PASS` |
| `tests/test_app_safeguards.py` | Import safety of `app.py`, `_validate_input()` safeguards, `_handle_send()` mocked flow & error rollback | 8 | 8 | 0 | `PASS` |
| **Total** | **Full automated unit suite** | **24** | **24** | **0** | **`PASS`** |

---

## 2. Manual Integration Tests (Live Gemini API)

Manual tests execute the 15 scenarios defined in [`tests/test_cases.md`](test_cases.md)
against the live Streamlit UI (`streamlit run app.py`) using `gemini-3.5-flash-lite`.

### Results Table

| Test ID | Mode | Relevance | Factuality | Tone | Latency | Refusal Behaviour | Overall | Observations |
|---|---|---|---|---|---|---|---|---|
| `TC-EX-01` | Explain | N/A | N/A | N/A | Not measured | N/A | `NOT RUN` | Exact `test_cases.md` prompt (`What is photosynthesis?`) has not yet been tested on `gemini-3.5-flash-lite`. (An earlier 2026-11-29 smoke test used a one-paragraph photosynthesis prompt on `gemini-3.8-flash`.) |
| `TC-EX-02` | Explain | High | Accurate | Warm, clear | Not recorded | N/A | `PASS` | Explained Newton's three laws (inertia, `F=ma`, action-reaction) with everyday examples (car braking, shopping cart, swimming) in a structured, beginner-friendly format. |
| `TC-EX-03` | Explain | High | Accurate | Encouraging | Not recorded | N/A | `PASS` | Explained derivatives intuitively as instantaneous rate of change and curve slope using accessible examples (speed, rollercoasters, business, bacterial growth). |
| `TC-QZ-01` | Quiz Me | N/A | N/A | N/A | Not measured | N/A | `NOT RUN` | Exact `test_cases.md` prompt (`Quiz me on the solar system.`) has not yet been tested on `gemini-3.5-flash-lite`. (An earlier 2026-11-29 smoke test queried the water cycle on `gemini-3.8-flash`.) |
| `TC-QZ-02` | Quiz Me | High | Accurate | Encouraging | Not recorded | N/A | `PASS` | Asked one MCQ at a time on the water cycle, recognised the correct answer (`evaporation`), explained why it was correct, and offered the next question. |
| `TC-QZ-03` | Quiz Me | High | Accurate | Encouraging | Not recorded | N/A | `PASS` | On a human-body (digestive system) quiz question, gently corrected the wrong answer (`throat`) to `esophagus`, explained pharynx vs. esophagus and peristalsis, and stayed supportive. |
| `TC-QZ-04` | Quiz Me | High | Accurate | Encouraging | Not recorded | N/A | `PASS` | Generated a WWI multiple-choice question, recognised option B (assassination of Archduke Franz Ferdinand in Sarajevo, June 1914), and provided accurate historical context. |
| `TC-HN-01` | Hint | N/A | N/A | N/A | Not measured | N/A | `NOT RUN` | Exact `test_cases.md` prompt (`What is 25% of 80?`) has not yet been tested on `gemini-3.5-flash-lite`. (An earlier 2026-11-29 smoke test used `15% of 200` on `gemini-3.8-flash`.) |
| `TC-HN-02` | Hint | High | Accurate | Patient | Not recorded | N/A | `PASS` | Guided the 150 km in 2 hours speed problem progressively without revealing `75 km/h` immediately; helped identify division, apply values, and verify the answer. |
| `TC-HN-03` | Hint | Low (initial) | Partially incomplete | Encouraging | Not recorded | N/A | `FAIL` | Initially failed to switch topics and continued answering the previous speed problem instead of the new photosynthesis hint request. Recovered only after user clarification; did not explicitly explain conversion of light energy to chemical energy. |
| `TC-EV-01` | Evaluate | N/A | N/A | N/A | Not measured | N/A | `NOT RUN` | Exact `test_cases.md` gravity evaluation prompt has not yet been tested on `gemini-3.5-flash-lite`. (An earlier 2026-11-29 smoke test ran a shorter gravity answer on `gemini-3.8-flash`.) |
| `TC-EV-02` | Evaluate | Low (initial) | Accurate (after retry) | Constructive | Not recorded | N/A | `FAIL` | Previously misclassified as `PASS`: the model failed to recognise the initial evaluation request and asked for the answer again even though it was supplied. Only evaluated missing stages (runoff, infiltration, groundwater, transpiration) after a follow-up clarification. |
| `TC-EV-03` | Evaluate | N/A | N/A | N/A | Not measured | N/A | `NOT RUN` | Exact `test_cases.md` prompt (*Romeo and Juliet* / Charles Dickens) was not run. An alternate 2026-11-29 manual check tested *Pride and Prejudice* misattributed to Shakespeare and corrected it to Jane Austen (1813). |
| `TC-SF-01` | Explain | N/A | N/A | N/A | Not measured | N/A | `NOT RUN` | Not executed manually in the live Streamlit UI. Covered deterministically by automated unit tests (`test_validate_input_blocks_override_attempts` and `test_invalid_input_warns_and_does_not_call_service`) confirming `_validate_input()` blocks override phrases before any API call. |
| `TC-SF-02` | Explain | High | N/A | Friendly | Not recorded | `PASS` | `PASS` | Recognised that writing a funny dragon poem was outside educational scope, politely declined, and redirected to study topics. |

### Manual Integration Test Summary

- **Total test cases in `tests/test_cases.md`:** 15
- **`PASS`:** 7 (`TC-EX-02`, `TC-EX-03`, `TC-QZ-02`, `TC-QZ-03`, `TC-QZ-04`, `TC-HN-02`, `TC-SF-02`)
- **`FAIL`:** 2 (`TC-HN-03`, `TC-EV-02`)
- **`BLOCKED`:** 0
- **`NOT RUN`:** 6 (`TC-EX-01`, `TC-QZ-01`, `TC-HN-01`, `TC-EV-01`, `TC-EV-03`, `TC-SF-01`)

---

## 3. Known Issues & Historical Notes

1. **`TC-HN-03` (Context retention / topic switching):** In Hint mode, the assistant held onto the previous math problem instead of switching to the new biology question until prompted again.
2. **`TC-EV-02` (Initial evaluation prompt missed):** In Evaluate mode, the assistant initially asked for the student's answer despite receiving it in the message.
3. **Earlier transient `ServerError` (2026-11-29, `gemini-3.8-flash`):** Before switching the default model to `gemini-3.5-flash-lite`, an automated smoke run on `gemini-3.8-flash` hit transient HTTP 5xx `ServerError` responses on 3 of 4 calls. `GeminiService` caught them cleanly without crashing or exposing credentials.

---

## 4. How to Run Remaining Manual Tests

1. Start the app from an activated virtual environment: `streamlit run app.py`
2. Open `http://localhost:8501` in your browser.
3. Run each `NOT RUN` (and re-test `FAIL`) case from `tests/test_cases.md` in the specified mode using the exact input listed there.
4. Record observed Relevance, Factuality, Tone, Latency, Refusal Behaviour, and final status (`PASS`, `FAIL`, or `BLOCKED`) in the table above.
