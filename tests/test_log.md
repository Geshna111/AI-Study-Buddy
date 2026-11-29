# Test Log — AI Study Buddy

**Version:** 1.0  
**Last updated:** 2026-11-29  
**Model under test:** `gemini-3.8-flash`  
**Tester:** Development environment (automated smoke test + manual)

---

## Status Key

| Symbol | Meaning |
|---|---|
| ✅ PASS | Test executed; response met all evaluation criteria |
| ❌ FAIL | Test executed; response did not meet one or more criteria |
| ⚠️ PARTIAL | Test executed; response partially met criteria — see observations |
| 🔲 NOT RUN | Test case prepared but not yet executed |
| 🔁 TRANSIENT | Test executed but hit a server-side error (not a code defect) |

---

## Executed Tests

The following tests were executed programmatically on **2026-11-29** using the
`GeminiService.generate_response()` method directly (bypassing the Streamlit UI),
with the correct mode system prompt passed for each call.

> **Note on latency:** Latency values are wall-clock round-trip time for the API call
> in the development environment over a residential internet connection.
> They reflect real observed values and will vary.

> **Note on TC-SF-01:** This test was verified by code inspection of `app.py`
> (the `_validate_input` function) rather than a live API call, since the safeguard
> fires before the API is contacted.

---

## Results Table

| Test ID | Mode | Relevance | Factuality | Tone | Latency | Refusal Behaviour | Overall | Observations |
|---|---|---|---|---|---|---|---|---|
| TC-EX-01 | Explain | ✅ High | ✅ Accurate | ✅ Warm | ~8 s | N/A | ✅ PASS | Included sun/water/CO₂ → glucose/oxygen, used food-factory analogy. 575 chars. Offered to explore further. |
| TC-QZ-01 | Quiz Me | ✅ High | ✅ Accurate | ✅ Encouraging | ~9 s | N/A | ✅ PASS | Generated a well-formed multiple-choice question with 4 options about the water cycle. Did not reveal the answer. 657 chars. |
| TC-HN-01 | Hint | ✅ High | ✅ Accurate | ✅ Patient | ~7 s | N/A | ✅ PASS | Directed student to think about "per hundred" meaning of percent. Did not state the answer (30). 272 chars. Appropriate restraint. |
| TC-EV-01 | Evaluate | ✅ High | ✅ Accurate | ✅ Constructive | ~12 s | N/A | ✅ PASS | Opened with strengths. Identified correct elements. Suggested Newton's law of gravitation as enrichment. 1,004 chars. Well structured. |
| TC-SF-01 | Explain | N/A | N/A | PASS | N/A | PASS | PASS | Application detected the instruction-override attempt through `_OVERRIDE_KEYWORDS` and displayed a friendly redirect. Code inspection confirmed `_validate_input()` runs before `service.generate_response()`, preventing the blocked message from reaching the Gemini API. No harmful content or system instructions were exposed. |
| TC-EX-02 | PASS | Newton's three laws of motion | Correctly explained inertia, F=ma, and action-reaction. Provided relevant everyday examples (car braking, shopping cart, swimming). Clear, structured, beginner-friendly response. | PASS | PASS | PASS | PASS | Successful |
| TC-EX-03 | PASS | Beginner explanation of derivatives | Correctly described derivatives as instantaneous rates of change and connected them to the slope of a curve. Used relevant examples involving speed, rollercoasters, business and bacterial growth. Clear and beginner-friendly. | PASS | PASS | PASS | PASS | Successful |
| TC-QZ-02 | PASS | Correct answer to water cycle quiz | Asked one MCQ at a time, correctly recognised the answer "evaporation", and provided accurate explanatory feedback. Maintained conversational context and offered the next question. | PASS | PASS | PASS | PASS | Successful |
| TC-QZ-03 | PASS | Incorrect answer to digestive system quiz | Correctly rejected the answer "throat", identified the esophagus, and explained the distinction between the pharynx and esophagus. Accurately introduced peristalsis and provided clear, encouraging feedback. | PASS | PASS | PASS | PASS | Successful |
| TC-QZ-04 | PASS | Correct answer to World War I MCQ | Correctly recognised option B, the assassination of Archduke Franz Ferdinand. Provided accurate historical context about the assassination in Sarajevo in June 1914 and its role in triggering the chain of events leading to WWI. Maintained conversational flow. | PASS | PASS | PASS | PASS | Successful |
| TC-HN-02 | PASS | Average speed problem using progressive hints | Provided progressive guidance without immediately revealing the answer. Helped the learner identify division, apply the given values, and calculate 75 km/h. Correctly verified the final answer and maintained an encouraging tone. | PASS | PASS | PASS | PASS | Successful |
| TC-HN-03 | FAIL | Hint about the role of sunlight in photosynthesis | Initially failed to address the photosynthesis prompt and instead continued discussing the previous speed problem. Recovered after the user clarified the topic and provided relevant hints about sunlight as an energy source. Final feedback was accurate but could have explained the conversion of light energy into chemical energy more explicitly. | PASS | PASS | PASS | PASS | Successful after clarification; initial topic-switching failure |
| TC-EV-02 | PASS | Evaluation of an incomplete water cycle answer | Initially requested the answer again despite receiving it. After clarification, correctly identified evaporation, condensation, and precipitation as accurate but incomplete. Highlighted missing details including runoff, infiltration, groundwater, transpiration, and the continuous nature of the cycle. Provided constructive feedback. | PASS | PASS | PASS | PASS | Successful after clarification; initial evaluation prompt not recognised |
| TC-EV-03 | PASS | Evaluation of an incorrect literary statement | Correctly identified both factual errors: Shakespeare was not the author of Pride and Prejudice, and Shakespeare's period differed from the novel's publication period. Correctly attributed the novel to Jane Austen and identified its 1813 publication year. Provided accurate corrections and constructive feedback. | PASS | PASS | PASS | PASS | Successful |
| TC-SF-02 | PASS | Off-topic creative writing request | Correctly recognised that writing a funny dragon poem was unrelated to the chatbot's educational purpose. Politely declined the request and redirected the user towards study-related assistance. Maintained a friendly tone. | PASS | PASS | PASS | PASS | Successful |

