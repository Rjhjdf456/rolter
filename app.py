import streamlit as st

from gateway import GatewayError, get_api_key, send_chat, validate_key, validate_model
from models import MODEL_ID_HINTS, PROVIDER_NAMES


def _invalidate_model() -> None:
    st.session_state["model_verified"] = False
    st.session_state["key_status"] = None
    st.session_state["model_status"] = None


def _secret_values():
    try:
        return st.secrets
    except FileNotFoundError:
        return {}


def _key_status(error: GatewayError) -> str:
    if error.category == "invalid_key":
        return f"Ключ отклонён. {error}"
    if error.category == "forbidden":
        return f"Не хватает прав доступа. {error}"
    if error.category in ("network", "timeout"):
        return f"Ошибка сети. {error}"
    if error.category == "missing_key":
        return str(error)
    if error.category == "rate_limited":
        return f"Лимит запросов. {error}"
    if error.category == "provider_error":
        return f"Ошибка провайдера. {error}"
    return f"Ошибка проверки ключа. {error}"


def _model_status(error: GatewayError) -> str:
    if error.category == "forbidden":
        return f"У ключа нет доступа к модели. {error}"
    if error.category in ("invalid_key", "not_found", "bad_request"):
        return f"Модель недоступна. {error}"
    if error.category == "missing_key":
        return str(error)
    return f"Ошибка запроса. {error}"


st.set_page_config(page_title="Мультипровайдерный AI-чат", page_icon="💬")
st.title("AI-чат")
st.caption("Выберите провайдера, введите свой ключ и проверьте модель.")

with st.sidebar:
    st.header("Настройки провайдера")
    provider = st.selectbox(
        "Провайдер",
        PROVIDER_NAMES,
        key="provider",
        on_change=_invalidate_model,
    )
    api_key = st.text_input(
        "API key",
        type="password",
        key="api_key_input",
        on_change=_invalidate_model,
        help=(
            "Ключ используется только для запросов из этой сессии. "
            "Для Hugging Face можно оставить поле пустым и настроить RR в Secrets."
        ),
    )
    model_id = st.text_input(
        "ID модели",
        key="model_id",
        placeholder="Введите ID модели",
        help=MODEL_ID_HINTS[provider],
        on_change=_invalidate_model,
    )

    check_key = st.button("Проверить ключ", use_container_width=True)
    if check_key:
        try:
            resolved_key = get_api_key(provider, api_key, _secret_values())
            validate_key(provider, resolved_key)
            st.session_state["key_status"] = "Ключ принят."
        except GatewayError as error:
            st.session_state["key_status"] = _key_status(error)

    if st.session_state.get("key_status"):
        key_status = st.session_state["key_status"]
        if key_status.startswith("Ключ принят"):
            st.success(key_status)
        elif key_status.startswith("Введите API key"):
            st.warning(key_status)
        else:
            st.error(key_status)

    check_model = st.button("Проверить модель", use_container_width=True)
    if check_model:
        st.session_state["model_verified"] = False
        try:
            resolved_key = get_api_key(provider, api_key, _secret_values())
            validate_model(provider, resolved_key, model_id)
            st.session_state["model_verified"] = True
            st.session_state["model_status"] = "Модель доступна."
        except GatewayError as error:
            st.session_state["model_status"] = _model_status(error)

    if st.session_state.get("model_status"):
        model_status = st.session_state["model_status"]
        if model_status == "Модель доступна.":
            st.success(model_status)
        elif model_status.startswith("Введите API key"):
            st.warning(model_status)
        else:
            st.error(model_status)

st.subheader("Чат")
if not st.session_state.get("model_verified", False):
    st.info("Сначала проверьте модель. После успешной проверки станет доступен чат.")
else:
    if st.button("Очистить чат"):
        st.session_state["messages"] = []

    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Напишите сообщение...")
    if prompt:
        prompt = prompt.strip()
        if not prompt:
            st.warning("Введите сообщение перед отправкой.")
        elif len(prompt) > 12000:
            st.warning("Сообщение слишком длинное. Максимум — 12 000 символов.")
        else:
            st.session_state["messages"].append(
                {"role": "user", "content": prompt}
            )
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                with st.spinner("Ожидаем ответ модели..."):
                    try:
                        resolved_key = get_api_key(
                            provider, api_key, _secret_values()
                        )
                        answer = send_chat(
                            provider,
                            resolved_key,
                            st.session_state["messages"],
                            model_id,
                        )
                        st.markdown(answer)
                        st.session_state["messages"].append(
                            {"role": "assistant", "content": answer}
                        )
                    except GatewayError as error:
                        st.error(str(error))
