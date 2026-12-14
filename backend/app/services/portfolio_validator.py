"""Análisis de informes bursátiles y carteras de acciones.

Misma filosofía que invoice_validator.py: las cifras se extraen SIN alterarlas y los
descuadres los detectan reglas deterministas en Python.

Extracción en dos niveles:
  1. Parser determinista (regex) sobre el texto del PDF: exacto y sin alucinaciones.
  2. Respaldo con LLM (PORTFOLIO_EXTRACTION_PROMPT) si el documento parece un informe
     bursátil pero su maquetación no encaja con el parser.

Funciones públicas:
- analyze_portfolio_document(text, session_id, provider, model) -> Optional[PortfolioReport]
- validate_portfolio_data(data, session_id) -> Optional[PortfolioReport]   (validación pura)
- parse_portfolio_text(text) -> Optional[dict]
- looks_like_market_report(text) -> bool
- clear_processed_reports(session_id=None)
"""

from __future__ import annotations

import logging
import re
import uuid
from collections import defaultdict
from typing import Any, Optional

from app.core.prompts import PORTFOLIO_EXTRACTION_PROMPT
from app.schemas.portfolio import PortfolioPosition, PortfolioReport
from app.services.invoice_validator import (
    MAX_EXTRACTION_CHARS,
    _is_truthy,
    _resolve_provider_and_model,
    _to_float,
    parse_llm_json,
)
from app.services.llm_provider import generate_response

logger = logging.getLogger(__name__)

# Tolerancias de redondeo
VALUE_TOLERANCE = 0.02  # € en valores de posición y totales
PCT_TOLERANCE = 0.05  # puntos porcentuales en la variación diaria
SHARES_TOLERANCE = 0.0001

# Registro en memoria de informes procesados: {session_id: {(referencia, fecha)}}
_processed_reports: dict[str, set[tuple[str, str]]] = defaultdict(set)


def clear_processed_reports(session_id: Optional[str] = None) -> None:
    if session_id is None:
        _processed_reports.clear()
    else:
        _processed_reports.pop(session_id, None)


# --- Formato español ---------------------------------------------------------
def _fmt_eur(value: float) -> str:
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def _fmt_pct(value: float) -> str:
    return f"{value:+,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " %"


def _fmt_num(value: float) -> str:
    text = f"{value:,.4f}".rstrip("0").rstrip(".")
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def _es_number(text: str) -> Optional[float]:
    """Convierte números en formato español (1.234,56 | 12,60 | 1.100 | +5,00) a float."""
    text = text.strip().replace("−", "-").replace("–", "-").replace("+", "").replace("\u00a0", "")
    if not text:
        return None
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", text):
        text = text.replace(".", "")  # 1.100 -> 1100
    try:
        return float(text)
    except ValueError:
        return None


# --- Parser determinista -----------------------------------------------------
_NUM = r"-?\d{1,3}(?:\.\d{3})*(?:,\d+)?|-?\d+(?:[.,]\d+)?"
_PCT = r"[+\-−–]?\s?\d{1,3}(?:\.\d{3})*(?:,\d+)?|[+\-−–]?\s?\d+(?:\.\d+)?"

_ROW_RE = re.compile(
    rf"""^\s*
    (?P<ticker>[A-Z][A-Z0-9]{{0,6}}(?:\.[A-Z]{{1,3}})?)\s+
    (?P<nombre>.+?)\s+
    (?P<titulos>\d{{1,3}}(?:\.\d{{3}})*|\d+)\s+
    (?P<apertura>{_NUM})\s+
    (?P<cierre>{_NUM})\s+
    (?P<var>{_PCT})\s*%\s+
    (?P<valor>{_NUM})\s*(?:€|EUR)?\s*$""",
    re.VERBOSE,
)

_MARKET_KEYWORDS = (
    "cotizaci", "cierre", "apertura", "títulos", "titulos", "cartera", "bolsa", "ibex",
    "acciones", "renta variable", "ticker", "valoración total", "valoracion total",
    "posiciones", "emisores", "dividendo", "sesión",
)
_INVOICE_KEYWORDS = ("factura", "base imponible", "nif", "cif", "importe total", "iva (")


def _iso_date(raw: str) -> str:
    raw = raw.strip()
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", raw)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return raw


def _search(pattern: str, text: str, flags: int = re.IGNORECASE) -> Optional[str]:
    m = re.search(pattern, text, flags)
    return m.group(1).strip() if m else None