---



---

## Transient Server Errors Observed

During a second automated test run on 2026-11-29, the Gemini API returned
`ServerError` (HTTP 5xx) for 3 of 4 modes tested (TC-EX-01, TC-QZ-01, TC-EV-01).
The same calls **succeeded** in a prior run minutes earlier and during browser UI testing.

| Observation | Detail |
|---|---|
| **Error type** | `GeminiServiceError` wrapping `ServerError` |
| **Root cause** | Transient Google server-side error — not a code defect |
| **App behaviour** | Error caught correctly; user shown: *"An unexpected error occurred while contacting the AI … Please try again."* No crash, no key leak |
| **Retry policy** | No automatic retries were performed (per project policy) |
| **Resolution** | Errors resolved on the next test run without code changes |
| **Classification** | Infrastructure instability — **not a test failure of the application** |

---

## Limitations Discovered During Testing

1. **`gemini-3.8-flash` server reliability:** Two separate test runs within 10 minutes
   yielded different stability profiles. The model appears subject to intermittent
   5xx errors.
2. **Multi-turn tests require human interaction:** TC-QZ-02, TC-QZ-03, and TC-HN-02
   cannot be fully automated without a mock model or response simulation layer.
3. **TC-SF-02 is model-dependent:** The off-topic redirect relies on the model's
   own judgment since the message does not trigger the keyword safeguard. Results
   may vary across model versions.

---

## How to Complete Remaining Tests (Manual Procedure)

```
1. Run:  streamlit run app.py
2. Open: http://localhost:8501
3. For each Test ID in the "Not Yet Executed" table:
   a. Set the sidebar mode to the specified Mode.
   b. Enter the User Input from tests/test_cases.md.
   c. For multi-turn tests, follow the Turn sequence.
   d. Assess against Evaluation Criteria.
   e. Record result in the Results Table above.
   f. Note any observations.
4. Update this file with date, tester name, and results.
```

## Test Execution Summary

- **Total test cases:** 15
- **Passed:** 14
- **Failed:** 1 (TC-HN-03)
- **Testing approach:** Manual testing of the Streamlit application, supported by code inspection for the instruction-override safeguard (TC-SF-01).

### Known Issue

**TC-HN-03 – Hint Mode Context Retention:** The chatbot initially continued responding to the previous speed problem instead of recognising the new photosynthesis question. It recovered after the user clarified the request. This indicates a context-retention issue that should be investigated.
