from typing import Literal, Optional
from pydantic import BaseModel, Field


# --- 1. Modelos LLM (GET /api/models) ---
class ModelsResponse(BaseModel):
    ollama: list[str]
    api: list[str]


# --- 2. Chat con el copiloto (POST /api/chat) ---
class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Identificador único de la sesión del usuario")
    message: str = Field(..., min_length=1, description="Consulta contable o fiscal")
    provider: Literal["ollama", "api"] = Field(..., description="Motor seleccionado: local (ollama) o externo (api)")
    model: str = Field(..., description="Nombre del modelo a utilizar")


class ChatResponse(BaseModel):
    reply: str
    sources: list[str] = Field(default_factory=list)


# --- 3. Facturas y subida de PDFs (POST /api/documents/upload) ---
class InvoiceData(BaseModel):
    id: str
    emisor: str
    nif: str
    numero_factura: str
    fecha: str
    base_imponible: float
    tipo_iva: float
    iva: float
    total: float
    categoria: str
    valida: bool
    alertas: list[str] = Field(default_factory=list)


class DocumentUploadResponse(BaseModel):
    filename: str
    chunks_indexed: int
    invoice: Optional[InvoiceData] = None


# --- 4. Exportación a CSV (POST /api/export/csv) ---
class ExportCsvRequest(BaseModel):
    invoices: list[InvoiceData]