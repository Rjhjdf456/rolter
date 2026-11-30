from typing import Any

API_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_URL = "https://openrouter.ai/api/v1/key"


def _headers(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def key_check_request(key: str) -> dict[str, Any]:
    return {"method": "GET", "url": KEY_URL, "headers": _headers(key)}


def model_test_request(key: str, model: str) -> dict[str, Any]:
    return chat_request(
        key, model, [{"role": "user", "content": "Reply OK."}], max_tokens=1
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


def extract_text(data: Any) -> str | None:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None
    return content if isinstance(content, str) else None
