# Asentia — Copiloto Contable y Fiscal con IA (Local + Cloud)

Asistente inteligente diseñado para gestorías y pymes que automatiza la extracción de datos de facturas en PDF, valida su cuadre contable (`Base Imponible + IVA = Total`), detecta incoherencias o duplicados y permite consultar normativa fiscal mediante **RAG (Retrieval-Augmented Generation)**.

## Arquitectura y Stack Tecnológico

* **Frontend:** React 18, Vite, Tailwind CSS y Lucide Icons (arquitectura desacoplada con soporte de modo Mock e integración REST).
* **Backend:** FastAPI (Python), Pydantic y CORS configurado para entorno local.
* **Motor LLM Híbrido:** Conmutación dinámica en tiempo real entre **Ollama (ejecución local privada)** y **API externa en la nube**.
* **Pipeline RAG y Datos:** Extracción de texto PDF (`pypdf`), generación de embeddings, almacenamiento vectorial local en **ChromaDB** y exportación de asientos validados a **CSV**.

---

## Estructura del Repositorio

```text
Asentia/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # Endpoints REST (/chat, /documents/upload, /models, /export/csv)
│   │   ├── core/            # Configuración (.env) y system prompts especializados
│   │   ├── schemas/         # Contratos de datos Pydantic
│   │   └── services/        # Lógica de LLM, RAG, memoria por sesión y validador contable
│   ├── data/                # Almacenamiento temporal de PDFs y base vectorial ChromaDB
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── src/
        ├── components/      # Sidebar, ChatWindow, PdfUploader e InvoiceTable
        └── services/        # Cliente HTTP centralizado (api.js)
