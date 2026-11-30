import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)
API_URL = "https://router.huggingface.co/v1/chat/completions"
TIMEOUT = (10, 90)


class GatewayError(Exception):
    """An error that can be safely presented to the chat user."""


def send_chat(messages: list[dict[str, str]], model: str) -> str:
    token = os.getenv("RR")
    if not token:
        raise GatewayError(
            "Не настроен токен Hugging Face. Добавьте Codespaces Secret "
            "с именем RR и перезапустите приложение."
        )

    try:
        response = requests.post(
            API_URL,
            headers={"Authorization": f"Bearer {token}"},
            json={"model": model, "messages": messages},
            timeout=TIMEOUT,
        )
    except requests.Timeout:
        logger.warning("Hugging Face request timed out")
        raise GatewayError(
            "Истекло время ожидания ответа модели. Попробуйте ещё раз."
        ) from None
    except requests.RequestException as error:
        logger.warning("Hugging Face network request failed: %s", type(error).__name__)
        raise GatewayError(
            "Не удалось связаться с Hugging Face. Проверьте подключение и повторите."
        ) from None

    if response.status_code != 200:
        logger.warning("Hugging Face returned HTTP %s", response.status_code)
        messages_by_status = {
            401: "Hugging Face отклонил токен (401). Проверьте Codespaces Secret.",
            403: "Нет доступа к этой модели (403). Проверьте права токена и доступность модели.",
            404: "Модель не найдена (404). Проверьте выбранную модель и её доступность.",
            429: "Слишком много запросов (429). Подождите немного и повторите.",
            500: "Сервис Hugging Face временно недоступен (500). Попробуйте позже.",
        }
        if response.status_code in messages_by_status:
            raise GatewayError(messages_by_status[response.status_code])
        if response.status_code >= 500:
            raise GatewayError(
                f"Сервис Hugging Face временно недоступен ({response.status_code}). "
                "Попробуйте позже."
            )
        raise GatewayError(
            f"Hugging Face вернул ошибку ({response.status_code}). "
            "Проверьте запрос и выбранную модель."
        )

    try:
        data: Any = response.json()
        answer = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        logger.warning("Hugging Face returned an unexpected response format")
        raise GatewayError(
            "Модель вернула ответ в неожиданном формате. Попробуйте позже."
        ) from None

    if not isinstance(answer, str) or not answer.strip():
        logger.warning("Hugging Face returned an empty assistant response")
        raise GatewayError("Модель вернула пустой ответ. Попробуйте ещё раз.")
    return answer.strip()
