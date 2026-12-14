"""Modelos Pydantic del análisis de informes bursátiles / carteras de acciones.

Se definen aparte de schemas.py (propiedad de otro miembro del equipo) y extienden
DocumentUploadResponse con un campo opcional `portfolio`, de modo que el contrato
existente (filename, chunks_indexed, invoice) no cambia.
"""

from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.schemas import DocumentUploadResponse


class PortfolioPosition(BaseModel):
    ticker: str
    nombre: str = ""
    titulos: Optional[float] = None
    apertura: Optional[float] = None
    cierre: Optional[float] = None
    variacion_pct: Optional[float] = Field(None, description="Variación diaria declarada en el informe (%)")
    valor_total: Optional[float] = Field(None, description="Valor total declarado en el informe (€)")
    # Valores recalculados por el validador (Títulos × Cierre y (Cierre − Apertura) / Apertura × 100)
    valor_calculado: Optional[float] = None
    variacion_calculada: Optional[float] = None
    valida: bool = True
    alertas: list[str] = Field(default_factory=list)


class PortfolioReport(BaseModel):
    id: str
    referencia: str = ""
    fecha: str = ""
    cartera: str = ""
    mercado: str = ""
    divisa: str = "EUR"
    posiciones: list[PortfolioPosition] = Field(default_factory=list)

    # Totales declarados en el documento
    total_titulos: Optional[float] = None
    num_emisores: Optional[int] = None
    valoracion_total: Optional[float] = None

    # Totales recalculados por el validador
    total_titulos_calculado: float = 0.0
    num_emisores_calculado: int = 0
    suma_valores_declarados: float = 0.0
    valoracion_calculada: float = 0.0

    valida: bool = True
    alertas: list[str] = Field(default_factory=list, description="Incidencias globales del informe")
    total_alertas: int = Field(0, description="Incidencias globales + incidencias por posición")


class DocumentUploadResult(DocumentUploadResponse):
    """Respuesta de /documents/upload: factura estructurada o informe bursátil (o ninguno)."""

    portfolio: Optional[PortfolioReport] = None


class PortfolioExportRequest(BaseModel):
    reports: list[PortfolioReport]
