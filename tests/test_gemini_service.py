"""Automated unit tests for GeminiService with mocked Google GenAI SDK calls."""

from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from services.gemini_service import (
    GeminiAuthError,
    GeminiNetworkError,
    GeminiQuotaError,
    GeminiResponseError,
    GeminiService,
    GeminiServiceError,
)


FAKE_API_KEY = "unit-test-placeholder-key"


class TestGeminiServiceInit(unittest.TestCase):
    """Verify service initialisation without requiring a real .env key."""

    def test_missing_api_key_raises_auth_error(self) -> None:
        for bad_key in ("", "   ", None):
            with self.subTest(bad_key=bad_key):
                with patch("services.gemini_service.config.GEMINI_API_KEY", bad_key):
                    with self.assertRaises(GeminiAuthError):
                        GeminiService()

    @patch("services.gemini_service.genai.Client")
    def test_valid_key_initialises_client_with_configured_model(self, mock_client_cls: MagicMock) -> None:
        with (
            patch("services.gemini_service.config.GEMINI_API_KEY", FAKE_API_KEY),
            patch("services.gemini_service.config.GEMINI_MODEL", "gemini-3.5-flash-lite"),
            patch("services.gemini_service.config.MAX_HISTORY_TURNS", 10),
        ):
            service = GeminiService()

        mock_client_cls.assert_called_once_with(api_key=FAKE_API_KEY)
        self.assertEqual(service._model, "gemini-3.5-flash-lite")
        self.assertEqual(service._max_history_turns, 10)


