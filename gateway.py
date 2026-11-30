import logging
import os
from collections.abc import Mapping
from typing import Any

import requests

from models import GOOGLE_GEMINI, HUGGINGFACE, OPENROUTER, resolve_api_key
from providers import google, huggingface, openrouter

logger = logging.getLogger(__name__)
TIMEOUT = (10, 60)

PROVIDERS = {
    HUGGINGFACE: huggingface,
    OPENROUTER: openrouter,
    GOOGLE_GEMINI: google,
}


class GatewayError(Exception):
    """An error with a safe, user-facing message and a stable category."""

    def __init__(self, message: str, category: str):
        super().__init__(message)
        self.category = category


def _provider(provider: str):
    try:
        return PROVIDERS[provider]
    except KeyError:
        raise GatewayError("Выбран неизвестный провайдер.", "bad_request") from None


def _request(spec: dict[str, Any], key_check: bool = False) -> Any:
    try:
        response = requests.request(
            spec["method"],
            spec["url"],
            headers=spec["headers"],
            json=spec.get("json"),
            timeout=TIMEOUT,
        )
    except requests.Timeout:
        logger.warning("Provider request timed out")
        raise GatewayError(
            "Истекло время ожидания ответа. Попробуйте ещё раз.", "timeout"
        ) from None
    except requests.RequestException as error:
        logger.warning("Provider network request failed: %s", type(error).__name__)
        raise GatewayError(
            "Не удалось связаться с провайдером. Проверьте сеть и повторите.",
            "network",
        ) from None

    if not 200 <= response.status_code < 300:
        _raise_http_error(response.status_code, key_check)
    try:
        return response.json()
    except (ValueError, requests.exceptions.JSONDecodeError):
        logger.warning("Provider returned invalid JSON")
        raise GatewayError(
            "Провайдер вернул некорректный ответ.", "invalid_response"
        ) from None


def _raise_http_error(status_code: int, key_check: bool = False) -> None:
    if status_code == 400 and key_check:
        logger.warning("Provider rejected an API key during key validation")
        raise GatewayError("Ключ отклонён. Провайдер не принял API key.", "invalid_key")
    messages = {
        400: (
            "Провайдер отклонил запрос. Проверьте ID модели и формат запроса.",
            "bad_request",
        ),
        401: ("Ключ неверный или отозван.", "invalid_key"),
        403: ("У ключа нет прав доступа к этому ресурсу.", "forbidden"),
        404: (
            "Модель или endpoint не найдены. Проверьте ID модели.",
            "not_found",
        ),
        429: (
            "Достигнут лимит запросов провайдера. Подождите и повторите.",
            "rate_limited",
        ),
    }
    if status_code in messages:
        message, category = messages[status_code]
    elif status_code >= 500:
        message, category = (
            f"Ошибка провайдера ({status_code}). Попробуйте позже.",
            "provider_error",
        )
    else:
        message, category = (
            f"Провайдер вернул ошибку ({status_code}).",
            "request_error",
        )
    logger.warning("Provider returned HTTP %s", status_code)
    raise GatewayError(message, category)


def _require_key(key: str | None) -> str:
    if not key or not key.strip():
        raise GatewayError(
            "Введите API key. Для Hugging Face можно настроить RR в Streamlit Secrets.",
            "missing_key",
        )
    return key.strip()


def validate_key(provider: str, key: str) -> None:
    adapter = _provider(provider)
    data = _request(adapter.key_check_request(_require_key(key)), key_check=True)
    if not adapter.key_check_succeeded(data):
        logger.warning("Provider returned an unexpected key validation response")
        raise GatewayError(
            "Провайдер вернул некорректный ответ при проверке ключа.",
            "invalid_response",
        )


def validate_model(provider: str, key: str, model: str) -> None:
    model = model.strip()
    if not model:
        raise GatewayError("Введите ID модели.", "bad_request")
    adapter = _provider(provider)
    data = _request(adapter.model_test_request(_require_key(key), model))
    answer = adapter.extract_text(data)
    if answer is None:
        logger.warning("Provider returned an unexpected model test response")
        raise GatewayError(
            "Провайдер вернул ответ модели в некорректном формате.",
            "invalid_response",
        )
    if not answer.strip():
        logger.warning("Provider returned an empty model test response")
        raise GatewayError("Модель вернула пустой ответ.", "empty_response")


def send_chat(
    provider: str, key: str, messages: list[dict[str, str]], model: str
) -> str:
    if not model.strip():
        raise GatewayError("Введите ID модели.", "bad_request")
    adapter = _provider(provider)
    data = _request(
        adapter.chat_request(_require_key(key), model.strip(), messages)
    )
    answer = adapter.extract_text(data)
    if answer is None:
        logger.warning("Provider returned an unexpected assistant response")
        raise GatewayError(
            "Провайдер вернул ответ модели в некорректном формате.",
            "invalid_response",
        )
    if not answer.strip():
        logger.warning("Provider returned an empty assistant response")
        raise GatewayError("Модель вернула пустой ответ.", "empty_response")
    return answer.strip()


def get_api_key(
    provider: str,
    entered_key: str,
    secrets: Mapping[str, Any] | None = None,
    environ: Mapping[str, str] | None = None,
) -> str:
    if provider != HUGGINGFACE:
        return entered_key.strip()
    secrets = secrets or {}
    environ = os.environ if environ is None else environ
    return resolve_api_key(provider, entered_key, secrets, environ)
