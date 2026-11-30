import unittest
from unittest.mock import Mock, patch

import requests

from gateway import GatewayError, get_api_key, send_chat, validate_key, validate_model
from models import GOOGLE_GEMINI, HUGGINGFACE, OPENROUTER


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.messages = [{"role": "user", "content": "Привет"}]
        self.key = "test-key-not-a-real-secret"

    @patch("gateway.requests.request")
    def test_key_check_uses_each_provider_endpoint(self, request):
        cases = (
            (HUGGINGFACE, {"name": "test-user"}, "huggingface.co/api/whoami-v2"),
            (OPENROUTER, {"data": {}}, "openrouter.ai/api/v1/key"),
            (
                GOOGLE_GEMINI,
                {"models": []},
                "generativelanguage.googleapis.com/v1beta/models",
            ),
        )
        for provider, body, url in cases:
            with self.subTest(provider=provider):
                request.reset_mock()
                request.return_value = Mock(status_code=200)
                request.return_value.json.return_value = body
                validate_key(provider, self.key)
                self.assertIn(url, request.call_args.args[1])
                self.assertNotIn(self.key, request.call_args.args[1])
                self.assertEqual(
                    request.call_args.kwargs["headers"].get("x-goog-api-key"),
                    self.key if provider == GOOGLE_GEMINI else None,
                )

    @patch("gateway.requests.request")
    def test_model_check_makes_minimal_provider_request(self, request):
        request.return_value = Mock(status_code=200)
        request.return_value.json.return_value = {
            "choices": [{"message": {"content": "OK"}}]
        }

        validate_model(HUGGINGFACE, self.key, "org/model")

        self.assertEqual(request.call_args.kwargs["json"]["model"], "org/model")
        self.assertEqual(request.call_args.kwargs["json"]["max_tokens"], 1)

    @patch("gateway.requests.request")
    def test_chat_uses_selected_provider_and_returns_text(self, request):
        request.return_value = Mock(status_code=200)
        request.return_value.json.return_value = {
            "choices": [{"message": {"content": "Здравствуйте!"}}]
        }

        answer = send_chat(OPENROUTER, self.key, self.messages, "vendor/model")

        self.assertEqual(answer, "Здравствуйте!")
        self.assertEqual(request.call_args.kwargs["json"]["model"], "vendor/model")
        self.assertEqual(request.call_args.kwargs["json"]["max_tokens"], 1024)

    @patch("gateway.requests.request")
    def test_google_chat_maps_assistant_history_to_model_role(self, request):
        request.return_value = Mock(status_code=200)
        request.return_value.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "OK"}]}}]
        }
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi"},
        ]

        self.assertEqual(
            send_chat(GOOGLE_GEMINI, self.key, messages, "gemini-test"), "OK"
        )
        self.assertEqual(
            request.call_args.kwargs["json"]["contents"][1]["role"], "model"
        )

    def test_huggingface_key_fallback_order(self):
        self.assertEqual(
            get_api_key(HUGGINGFACE, " user-key ", {"RR": "secret-key"}, {"RR": "env-key"}),
            "user-key",
        )
        self.assertEqual(
            get_api_key(HUGGINGFACE, "", {"RR": " secret-key "}, {"RR": "env-key"}),
            "secret-key",
        )
        self.assertEqual(
            get_api_key(HUGGINGFACE, "", {}, {"RR": " env-key "}), "env-key"
        )
        self.assertEqual(
            get_api_key(OPENROUTER, "", {"RR": "ignored"}, {"RR": "ignored"}), ""
        )

    @patch("gateway.requests.request")
    def test_maps_provider_status_errors_without_exposing_response_body(self, request):
        cases = {
            400: "формат запроса",
            401: "неверный или отозван",
            403: "нет прав доступа",
            404: "не найдены",
            429: "лимит запросов",
            503: "Ошибка провайдера",
        }
        for status, expected in cases.items():
            with self.subTest(status=status):
                request.return_value = Mock(status_code=status, text=self.key)
                with self.assertRaises(GatewayError) as error:
                    validate_model(HUGGINGFACE, self.key, "org/model")
                self.assertIn(expected, str(error.exception))
                self.assertNotIn(self.key, str(error.exception))

    @patch("gateway.requests.request")
    def test_bad_request_is_treated_as_rejected_key_during_key_check(self, request):
        request.return_value = Mock(status_code=400)
        with self.assertRaises(GatewayError) as error:
            validate_key(GOOGLE_GEMINI, self.key)
        self.assertEqual(error.exception.category, "invalid_key")

    @patch("gateway.requests.request", side_effect=requests.Timeout)
    def test_maps_timeout(self, _request):
        with self.assertRaisesRegex(GatewayError, "время ожидания"):
            validate_key(HUGGINGFACE, self.key)

    @patch("gateway.requests.request", side_effect=requests.ConnectionError)
    def test_maps_network_error_without_exposing_key(self, _request):
        with self.assertRaises(GatewayError) as error:
            validate_key(GOOGLE_GEMINI, self.key)
        self.assertNotIn(self.key, str(error.exception))

    @patch("gateway.requests.request")
    def test_rejects_invalid_and_empty_provider_responses(self, request):
        request.return_value = Mock(status_code=200)
        request.return_value.json.return_value = {}
        with self.assertRaisesRegex(GatewayError, "некорректный ответ"):
            validate_key(HUGGINGFACE, self.key)

        request.return_value.json.return_value = {
            "choices": [{"message": {"content": "  "}}]
        }
        with self.assertRaisesRegex(GatewayError, "пустой ответ"):
            validate_model(HUGGINGFACE, self.key, "org/model")

        request.return_value.json.return_value = {"choices": []}
        with self.assertRaisesRegex(GatewayError, "некорректном формате"):
            validate_model(HUGGINGFACE, self.key, "org/model")

    def test_requires_model_id(self):
        with self.assertRaisesRegex(GatewayError, "Введите ID модели"):
            validate_model(HUGGINGFACE, self.key, " ")


if __name__ == "__main__":
    unittest.main()