class TestGeminiServiceBehavior(unittest.TestCase):
    """Verify history trimming, response parsing, and error classification."""

    def setUp(self) -> None:
        self.client_patcher = patch("services.gemini_service.genai.Client")
        self.mock_client_cls = self.client_patcher.start()
        self.mock_client = MagicMock()
        self.mock_client_cls.return_value = self.mock_client

        with (
            patch("services.gemini_service.config.GEMINI_API_KEY", FAKE_API_KEY),
            patch("services.gemini_service.config.GEMINI_MODEL", "gemini-3.5-flash-lite"),
            patch("services.gemini_service.config.MAX_HISTORY_TURNS", 2),
        ):
            self.service = GeminiService()

    def tearDown(self) -> None:
        self.client_patcher.stop()

    def test_empty_message_raises_value_error_without_api_call(self) -> None:
        for msg in ("", "   \n\t "):
            with self.subTest(msg=repr(msg)):
                with self.assertRaises(ValueError):
                    self.service.generate_response(message=msg)
        self.mock_client.models.generate_content.assert_not_called()

    def test_history_trimming_keeps_only_recent_turns_and_valid_roles(self) -> None:
        # MAX_HISTORY_TURNS = 2 => at most 4 history entries + 1 new user turn = 5 Contents
        history = [
            {"role": "user", "content": "Turn 1 user"},
            {"role": "model", "content": "Turn 1 model"},
            {"role": "user", "content": "Turn 2 user"},
            {"role": "model", "content": "Turn 2 model"},
            {"role": "user", "content": "Turn 3 user"},
            {"role": "model", "content": "Turn 3 model"},
            {"role": "system", "content": "Invalid role should be skipped"},
            {"role": "user", "content": "   "},  # Blank content should be skipped
        ]
        # Last 4 entries from history are Turn 3 user, Turn 3 model, invalid role, blank user.
        # Valid entries kept from that tail: Turn 3 user, Turn 3 model -> plus new message = 3.
        self.mock_client.models.generate_content.return_value = SimpleNamespace(text="Mocked reply")

        reply = self.service.generate_response(
            message="  Latest question  ",
            history=history,
            learning_mode="Explain",
            system_instruction="Base prompt",
        )

        self.assertEqual(reply, "Mocked reply")
        call_kwargs = self.mock_client.models.generate_content.call_args.kwargs
        contents = call_kwargs["contents"]
        texts = [c.parts[0].text for c in contents]
        roles = [c.role for c in contents]
        self.assertEqual(texts, ["Turn 3 user", "Turn 3 model", "Latest question"])
        self.assertEqual(roles, ["user", "model", "user"])

    def test_history_trimming_exact_window_limit(self) -> None:
        # 4 turns (8 entries) with MAX_HISTORY_TURNS = 2 => keeps last 4 entries + current message = 5
        history = []
        for idx in range(1, 5):
            history.append({"role": "user", "content": f"Q{idx}"})
            history.append({"role": "model", "content": f"A{idx}"})

        self.mock_client.models.generate_content.return_value = SimpleNamespace(text="OK")
        self.service.generate_response(message="Q5", history=history)

        contents = self.mock_client.models.generate_content.call_args.kwargs["contents"]
        self.assertEqual([c.parts[0].text for c in contents], ["Q3", "A3", "Q4", "A4", "Q5"])

    def test_system_instruction_includes_learning_mode(self) -> None:
        self.mock_client.models.generate_content.return_value = SimpleNamespace(text="Hint 1")
        self.service.generate_response(
            message="Help me",
            learning_mode="Hint",
            system_instruction="Custom base instruction.",
        )

        cfg = self.mock_client.models.generate_content.call_args.kwargs["config"]
        self.assertIn("Custom base instruction.", cfg.system_instruction)
        self.assertIn("Active learning mode: Hint.", cfg.system_instruction)

    def test_fallback_candidate_extraction_when_text_property_missing(self) -> None:
        fake_response = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(parts=[SimpleNamespace(text="  Fallback text  ")])
                )
            ]
        )
        self.mock_client.models.generate_content.return_value = fake_response

        reply = self.service.generate_response(message="Explain gravity")
        self.assertEqual(reply, "Fallback text")

    def test_empty_api_response_raises_response_error(self) -> None:
        self.mock_client.models.generate_content.return_value = SimpleNamespace(
            text="   ", candidates=[]
        )
        with self.assertRaises(GeminiResponseError):
            self.service.generate_response(message="Explain gravity")

    def test_error_classification_maps_exceptions_and_hides_secrets(self) -> None:
        cases = [
            (RuntimeError("401 Unauthorized: invalid api_key=SECRET123"), GeminiAuthError),
            (RuntimeError("403 Permission denied for API key"), GeminiAuthError),
            (RuntimeError("429 Resource exhausted: quota exceeded"), GeminiQuotaError),
            (RuntimeError("Rate limit reached, too many requests"), GeminiQuotaError),
            (ConnectionError("Connection timeout while reaching host"), GeminiNetworkError),
            (RuntimeError("SSL socket unreachable"), GeminiNetworkError),
            (RuntimeError("500 Internal ServerError"), GeminiServiceError),
        ]
        for exc, expected_cls in cases:
            with self.subTest(exc=str(exc)):
                self.mock_client.models.generate_content.side_effect = exc
                with patch("services.gemini_service.time.sleep"):
                    with self.assertRaises(expected_cls) as ctx:
                        self.service.generate_response(message="What is DNA?")
                self.assertNotIn("SECRET123", str(ctx.exception))