def parse_portfolio_text(text: str) -> Optional[dict]:
    """Extrae posiciones y totales de un informe bursátil con regex. None si no hay filas."""
    positions: list[dict] = []
    for line in text.splitlines():
        m = _ROW_RE.match(line)
        if not m:
            continue
        positions.append(
            {
                "ticker": m.group("ticker"),
                "nombre": m.group("nombre").strip(),
                "titulos": _es_number(m.group("titulos")),
                "apertura": _es_number(m.group("apertura")),
                "cierre": _es_number(m.group("cierre")),
                "variacion_pct": _es_number(m.group("var")),
                "valor_total": _es_number(m.group("valor")),
            }
        )
    if not positions:
        return None

    total_titulos = _search(rf"Total\s+t[ií]tulos[^\d\n]*({_NUM})", text)
    num_emisores = _search(r"N[úu]mero\s+de\s+emisores[^\d\n]*(\d+)", text)
    valoracion = _search(rf"VALORACI[ÓO]N\s+TOTAL[^\d\n]*({_NUM})", text)
    fecha = _search(r"Fecha(?:\s+de\s+cierre)?\s*:\s*(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{4})", text)

    return {
        "referencia": _search(r"Ref\.?(?:\s*Archivo)?\s*:\s*(\S+)", text) or "",
        "fecha": _iso_date(fecha) if fecha else "",
        "cartera": _search(r"Cartera\s*:\s*([^\n]+)", text) or "",
        "mercado": _search(r"Mercado de referencia\s*:\s*([^·\n]+)", text) or "",
        "divisa": _search(r"Divisa\s*:\s*([A-Z]{3})", text, 0) or "EUR",
        "posiciones": positions,
        "total_titulos": _es_number(total_titulos) if total_titulos else None,
        "num_emisores": int(num_emisores) if num_emisores else None,
        "valoracion_total": _es_number(valoracion) if valoracion else None,
    }


def looks_like_market_report(text: str) -> bool:
    """Heurística barata para decidir si merece la pena pedir la extracción al LLM."""
    lower = text.lower()
    market = sum(1 for kw in _MARKET_KEYWORDS if kw in lower)
    invoice = sum(1 for kw in _INVOICE_KEYWORDS if kw in lower)
    return market >= 4 and market > invoice


# --- Validación determinista -------------------------------------------------
def _clean_position(raw: dict) -> PortfolioPosition:
    return PortfolioPosition(
        ticker=str(raw.get("ticker") or "").strip().upper(),
        nombre=str(raw.get("nombre") or "").strip(),
        titulos=_to_float(raw.get("titulos")),
        apertura=_to_float(raw.get("apertura")),
        cierre=_to_float(raw.get("cierre")),
        variacion_pct=_to_float(raw.get("variacion_pct")),
        valor_total=_to_float(raw.get("valor_total")),
    )


def _validate_position(pos: PortfolioPosition) -> None:
    alertas: list[str] = []
    label = pos.ticker or pos.nombre or "posición"

    missing = [
        name
        for name, val in (
            ("títulos", pos.titulos),
            ("apertura", pos.apertura),
            ("cierre", pos.cierre),
            ("valor total", pos.valor_total),
        )
        if val is None
    ]
    if missing:
        alertas.append(f"{label}: faltan datos ({', '.join(missing)})")

    if pos.titulos is not None and pos.titulos <= 0:
        alertas.append(f"{label}: número de títulos no válido ({_fmt_num(pos.titulos)})")
    for name, val in (("apertura", pos.apertura), ("cierre", pos.cierre)):
        if val is not None and val <= 0:
            alertas.append(f"{label}: precio de {name} no válido ({_fmt_eur(val)})")

    # Valor total = Títulos × Cierre
    if pos.titulos is not None and pos.cierre is not None and pos.titulos > 0 and pos.cierre > 0:
        pos.valor_calculado = round(pos.titulos * pos.cierre, 2)
        if pos.valor_total is not None and abs(pos.valor_total - pos.valor_calculado) > VALUE_TOLERANCE:
            alertas.append(
                f"{label}: el valor total declarado ({_fmt_eur(pos.valor_total)}) no coincide con "
                f"Títulos × Cierre ({_fmt_num(pos.titulos)} × {_fmt_num(pos.cierre)} = "
                f"{_fmt_eur(pos.valor_calculado)})"
            )

    # Variación = (Cierre − Apertura) / Apertura × 100
    if pos.apertura is not None and pos.cierre is not None and pos.apertura > 0:
        pos.variacion_calculada = round((pos.cierre - pos.apertura) / pos.apertura * 100, 2)
        if pos.variacion_pct is not None and abs(pos.variacion_pct - pos.variacion_calculada) > PCT_TOLERANCE:
            alertas.append(
                f"{label}: la variación declarada ({_fmt_pct(pos.variacion_pct)}) no coincide con "
                f"((Cierre − Apertura) / Apertura) × 100 = {_fmt_pct(pos.variacion_calculada)}"
            )

    pos.alertas = alertas
    pos.valida = not alertas


