"""Extracción estructurada de facturas con LLM y validaciones contables en Python.

Funciones públicas:
- extract_and_validate_invoice(pdf_text, session_id, provider, model) -> Optional[InvoiceData]
- validate_invoice_data(data, session_id) -> InvoiceData   (validación pura, sin LLM)
- parse_llm_json(raw) -> Optional[dict]
- clear_processed_invoices(session_id=None)
"""

from __future__ import annotations

import json
import logging
import os
import re
import uuid
from collections import defaultdict
from typing import Any, Optional

from app.core.config import settings
from app.core.prompts import INVOICE_EXTRACTION_PROMPT
from app.schemas.schemas import InvoiceData
from app.services.llm_provider import generate_response, get_available_models

logger = logging.getLogger(__name__)

# Tolerancias de redondeo (en euros)
TOTAL_TOLERANCE = 0.02
IVA_TOLERANCE = 0.05

# Límite de texto enviado al LLM (las facturas caben de sobra; evita enviar normativa enorme)
MAX_EXTRACTION_CHARS = 12_000

# Registro en memoria de facturas procesadas por sesión: {session_id: {(nif, numero_factura)}}
_processed_invoices: dict[str, set[tuple[str, str]]] = defaultdict(set)


# --- Utilidades --------------------------------------------------------------
def clear_processed_invoices(session_id: Optional[str] = None) -> None:
    """Limpia el registro de duplicados de una sesión (o de todas si session_id es None)."""
    if session_id is None:
        _processed_invoices.clear()
    else:
        _processed_invoices.pop(session_id, None)


def parse_llm_json(raw: str) -> Optional[dict]:
    """Limpia la respuesta del LLM (bloques ```json, <think>...) y la parsea como JSON."""
    if not raw:
        return None
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE).strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Último intento: quedarnos con el primer objeto {...} del texto
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            data = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return data if isinstance(data, dict) else None


