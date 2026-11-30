from collections.abc import Mapping

HUGGINGFACE = "Hugging Face"
OPENROUTER = "OpenRouter"
GOOGLE_GEMINI = "Google Gemini"

PROVIDER_NAMES = (HUGGINGFACE, OPENROUTER, GOOGLE_GEMINI)

MODEL_ID_HINTS = {
    HUGGINGFACE: "Например: organization/model-name (формат Hugging Face).",
    OPENROUTER: "Например: provider/model-name (формат OpenRouter).",
    GOOGLE_GEMINI: "Например: gemini-2.0-flash (без префикса models/).",
}


def resolve_api_key(
    provider: str,
    entered_key: str,
    secrets: Mapping[str, object],
    environ: Mapping[str, str],
) -> str:
    key = entered_key.strip()
    if key or provider != HUGGINGFACE:
        return key
    return str(secrets.get("RR", "") or environ.get("RR", "")).strip()
