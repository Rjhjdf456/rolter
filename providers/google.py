from typing import Any
from urllib.parse import quote

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
KEY_URL = f"{API_BASE}/models"


def _headers(key: str) -> dict[str, str]:
    return {"x-goog-api-key": key, "Content-Type": "application/json"}


def key_check_request(key: str) -> dict[str, Any]:
    return {"method": "GET", "url": KEY_URL, "headers": _headers(key)}


def model_test_request(key: str, model: str) -> dict[str, Any]:
    return chat_request(
        key, model, [{"role": "user", "content": "Reply OK."}], max_output_tokens=1
    )


def chat_request(
    key: str,
    model: str,
    messages: list[dict[str, str]],
    max_output_tokens: int = 1024,
) -> dict[str, Any]:
    contents = [
        {
            "role": "model" if message["role"] == "assistant" else "user",
            "parts": [{"text": message["content"]}],
        }
        for message in messages
        if message["role"] in ("user", "assistant")
    ]
    return {
        "method": "POST",
        "url": f"{API_BASE}/models/{quote(model, safe='-._')}:generateContent",
        "headers": _headers(key),
        "json": {
            "contents": contents,
            "generationConfig": {"maxOutputTokens": max_output_tokens},
        },
    }


def key_check_succeeded(data: Any) -> bool:
    return isinstance(data, dict) and isinstance(data.get("models"), list)


def extract_text(data: Any) -> str | None:
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError):
        return None
    if not isinstance(parts, list):
        return None
    if any(not isinstance(part, dict) for part in parts):
        return None
    return "".join(
        part["text"]
        for part in parts
        if isinstance(part.get("text"), str)
    )
