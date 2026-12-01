from collections import defaultdict

# Almacén en memoria: { "session_id": [{"role": "user"|"assistant", "content": "..."}] }
_conversations: dict[str, list[dict[str, str]]] = defaultdict(list)
MAX_HISTORY_MESSAGES = 20


def get_history(session_id: str) -> list[dict[str, str]]:
    """Devuelve una copia del historial reciente de la sesión."""
    return list(_conversations[session_id][-MAX_HISTORY_MESSAGES:])


def add_message(session_id: str, role: str, content: str) -> None:
    """Añade un mensaje ('user' o 'assistant') al historial de la sesión."""
    _conversations[session_id].append({"role": role, "content": content})
    if len(_conversations[session_id]) > MAX_HISTORY_MESSAGES:
        _conversations[session_id] = _conversations[session_id][-MAX_HISTORY_MESSAGES:]


def clear_history(session_id: str) -> None:
    """Limpia el historial de una sesión concreta."""
    _conversations.pop(session_id, None)