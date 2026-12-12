"""POST /export/csv: genera el CSV de facturas validadas (compatible con Excel en español)."""

import csv
import io

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.schemas.schemas import ExportCsvRequest, InvoiceData

router = APIRouter()

# Cabeceras legibles; cualquier campo nuevo de InvoiceData se exporta con su nombre
HEADERS: dict[str, str] = {
    "id": "ID",
    "emisor": "Emisor",
    "nif": "NIF",
    "numero_factura": "Numero Factura",
    "fecha": "Fecha",
    "base_imponible": "Base Imponible",
    "tipo_iva": "Tipo IVA %",
    "iva": "IVA",
    "total": "Total",
    "categoria": "Categoria",
    "valida": "Valida",
    "alertas": "Alertas",
}
# Columnas en el mismo orden que InvoiceData
CSV_COLUMNS: list[tuple[str, str]] = [(f, HEADERS.get(f, f)) for f in InvoiceData.model_fields]
MONEY_FIELDS = {"base_imponible", "iva", "total"}


def _format_value(field: str, value) -> str:
    """Formatea cada valor para Excel en español (coma decimal, SI/NO, alertas unidas)."""
    if field == "alertas":
        return " | ".join(value or [])
    if field == "valida":
        return "SI" if value else "NO"
    if field in MONEY_FIELDS:
        return f"{float(value):.2f}".replace(".", ",")
    if field == "tipo_iva":
        return f"{float(value):g}".replace(".", ",")
    return "" if value is None else str(value)


def build_invoices_csv(invoices: list[InvoiceData]) -> bytes:
    """Genera el CSV en memoria (separador ';', UTF-8 con BOM)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    writer.writerow([header for _, header in CSV_COLUMNS])
    for invoice in invoices:
        writer.writerow([_format_value(field, getattr(invoice, field)) for field, _ in CSV_COLUMNS])
    return buffer.getvalue().encode("utf-8-sig")


@router.post("/export/csv")
def export_csv(request: ExportCsvRequest):
    """Devuelve un archivo CSV descargable con las facturas recibidas."""
    content = build_invoices_csv(request.invoices)
    return StreamingResponse(
        iter([content]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="asentia_facturas.csv"'},
    )