def _to_float(value: Any) -> Optional[float]:
    """Convierte importes a float aceptando formatos como 1.234,56 € o '21%'."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = re.sub(r"[^\d,.\-]", "", str(value))
    if not text or text in {"-", ".", ","}:
        return None
    if "," in text and "." in text:
        # El separador que aparece último es el decimal
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def _to_str(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _normalize_nif(nif: str) -> str:
    return re.sub(r"[\s\-.]", "", nif).upper()


def _fmt(amount: float) -> str:
    return f"{amount:.2f} €"


def _is_truthy(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"true", "si", "sí", "yes", "1"}
    return bool(value)


# --- Validación pura ---------------------------------------------------------
def validate_invoice_data(data: dict, session_id: str) -> InvoiceData:
    """Aplica las validaciones contables sobre los datos extraídos y registra la factura.

    Comprueba: importes presentes, Base + IVA (- IRPF) = Total, cuota de IVA
    coherente con el tipo, NIF del emisor y duplicados (nif, numero_factura) en la sesión.
    """
    alertas: list[str] = []

    emisor = _to_str(data.get("emisor"))
    nif = _normalize_nif(_to_str(data.get("nif")))
    numero_factura = _to_str(data.get("numero_factura"))
    fecha = _to_str(data.get("fecha"))
    categoria = _to_str(data.get("categoria")) or "Otros"

    base = _to_float(data.get("base_imponible"))
    tipo_iva = _to_float(data.get("tipo_iva"))
    iva = _to_float(data.get("iva"))
    total = _to_float(data.get("total"))
    retencion = abs(_to_float(data.get("retencion_irpf")) or 0.0)

    # 1. Importes obligatorios
    missing = [name for name, val in (("base imponible", base), ("IVA", iva), ("total", total)) if val is None]
    if missing:
        alertas.append(f"Faltan importes en la factura: {', '.join(missing)}")
    base = base if base is not None else 0.0
    iva = iva if iva is not None else 0.0
    total = total if total is not None else 0.0

    # Si no viene el tipo de IVA pero sí base y cuota, se deduce
    if tipo_iva is None:
        tipo_iva = round(iva / base * 100, 2) if base else 0.0

    # 2. Coherencia matemática: Base + IVA = Total (contemplando retención de IRPF)
    if not missing:
        suma = round(base + iva, 2)
        cuadra_sin_irpf = abs(suma - total) <= TOTAL_TOLERANCE
        cuadra_con_irpf = retencion > 0 and abs(suma - retencion - total) <= TOTAL_TOLERANCE
        if not (cuadra_sin_irpf or cuadra_con_irpf):
            detalle = f" - IRPF ({_fmt(retencion)})" if retencion > 0 else ""
            alertas.append(
                f"Base + IVA{detalle} ({_fmt(suma - retencion)}) no coincide con el Total ({_fmt(total)})"
            )

    # 3. Coherencia de la cuota de IVA con el tipo aplicado
    if tipo_iva > 0 and base:
        iva_esperado = round(base * (tipo_iva / 100), 2)
        if abs(iva_esperado - iva) > IVA_TOLERANCE:
            alertas.append(
                f"La cuota de IVA ({_fmt(iva)}) no corresponde al {tipo_iva:g} % "
                f"de la base imponible (esperado {_fmt(iva_esperado)})"
            )

    # 4. NIF/CIF del emisor
    if not nif:
        alertas.append("Falta el NIF/CIF del emisor")

    # 5. Duplicados en la sesión
    if numero_factura:
        key = (nif, numero_factura.upper())
        if key in _processed_invoices[session_id]:
            alertas.append(
                f"Factura duplicada: el número {numero_factura} del emisor "
                f"{nif or 'sin NIF'} ya se ha procesado en esta sesión"
            )
        else:
            _processed_invoices[session_id].add(key)
    else:
        alertas.append("Falta el número de factura")

    return InvoiceData(
        id=str(uuid.uuid4()),
        emisor=emisor,
        nif=nif,
        numero_factura=numero_factura,
        fecha=fecha,
        base_imponible=round(base, 2),
        tipo_iva=tipo_iva,
        iva=round(iva, 2),
        total=round(total, 2),
        categoria=categoria,
        valida=len(alertas) == 0,
        alertas=alertas,
    )


# --- Selección de proveedor/modelo -------------------------------------------
def _resolve_provider_and_model(provider: Optional[str], model: Optional[str]) -> tuple[str, str]:
    """Por defecto usa la API externa si hay API key configurada; si no, Ollama."""
    if not provider:
        provider = "api" if getattr(settings, "GROQ_API_KEY", "") else "ollama"
    if model:
        return provider, model

    available = get_available_models().get(provider, [])
    if provider == "ollama":
        # Los modelos de embeddings no sirven para generar texto
        available = [m for m in available if "embed" not in m.lower()]
        preferred = [os.getenv("DEFAULT_OLLAMA_MODEL", ""), *settings.OLLAMA_MODELS]
    else:
        preferred = list(getattr(settings, "GROQ_MODELS", []))

    for candidate in preferred:
        if candidate and candidate in available:
            return provider, candidate
    if available:
        return provider, available[0]
    raise RuntimeError(f"No hay modelos disponibles para el proveedor '{provider}'")


# --- API pública -------------------------------------------------------------
def extract_and_validate_invoice(
    pdf_text: str,
    session_id: str,
    provider: str | None = None,
    model: str | None = None,
) -> Optional[InvoiceData]:
    """Extrae los datos de la factura con el LLM y los valida.

    Devuelve None si el documento no es una factura o la respuesta no es JSON válido.
    Los errores de conexión con el LLM se propagan para que el llamador decida.
    """
    if not pdf_text or not pdf_text.strip():
        return None

    provider, model = _resolve_provider_and_model(provider, model)
    raw = generate_response(
        messages=[{"role": "user", "content": f"TEXTO DEL DOCUMENTO:\n\n{pdf_text[:MAX_EXTRACTION_CHARS]}"}],
        provider=provider,
        model=model,
        system_prompt=INVOICE_EXTRACTION_PROMPT,
    )

    data = parse_llm_json(raw)
    if data is None:
        logger.warning("Respuesta de extracción no es JSON válido (%s/%s): %.200s", provider, model, raw)
        return None
    if not _is_truthy(data.get("es_factura", False)):
        return None

    return validate_invoice_data(data, session_id)
