"""POST /export/csv: genera el CSV de facturas validadas (compatible con Excel en español)."""

import csv
import io

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.schemas.portfolio import PortfolioExportRequest, PortfolioReport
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


PORTFOLIO_HEADERS = [
    "Referencia", "Fecha", "Cartera", "Ticker", "Valor", "Titulos", "Apertura", "Cierre",
    "Var % declarada", "Var % calculada", "Valor total declarado", "Valor total calculado",
    "Valida", "Alertas",
]


def _es_decimal(value, decimals: int = 2) -> str:
    return "" if value is None else f"{float(value):.{decimals}f}".replace(".", ",")


def build_portfolio_csv(reports: list[PortfolioReport]) -> bytes:
    """CSV (una fila por posición + fila resumen por informe) compatible con Excel en español."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    writer.writerow(PORTFOLIO_HEADERS)
    for report in reports:
        for pos in report.posiciones:
            writer.writerow([
                report.referencia, report.fecha, report.cartera, pos.ticker, pos.nombre,
                _es_decimal(pos.titulos, 4).rstrip("0").rstrip(","),
                _es_decimal(pos.apertura), _es_decimal(pos.cierre),
                _es_decimal(pos.variacion_pct), _es_decimal(pos.variacion_calculada),
                _es_decimal(pos.valor_total), _es_decimal(pos.valor_calculado),
                "SI" if pos.valida else "NO", " | ".join(pos.alertas),
            ])
        writer.writerow([
            report.referencia, report.fecha, report.cartera, "TOTAL CARTERA", "",
            _es_decimal(report.total_titulos_calculado, 4).rstrip("0").rstrip(","), "", "", "", "",
            _es_decimal(report.valoracion_total), _es_decimal(report.valoracion_calculada),
            "SI" if not report.alertas else "NO", " | ".join(report.alertas),
        ])
    return buffer.getvalue().encode("utf-8-sig")


@router.post("/export/portfolio-csv")
def export_portfolio_csv(request: PortfolioExportRequest):
    """CSV descargable con las posiciones de los informes bursátiles y sus alertas."""
    content = build_portfolio_csv(request.reports)
    return StreamingResponse(
        iter([content]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="asentia_cartera.csv"'},
    )


@router.post("/export/csv")
def export_csv(request: ExportCsvRequest):
    """Devuelve un archivo CSV descargable con las facturas recibidas."""
    content = build_invoices_csv(request.invoices)
    return StreamingResponse(
        iter([content]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="asentia_facturas.csv"'},
    )