class TestGeminiServiceStreamingAndRetries(unittest.TestCase):
    """Verify streaming chunks, retry limits, backoff, and non-retryable errors."""

    def setUp(self) -> None:
        self.client_patcher = patch("services.gemini_service.genai.Client")
        self.mock_client_cls = self.client_patcher.start()
        self.mock_client = MagicMock()
        self.mock_client_cls.return_value = self.mock_client

        with (
            patch("services.gemini_service.config.GEMINI_API_KEY", FAKE_API_KEY),
            patch("services.gemini_service.config.GEMINI_MODEL", "gemini-3.5-flash-lite"),
            patch("services.gemini_service.config.MAX_HISTORY_TURNS", 2),
        ):
            self.service = GeminiService()

    def tearDown(self) -> None:
        self.client_patcher.stop()

    def test_stream_empty_message_raises_value_error_without_api_call(self) -> None:
        with self.assertRaises(ValueError):
            self.service.stream_response(message="   ")
        self.mock_client.models.generate_content_stream.assert_not_called()

    def test_stream_multiple_chunks_preserves_spacing_and_order(self) -> None:
        chunk_1 = SimpleNamespace(text="Photosynthesis ")
        chunk_2 = SimpleNamespace(text="converts ")
        chunk_3 = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(parts=[SimpleNamespace(text="light into sugar.")])
                )
            ]
        )
        self.mock_client.models.generate_content_stream.return_value = iter([chunk_1, chunk_2, chunk_3])

        chunks = list(self.service.stream_response(message="What is photosynthesis?", learning_mode="Explain"))
        self.assertEqual(chunks, ["Photosynthesis ", "converts ", "light into sugar."])
        self.assertEqual("".join(chunks), "Photosynthesis converts light into sugar.")

    def test_stream_empty_response_raises_response_error_without_retry(self) -> None:
        self.mock_client.models.generate_content_stream.return_value = iter([SimpleNamespace(text="   ")])

        with patch("services.gemini_service.time.sleep") as mock_sleep:
            with self.assertRaises(GeminiResponseError):
                list(self.service.stream_response(message="What is gravity?"))

        self.assertEqual(self.mock_client.models.generate_content_stream.call_count, 1)
        mock_sleep.assert_not_called()

    def test_stream_retries_temporary_failures_with_backoff_then_succeeds(self) -> None:
        server_err = RuntimeError("503 Service Unavailable")
        net_err = ConnectionError("Connection reset by peer")
        self.mock_client.models.generate_content_stream.side_effect = [
            net_err,
            server_err,
            iter([SimpleNamespace(text="Recovered "), SimpleNamespace(text="answer.")]),
        ]

        with patch("services.gemini_service.time.sleep") as mock_sleep:
            chunks = list(self.service.stream_response(message="Explain inertia"))

        self.assertEqual("".join(chunks), "Recovered answer.")
        self.assertEqual(self.mock_client.models.generate_content_stream.call_count, 3)
        self.assertEqual([c.args[0] for c in mock_sleep.call_args_list], [0.5, 1.0])

    def test_stream_exhausted_retries_raises_classified_error(self) -> None:
        self.mock_client.models.generate_content_stream.side_effect = ConnectionError("Network timeout")

        with patch("services.gemini_service.time.sleep") as mock_sleep:
            with self.assertRaises(GeminiNetworkError):
                list(self.service.stream_response(message="Explain osmosis"))

        self.assertEqual(self.mock_client.models.generate_content_stream.call_count, 3)
        self.assertEqual([c.args[0] for c in mock_sleep.call_args_list], [0.5, 1.0])

    def test_stream_exhausted_5xx_retries_raises_service_error(self) -> None:
        class ServerError(Exception):
            code = 500

        self.mock_client.models.generate_content_stream.side_effect = ServerError("Internal error")

        with patch("services.gemini_service.time.sleep") as mock_sleep:
            with self.assertRaises(GeminiServiceError):
                list(self.service.stream_response(message="Quiz me on cells"))

        self.assertEqual(self.mock_client.models.generate_content_stream.call_count, 3)
        self.assertEqual([c.args[0] for c in mock_sleep.call_args_list], [0.5, 1.0])

    def test_stream_does_not_retry_auth_quota_or_client_errors(self) -> None:
        cases = [
            (RuntimeError("401 Unauthorized: invalid API key"), GeminiAuthError),
            (RuntimeError("429 Resource exhausted: quota exceeded"), GeminiQuotaError),
            (RuntimeError("400 Bad Request: invalid argument"), GeminiServiceError),
        ]
        for exc, expected_cls in cases:
            with self.subTest(exc=str(exc)):
                self.mock_client.models.generate_content_stream.reset_mock()
                self.mock_client.models.generate_content_stream.side_effect = exc

                with patch("services.gemini_service.time.sleep") as mock_sleep:
                    with self.assertRaises(expected_cls):
                        list(self.service.stream_response(message="Explain atoms"))

                self.assertEqual(self.mock_client.models.generate_content_stream.call_count, 1)
                mock_sleep.assert_not_called()

    def test_stream_does_not_retry_after_partial_output_emitted(self) -> None:
        def failing_after_first_chunk():
            yield SimpleNamespace(text="Partial ")
            raise ConnectionError("Connection dropped mid-stream")

        self.mock_client.models.generate_content_stream.return_value = failing_after_first_chunk()

        with patch("services.gemini_service.time.sleep") as mock_sleep:
            gen = self.service.stream_response(message="Explain mitosis")
            self.assertEqual(next(gen), "Partial ")
            with self.assertRaises(GeminiNetworkError):
                next(gen)

        self.assertEqual(self.mock_client.models.generate_content_stream.call_count, 1)
        mock_sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
