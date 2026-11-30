from typing import Any

API_URL = "https://router.huggingface.co/v1/chat/completions"
WHOAMI_URL = "https://huggingface.co/api/whoami-v2"


def _headers(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}


def key_check_request(key: str) -> dict[str, Any]:
    return {"method": "GET", "url": WHOAMI_URL, "headers": _headers(key)}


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
    return isinstance(data, dict) and bool(data.get("name") or data.get("user"))


def extract_text(data: Any) -> str | None:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None
    return content if isinstance(content, str) else None
