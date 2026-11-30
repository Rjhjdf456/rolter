# AI Chat Gateway

Минимальный чат на Streamlit. Браузер общается только с приложением Streamlit;
приложение на серверной стороне отправляет запросы в Hugging Face Inference API.
Токен не передаётся в HTML или клиентский JavaScript.

## Архитектура

```text
Браузер
  │ сообщение, выбор модели
  ▼
Streamlit UI (app.py)
  │ send_chat(messages, model)
  ▼
Серверный шлюз (gateway.py) ── RR из окружения
  │ HTTPS /v1/chat/completions
  ▼
Hugging Face Inference API
  │ ответ модели
  └──────────────────────────────► UI в браузере
```

`models.py` хранит доступные модели. HTTP-вызовы изолированы в `gateway.py`,
поэтому ошибки API и сети можно тестировать без реального токена.

## Модели

- `Qwen/Qwen2.5-7B-Instruct`
- `mistralai/Mistral-7B-Instruct-v0.3`

Доступность модели и провайдера Inference API может зависеть от региона,
текущей поддержки Hugging Face и настроек токена.

## Локальный запуск

Требуется Python 3.11 или новее.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Скопируйте `.env.example` в `.env` и задайте токен в локальном `.env`, либо
экспортируйте `RR` в окружение. Файл `.env` исключён из Git.
Затем запустите:

```bash
streamlit run app.py
```

Откройте показанный Streamlit URL. Если токен не задан, приложение остаётся
доступным и объясняет, как добавить `RR`.

## GitHub Codespaces

Добавьте в настройки репозитория или Codespace secret с именем
`RR` и своим токеном; не добавляйте его в файлы проекта.
Перезапустите Codespace, если Secret добавлялся после запуска, затем выполните
`streamlit run app.py`. Откройте forwarded port, который предлагает Codespaces
(обычно 8501).

## Тесты

Запустите unit-тесты шлюза без обращения к сети:

```bash
python -m unittest discover -s tests -v
```

В тестах HTTP-ответы и сетевые ошибки подменяются; настоящие API credentials
не используются.

## Дальнейший деплой в Vercel

Streamlit — постоянно работающий Python-сервер, а Vercel ориентирован на
serverless-функции и не предоставляет стандартный способ запускать Streamlit
как постоянный процесс. Для сохранения этого UI предпочтительно развернуть
приложение на платформе с поддержкой Python web services/containers и задать
`RR` в её secret manager. Для Vercel потребуется отдельная
адаптация: вынести шлюз в Python Serverless Function (либо отдельный backend),
заменить Streamlit-интерфейс на совместимый с Vercel frontend и передавать
секрет только серверной функции. Перед публикацией также следует настроить
HTTPS, ограничения запросов и бюджет/квоты провайдера.
