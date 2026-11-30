import logging

import streamlit as st
from dotenv import load_dotenv

from gateway import GatewayError, send_chat
from models import MODELS

load_dotenv()
logging.basicConfig(level=logging.INFO)

st.set_page_config(page_title="AI Chat Gateway", page_icon="💬")
st.title("AI Chat Gateway")
st.caption("Чат с моделями Hugging Face Inference API")

model_ids = list(MODELS)
selected_model = st.selectbox(
    "Модель",
    model_ids,
    format_func=lambda model_id: MODELS[model_id],
)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

with st.form("chat_form", clear_on_submit=True):
    prompt = st.text_area(
        "Сообщение",
        placeholder="Напишите сообщение...",
        height=120,
    )
    submitted = st.form_submit_button("Отправить")

if submitted:
    prompt = prompt.strip()
    if not prompt:
        st.warning("Введите сообщение перед отправкой.")
    elif len(prompt) > 12000:
        st.warning("Сообщение слишком длинное. Максимум — 12 000 символов.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Ожидаем ответ модели..."):
                try:
                    answer = send_chat(st.session_state.messages, selected_model)
                    st.markdown(answer)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )
                except GatewayError as error:
                    st.error(str(error))