def validate_portfolio_data(data: dict, session_id: str) -> Optional[PortfolioReport]:
    """Valida un informe bursátil ya extraído. Devuelve None si no contiene posiciones."""
    raw_positions = data.get("posiciones") or []
    positions = [_clean_position(p) for p in raw_positions if isinstance(p, dict)]
    positions = [p for p in positions if p.ticker or p.nombre]
    if not positions:
        return None

    for pos in positions:
        _validate_position(pos)

    alertas: list[str] = []

    # Tickers duplicados dentro del informe
    seen: dict[str, int] = {}
    for pos in positions:
        if pos.ticker:
            seen[pos.ticker] = seen.get(pos.ticker, 0) + 1
    for ticker, count in seen.items():
        if count > 1:
            alertas.append(f"Posición duplicada: {ticker} aparece {count} veces en el informe")

    total_titulos = _to_float(data.get("total_titulos"))
    num_emisores = data.get("num_emisores")
    num_emisores = int(_to_float(num_emisores)) if _to_float(num_emisores) is not None else None
    valoracion_total = _to_float(data.get("valoracion_total"))

    suma_declarada = round(sum(p.valor_total or 0.0 for p in positions), 2)
    suma_calculada = round(
        sum(p.valor_calculado if p.valor_calculado is not None else (p.valor_total or 0.0) for p in positions), 2
    )
    titulos_calculados = round(sum(p.titulos or 0.0 for p in positions), 4)
    emisores_calculados = len({p.ticker or p.nombre for p in positions})

    # Valoración total de la cartera
    if valoracion_total is not None:
        difiere_suma = abs(valoracion_total - suma_declarada) > VALUE_TOLERANCE
        difiere_calc = abs(valoracion_total - suma_calculada) > VALUE_TOLERANCE
        if difiere_suma or difiere_calc:
            detalle = f"suma de los valores declarados = {_fmt_eur(suma_declarada)}"
            if abs(suma_calculada - suma_declarada) > VALUE_TOLERANCE:
                detalle += f"; recalculada (Títulos × Cierre) = {_fmt_eur(suma_calculada)}"
            alertas.append(
                f"La valoración total declarada ({_fmt_eur(valoracion_total)}) no coincide con la suma "
                f"de las posiciones ({detalle})"
            )

    if total_titulos is not None and abs(total_titulos - titulos_calculados) > SHARES_TOLERANCE:
        alertas.append(
            f"El total de títulos declarado ({_fmt_num(total_titulos)}) no coincide con la suma de "
            f"las posiciones ({_fmt_num(titulos_calculados)})"
        )

    if num_emisores is not None and num_emisores != emisores_calculados:
        alertas.append(
            f"El número de emisores declarado ({num_emisores}) no coincide con las posiciones "
            f"listadas ({emisores_calculados})"
        )

    # Informe duplicado en la sesión
    referencia = str(data.get("referencia") or "").strip()
    fecha = str(data.get("fecha") or "").strip()
    if referencia:
        key = (referencia.upper(), fecha)
        if key in _processed_reports[session_id]:
            alertas.append(f"Informe duplicado: la referencia {referencia} ya se ha procesado en esta sesión")
        else:
            _processed_reports[session_id].add(key)

    total_alertas = len(alertas) + sum(len(p.alertas) for p in positions)
    return PortfolioReport(
        id=str(uuid.uuid4()),
        referencia=referencia,
        fecha=fecha,
        cartera=str(data.get("cartera") or "").strip(),
        mercado=str(data.get("mercado") or "").strip(),
        divisa=str(data.get("divisa") or "EUR").strip() or "EUR",
        posiciones=positions,
        total_titulos=total_titulos,
        num_emisores=num_emisores,
        valoracion_total=valoracion_total,
        total_titulos_calculado=titulos_calculados,
        num_emisores_calculado=emisores_calculados,
        suma_valores_declarados=suma_declarada,
        valoracion_calculada=suma_calculada,
        valida=total_alertas == 0,
        alertas=alertas,
        total_alertas=total_alertas,
    )


# --- API pública -------------------------------------------------------------
def _extract_with_llm(text: str, provider: Optional[str], model: Optional[str]) -> Optional[dict]:
    provider, model = _resolve_provider_and_model(provider, model)
    raw = generate_response(
        messages=[{"role": "user", "content": f"TEXTO DEL DOCUMENTO:\n\n{text[:MAX_EXTRACTION_CHARS]}"}],
        provider=provider,
        model=model,
        system_prompt=PORTFOLIO_EXTRACTION_PROMPT,
    )
    data = parse_llm_json(raw)
    if data is None:
        logger.warning("Extracción bursátil: respuesta no es JSON válido (%s/%s): %.200s", provider, model, raw)
        return None
    if not _is_truthy(data.get("es_informe_bursatil", False)):
        return None
    return data


def analyze_portfolio_document(
    text: str,
    session_id: str,
    provider: str | None = None,
    model: str | None = None,
) -> Optional[PortfolioReport]:
    """Detecta, extrae y valida un informe bursátil/cartera. None si el PDF no lo es.

    Primero usa el parser determinista; solo recurre al LLM si el texto parece un informe
    de mercado pero su formato no encaja. Los errores del LLM se propagan al llamador.
    """
    if not text or not text.strip():
        return None

    data = parse_portfolio_text(text)
    if data is None and looks_like_market_report(text):
        data = _extract_with_llm(text, provider, model)
    if data is None:
        return None
    return validate_portfolio_data(data, session_id)
