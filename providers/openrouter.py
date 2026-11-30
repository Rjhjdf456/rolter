from typing import Any

API_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_URL = "https://openrouter.ai/api/v1/key"


def _headers(key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }


def key_check_request(key: str) -> dict[str, Any]:
    return {
        "method": "GET",
        "url": KEY_URL,
        "headers": _headers(key),
    }


def model_test_request(key: str, model: str) -> dict[str, Any]:
    return chat_request(
        key,
        model,
        [{"role": "user", "content": "Reply OK."}],
        max_tokens=32,
    )


def chat_request(
    key: str,
    model: str,
    messages: list[dict[str, str]],
    max_tokens: int = 1024,
) -> dict[str, Any]:
    return {
        "method": "POST",
        "url": API_URL,
        "headers": _headers(key),
        "json": {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        },
    }


def key_check_succeeded(data: Any) -> bool:
    return isinstance(data, dict) and isinstance(data.get("data"), dict)


def _text_from_value(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, list):
        parts: list[str] = []

        for item in value:
            if isinstance(item, str):
                if item.strip():
                    parts.append(item.strip())
                continue

            if isinstance(item, dict):
                text = item.get("text")
                if isinstance(text, str) and text.strip():
                    parts.append(text.strip())

        return " ".join(parts).strip()

    return ""


def extract_text(data: Any) -> str | None:
    if not isinstance(data, dict):
        return None

    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        return None

    first_choice = choices[0]
    if not isinstance(first_choice, dict):
        return None

    message = first_choice.get("message")
    if not isinstance(message, dict):
        return None

    content = _text_from_value(message.get("content"))
    if content:
        return content

    reasoning = _text_from_value(message.get("reasoning"))
    if reasoning:
        return reasoning

    return None
