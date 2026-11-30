import os
import unittest
from unittest.mock import Mock, patch

import requests

from gateway import GatewayError, send_chat


class SendChatTests(unittest.TestCase):
    def setUp(self):
        self.messages = [{"role": "user", "content": "Привет"}]
        self.token_patch = patch.dict(os.environ, {"RR": "test-token"})
        self.token_patch.start()
        self.addCleanup(self.token_patch.stop)

    @patch("gateway.requests.post")
    def test_sends_chat_and_returns_assistant_text(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {
            "choices": [{"message": {"content": "Здравствуйте!"}}]
        }

        result = send_chat(self.messages, "test/model")

        self.assertEqual(result, "Здравствуйте!")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "test/model")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")

    def test_missing_token_has_actionable_message(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(GatewayError) as error:
            send_chat(self.messages, "test/model")

        self.assertIn("RR", str(error.exception))

    @patch("gateway.requests.post")
    def test_maps_api_status_errors(self, post):
        cases = {
            401: "401",
            403: "403",
            404: "404",
            429: "429",
            500: "500",
        }
        for status, expected in cases.items():
            with self.subTest(status=status):
                post.return_value = Mock(status_code=status)
                with self.assertRaises(GatewayError) as error:
                    send_chat(self.messages, "test/model")
                self.assertIn(expected, str(error.exception))

    @patch("gateway.requests.post", side_effect=requests.Timeout)
    def test_maps_timeout(self, _post):
        with self.assertRaisesRegex(GatewayError, "время ожидания"):
            send_chat(self.messages, "test/model")

    @patch("gateway.requests.post", side_effect=requests.ConnectionError)
    def test_maps_network_error(self, _post):
        with self.assertRaisesRegex(GatewayError, "связаться с Hugging Face"):
            send_chat(self.messages, "test/model")

    @patch("gateway.requests.post")
    def test_rejects_unexpected_response_format(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {}

        with self.assertRaisesRegex(GatewayError, "неожиданном формате"):
            send_chat(self.messages, "test/model")


if __name__ == "__main__":
    unittest.main()
