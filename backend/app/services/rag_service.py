"""Servicio RAG: lectura de PDFs, troceado, embeddings con Ollama y búsqueda en ChromaDB.

Funciones públicas:
- extract_text_from_pdf(file_path) -> list[tuple[int, str]]
- chunk_text(text, chunk_size, overlap) -> list[str]
- index_pdf(file_path, filename, session_id) -> tuple[int, str]
- retrieve_context(query, session_id, top_k) -> tuple[str, list[str]]
"""

from __future__ import annotations

import hashlib
import logging
import os
from functools import lru_cache
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from ollama import Client as OllamaClient
from pypdf import PdfReader

from app.core.config import settings

logger = logging.getLogger(__name__)

# --- Configuración -----------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parents[2]  # .../backend
CHROMA_DIR = BACKEND_DIR / "data" / "chroma_db"
COLLECTION_NAME = "asentia_documents"

EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
EMBED_BATCH_SIZE = 16

# nomic-embed-text recomienda prefijos distintos para documentos y consultas
_DOC_PREFIX = "search_document: " if "nomic" in EMBEDDING_MODEL else ""
_QUERY_PREFIX = "search_query: " if "nomic" in EMBEDDING_MODEL else ""


class PdfReadError(ValueError):
    """El archivo no es un PDF legible."""


# --- Lectura y troceado ------------------------------------------------------
def extract_text_from_pdf(file_path: str | Path) -> list[tuple[int, str]]:
    """Extrae el texto del PDF página a página.

    Devuelve una lista de tuplas (numero_pagina, texto), con páginas numeradas desde 1.
    Las páginas sin texto (p. ej. escaneadas sin OCR) se omiten.
    """
    try:
        reader = PdfReader(str(file_path))
        pages: list[tuple[int, str]] = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append((page_number, text))
        return pages
    except Exception as exc:  # pypdf lanza distintos tipos según la corrupción
        raise PdfReadError(f"No se pudo leer el PDF: {exc}") from exc


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Trocea el texto en fragmentos de ~chunk_size caracteres con solapamiento.

    Intenta cortar en un salto de línea o espacio cercano para no partir palabras.
    """
    if overlap >= chunk_size:
        raise ValueError("overlap debe ser menor que chunk_size")

    # Normaliza espacios dentro de cada línea y elimina líneas vacías
    text = "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            # Buscar un corte natural en el último 20 % del fragmento
            window_start = start + int(chunk_size * 0.8)
            cut = max(text.rfind("\n", window_start, end), text.rfind(" ", window_start, end))
            if cut > start:
                end = cut
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


# --- Embeddings y vector store -----------------------------------------------
def _embed(texts: list[str]) -> list[list[float]]:
    """Calcula embeddings con Ollama en lotes."""
    client = OllamaClient(host=settings.OLLAMA_BASE_URL)
    embeddings: list[list[float]] = []
    for i in range(0, len(texts), EMBED_BATCH_SIZE):
        batch = texts[i : i + EMBED_BATCH_SIZE]
        response = client.embed(model=EMBEDDING_MODEL, input=batch)
        embeddings.extend([list(vector) for vector in response.embeddings])
    return embeddings


@lru_cache(maxsize=1)
def _get_collection():
    """Devuelve (creándola si no existe) la colección persistente de ChromaDB."""
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR),
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    # Los embeddings se calculan siempre con Ollama, por eso no se usa embedding_function.
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        metadata={"hnsw:space": "cosine"},
    )


# --- API pública -------------------------------------------------------------
def index_pdf(file_path: str, filename: str, session_id: str) -> tuple[int, str]:
    """Indexa un PDF en ChromaDB asociado a una sesión.

    Devuelve (chunks_indexados, texto_completo). Si el PDF no contiene texto
    extraíble devuelve (0, "").
    """
    pages = extract_text_from_pdf(file_path)
    full_text = "\n\n".join(text for _, text in pages)
    if not pages:
        logger.warning("El PDF '%s' no contiene texto extraíble (¿escaneado sin OCR?)", filename)
        return 0, ""

    documents: list[str] = []
    metadatas: list[dict] = []
    for page_number, page_text in pages:
        for chunk in chunk_text(page_text):
            documents.append(chunk)
            metadatas.append(
                {
                    "session_id": session_id,
                    "source": filename,
                    "page": page_number,
                    "chunk_index": len(documents) - 1,
                }
            )

    # IDs deterministas: volver a subir el mismo PDF en la misma sesión no duplica chunks
    doc_hash = hashlib.sha1(full_text.encode("utf-8")).hexdigest()[:16]
    ids = [f"{session_id}:{doc_hash}:{i}" for i in range(len(documents))]

    embeddings = _embed([_DOC_PREFIX + doc for doc in documents])
    _get_collection().upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    logger.info("Indexados %d chunks de '%s' (sesión %s)", len(documents), filename, session_id)
    return len(documents), full_text


def retrieve_context(query: str, session_id: str, top_k: int = 4) -> tuple[str, list[str]]:
    """Recupera los fragmentos más relevantes de los documentos de la sesión.

    Devuelve (contexto_formateado, fuentes). Si no hay documentos o falla la
    búsqueda (p. ej. Ollama no disponible), devuelve ("", []) para que el chat
    pueda seguir funcionando sin RAG.
    """
    if not query or not query.strip():
        return "", []
    try:
        collection = _get_collection()
        if collection.count() == 0:
            return "", []

        query_embedding = _embed([_QUERY_PREFIX + query])[0]
        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"session_id": session_id},
            include=["documents", "metadatas"],
        )
    except Exception as exc:
        logger.warning("No se pudo recuperar contexto RAG: %s", exc)
        return "", []

    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]

    blocks: list[str] = []
    sources: list[str] = []
    for i, (doc, meta) in enumerate(zip(documents, metadatas), start=1):
        meta = meta or {}
        source_label = f"{meta.get('source', 'documento')}, pág. {meta.get('page', '?')}"
        blocks.append(f"[Fuente {i}: {source_label}]\n{doc}")
        if source_label not in sources:
            sources.append(source_label)

    return "\n\n---\n\n".join(blocks), sources
