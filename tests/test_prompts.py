"""Automated tests for prompt templates and mode lookup in prompts.py."""

import unittest

import prompts


class TestLearningModePrompts(unittest.TestCase):
    """Verify all four learning modes and get_prompt() fallback behaviour."""

    EXPECTED_MODES = ["Explain", "Quiz Me", "Hint", "Evaluate"]

    def test_mode_registry_contains_exact_four_modes(self) -> None:
        self.assertEqual(prompts.MODE_NAMES, self.EXPECTED_MODES)
        self.assertEqual(list(prompts.LEARNING_MODES.keys()), self.EXPECTED_MODES)

    def test_all_four_prompts_are_non_empty_and_distinct(self) -> None:
        values = [prompts.get_prompt(mode) for mode in self.EXPECTED_MODES]
        for mode, text in zip(self.EXPECTED_MODES, values):
            self.assertIsInstance(text, str, msg=f"{mode} prompt must be a string")
            self.assertGreater(len(text.strip()), 100, msg=f"{mode} prompt is too short")
        self.assertEqual(len(set(values)), 4, "Each mode must have a distinct prompt")

    def test_explain_prompt_guidelines(self) -> None:
        text = prompts.get_prompt("Explain").lower()
        self.assertIn("explain mode", text)
        self.assertIn("examples", text)
        self.assertIn("uncertain", text)
        self.assertIn("never fabricate", text)

    def test_quiz_prompt_guidelines(self) -> None:
        text = prompts.get_prompt("Quiz Me").lower()
        self.assertIn("quiz mode", text)
        self.assertIn("one clear, focused question", text)
        self.assertIn("wait for their answer", text)

    def test_hint_prompt_guidelines(self) -> None:
        text = prompts.get_prompt("Hint").lower()
        self.assertIn("hint mode", text)
        self.assertIn("progressive hints", text)
        self.assertIn("never give the full answer in the first response", text)

    def test_evaluate_prompt_guidelines(self) -> None:
        text = prompts.get_prompt("Evaluate").lower()
        self.assertIn("evaluate mode", text)
        self.assertIn("strengths", text)
        self.assertIn("improvements", text)
        self.assertIn("summary", text)

    def test_get_prompt_unknown_mode_falls_back_to_system_prompt(self) -> None:
        self.assertEqual(prompts.get_prompt("UnknownMode"), prompts.SYSTEM_PROMPT)
        self.assertEqual(prompts.get_prompt(""), prompts.SYSTEM_PROMPT)


if __name__ == "__main__":
    unittest.main()
