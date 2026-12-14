"""POST /documents/upload: subida de PDF, indexación RAG y extracción de factura."""

import logging
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.schemas.portfolio import DocumentUploadResult
from app.services.invoice_validator import extract_and_validate_invoice
from app.services.portfolio_validator import analyze_portfolio_document
from app.services.rag_service import PdfReadError, index_pdf

logger = logging.getLogger(__name__)

router = APIRouter()

BACKEND_DIR = Path(__file__).resolve().parents[3]  # .../backend
UPLOAD_DIR = BACKEND_DIR / "data" / "uploads"
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB


def _safe_filename(filename: str) -> str:
    """Genera un nombre de archivo seguro y único para guardarlo en disco."""
    name = Path(filename).name  # descarta rutas tipo ../../
    stem = re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).stem)[:80] or "documento"
    return f"{uuid.uuid4().hex[:8]}_{stem}.pdf"


@router.post("/documents/upload", response_model=DocumentUploadResult)
def upload_document(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    provider: Optional[str] = Form(None),
    model: Optional[str] = Form(None),
):
    """Indexa el PDF en el RAG de la sesión y analiza su contenido.

    - Informe bursátil / cartera de acciones -> `portfolio` (posiciones y cuadres validados).
    - Factura -> `invoice` (datos fiscales y cuadres validados).
    - Otro documento (normativa, etc.) -> solo se indexa en el RAG.
    """
    original_name = file.filename or "documento.pdf"
    if not original_name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se admiten archivos PDF (.pdf)")
    if provider is not None and provider not in ("ollama", "api"):
        raise HTTPException(status_code=400, detail="provider debe ser 'ollama' o 'api'")

    content = file.file.read()
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="El archivo no es un PDF válido")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="El PDF supera el tamaño máximo de 25 MB")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_path = UPLOAD_DIR / _safe_filename(original_name)
    saved_path.write_bytes(content)

    try:
        # 1. Indexación RAG (obligatoria)
        try:
            chunks_indexed, full_text = index_pdf(str(saved_path), original_name, session_id)
        except PdfReadError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        except Exception as exc:
            logger.exception("Error indexando '%s'", original_name)
            raise HTTPException(
                status_code=503,
                detail=(
                    "No se pudo indexar el documento. Comprueba que Ollama está en marcha "
                    f"y que el modelo de embeddings está descargado. Detalle: {exc}"
                ),
            )

        # 2. Análisis del contenido (opcional: un fallo no tumba la indexación)
        #    Primero informe bursátil (parser determinista, sin LLM salvo formato raro);
        #    si no lo es, se intenta como factura.
        portfolio = None
        invoice = None
        try:
            portfolio = analyze_portfolio_document(full_text, session_id, provider=provider, model=model)
        except Exception as exc:
            logger.warning("Análisis bursátil fallido para '%s': %s", original_name, exc)

        if portfolio is None:
            try:
                invoice = extract_and_validate_invoice(full_text, session_id, provider=provider, model=model)
            except Exception as exc:
                logger.warning("Extracción de factura fallida para '%s': %s", original_name, exc)

        return DocumentUploadResult(
            filename=original_name,
            chunks_indexed=chunks_indexed,
            invoice=invoice,
            portfolio=portfolio,
        )
    finally:
        # Almacenamiento temporal: el contenido ya queda indexado en ChromaDB
        saved_path.unlink(missing_ok=True)
