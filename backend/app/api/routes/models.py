from fastapi import APIRouter
from app.schemas.schemas import ModelsResponse
from app.services.llm_provider import get_available_models

router = APIRouter()


@router.get("/models", response_model=ModelsResponse)
def list_models():
    """Lista los modelos disponibles en Ollama (local) y Gemini (API)."""
    return get_available_models()