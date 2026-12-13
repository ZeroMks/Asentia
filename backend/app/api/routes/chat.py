from fastapi import APIRouter, HTTPException
from app.core.prompts import build_rag_system_prompt
from app.schemas.schemas import ChatRequest, ChatResponse
from app.services.llm_provider import generate_response
from app.services.memory_service import add_message, get_history
from app.services.rag_service import retrieve_context

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    """Procesa un mensaje del usuario manteniendo la memoria de la sesión."""
    try:
        history = get_history(request.session_id)

        context, sources = retrieve_context(request.message, request.session_id)
        system_prompt = build_rag_system_prompt(context)

        messages_to_send = history + [{"role": "user", "content": request.message}]

        reply = generate_response(
            messages=messages_to_send,
            provider=request.provider,
            model=request.model,
            system_prompt=system_prompt,
        )

        # Guardar turno completo en memoria solo si la generación fue exitosa
        add_message(request.session_id, "user", request.message)
        add_message(request.session_id, "assistant", reply)

        return ChatResponse(reply=reply, sources=sources)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al generar respuesta: {str(e)}")