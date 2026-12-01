from google import genai
from google.genai import types
from ollama import Client as OllamaClient
from app.core.config import settings


def get_available_models() -> dict[str, list[str]]:
    """Devuelve los modelos disponibles en Ollama (local) y Gemini (API)."""
    ollama_models = settings.OLLAMA_MODELS
    try:
        client = OllamaClient(host=settings.OLLAMA_BASE_URL)
        response = client.list()
        detected = [m.model for m in response.models if m.model]
        if detected:
            ollama_models = detected
    except Exception:
        # Si Ollama no está levantado en este equipo, usa la lista por defecto de config.py
        pass

    return {
        "ollama": ollama_models,
        "api": settings.GEMINI_MODELS,
    }


def generate_response(
    messages: list[dict[str, str]],
    provider: str,
    model: str,
    system_prompt: str = "",
) -> str:
    """
    Genera una respuesta usando Gemini (API) u Ollama (local).
    `messages` espera una lista de dicts con formato:
    [{"role": "user" | "assistant", "content": "..."}]
    """
    if provider == "api":
        return _call_gemini(messages=messages, model=model, system_prompt=system_prompt)
    if provider == "ollama":
        return _call_ollama(messages=messages, model=model, system_prompt=system_prompt)
    raise ValueError(f"Proveedor no soportado: {provider}")


def _call_gemini(messages: list[dict[str, str]], model: str, system_prompt: str) -> str:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY no está configurada en el archivo .env")

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    contents: list[types.Content] = []
    for msg in messages:
        role = "model" if msg["role"] == "assistant" else "user"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])],
            )
        )

    config = types.GenerateContentConfig(
        system_instruction=system_prompt or None,
        temperature=0.2,
    )

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )
    return response.text or ""


def _call_ollama(messages: list[dict[str, str]], model: str, system_prompt: str) -> str:
    client = OllamaClient(host=settings.OLLAMA_BASE_URL)

    full_messages: list[dict[str, str]] = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    response = client.chat(model=model, messages=full_messages)
    return response.message.content