from fastapi import APIRouter, HTTPException
from app.schemas.schemas import ChatRequest, ChatResponse
from app.services.llm_provider import generate_response
from app.services.memory_service import add_message, get_history

router = APIRouter()

# Prompt base provisional hasta que Miguel suba app/core/prompts.py a dev
DEFAULT_SYSTEM_PROMPT = (
    "Eres el copiloto contable y fiscal de Asentia, un asistente especializado para "
    "gestorías y asesorías en España. Responde con rigor técnico, claridad y concisión "
    "sobre facturación, IVA, IRPF, contabilidad y normativa fiscal española."
)


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    """Procesa un mensaje del usuario manteniendo la memoria de la sesión."""
    try:
        history = get_history(request.session_id)

        # Punto de integración futuro con el RAG de Miguel (rag_service.py):
        # context_chunks, sources = retrieve_context(request.message, request.session_id)
        sources: list[str] = []

        messages_to_send = history + [{"role": "user", "content": request.message}]

        reply = generate_response(
            messages=messages_to_send,
            provider=request.provider,
            model=request.model,
            system_prompt=DEFAULT_SYSTEM_PROMPT,
        )

        # Guardar turno completo en memoria solo si la generación fue exitosa
        add_message(request.session_id, "user", request.message)
        add_message(request.session_id, "assistant", reply)

        return ChatResponse(reply=reply, sources=sources)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al generar respuesta: {str(e)}")