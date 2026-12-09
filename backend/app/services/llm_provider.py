from openai import OpenAI
from ollama import Client as OllamaClient
from app.core.config import settings


def get_available_models() -> dict[str, list[str]]:
    """Devuelve los modelos disponibles en Ollama (local) y Groq (API)."""
    ollama_models = settings.OLLAMA_MODELS
    try:
        client = OllamaClient(host=settings.OLLAMA_BASE_URL)
        response = client.list()
        detected = [m.model for m in response.models if m.model]
        if detected:
            ollama_models = detected
    except Exception:
        pass

    groq_models = settings.GROQ_MODELS
    if settings.GROQ_API_KEY:
        try:
            groq_client = OpenAI(
                api_key=settings.GROQ_API_KEY.strip(),
                base_url="https://api.groq.com/openai/v1",
            )
            models_resp = groq_client.models.list()
            detected_groq = [
                m.id for m in models_resp.data
                if m.id and not any(x in m.id.lower() for x in ("whisper", "guard", "orpheus"))
            ]
            if detected_groq:
                groq_models = detected_groq
        except Exception:
            pass

    return {
        "ollama": ollama_models,
        "api": groq_models,
    }


def generate_response(
    messages: list[dict[str, str]],
    provider: str,
    model: str,
    system_prompt: str = "",
) -> str:
    """
    Genera una respuesta usando Groq (API) u Ollama (local).
    `messages` espera: [{"role": "user" | "assistant", "content": "..."}]
    """
    if provider == "api":
        return _call_groq(messages=messages, model=model, system_prompt=system_prompt)
    if provider == "ollama":
        return _call_ollama(messages=messages, model=model, system_prompt=system_prompt)
    raise ValueError(f"Proveedor no soportado: {provider}")


def _call_groq(messages: list[dict[str, str]], model: str, system_prompt: str) -> str:
    if not settings.GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY no está configurada en el archivo .env")

    client = OpenAI(
        api_key=settings.GROQ_API_KEY.strip(),
        base_url="https://api.groq.com/openai/v1",
    )

    full_messages: list[dict[str, str]] = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    response = client.chat.completions.create(
        model=model,
        messages=full_messages,
        temperature=0.2,
    )
    return response.choices[0].message.content or ""


def _call_ollama(messages: list[dict[str, str]], model: str, system_prompt: str) -> str:
    client = OllamaClient(host=settings.OLLAMA_BASE_URL)

    full_messages: list[dict[str, str]] = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    response = client.chat(model=model, messages=full_messages)
    return response.message.content