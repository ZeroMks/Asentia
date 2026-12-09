# Asentia Bot — Asistente Contable con IA para Gestorías

Asistente conversacional especializado en gestión documental y contable para pequeñas y medianas gestorías y asesorías fiscales en España. Permite subir facturas y normativa en PDF, extraer sus datos estructurados, validar coherencia fiscal (IVA, bases imponibles y duplicados) y consultar dudas contables combinando modelos locales (Ollama) y modelos en la nube vía API (Groq) con memoria de conversación.

---

## Funcionalidades principales

- **Ingesta y consulta de facturas en PDF (RAG):** carga de documentos y consultas contextuales sobre los datos extraídos mediante base vectorial (`ChromaDB`).
- **Extracción y validación contable:** identificación de campos clave (emisor, NIF, número de factura, fecha, base imponible, tipo de IVA, IVA, total), propuesta de categoría contable y detección de incoherencias o duplicados.
- **Selector multimodelo (Local + API):** alternancia dinámica en tiempo real entre modelos ejecutados en local (`Ollama`) y modelos externos vía API (`Groq`, como `openai/gpt-oss-120b` o `qwen/qwen3.8-27b`).
- **Memoria conversacional por sesión:** mantenimiento del contexto de la conversación mediante ventana deslizante para realizar preguntas encadenadas sobre las facturas cargadas.
- **Exportación de datos:** generación y descarga en formato `.csv` de las facturas revisadas y validadas para incorporarlas al software contable de la gestoría.

---

## Arquitectura del proyecto

```text
Asentia/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── chat.py               # Endpoint POST /api/chat con memoria y RAG
│   │   │       ├── documents.py          # Endpoint POST /api/documents/upload (PDFs)
│   │   │       ├── export.py             # Endpoint POST /api/export/csv
│   │   │       └── models.py             # Endpoint GET /api/models (Ollama y Groq)
│   │   ├── core/
│   │   │   ├── config.py                 # Configuración y variables de entorno
│   │   │   └── prompts.py                # System prompts especializados en contabilidad
│   │   ├── schemas/
│   │   │   └── schemas.py                # Modelos Pydantic de entrada/salida
│   │   ├── services/
│   │   │   ├── invoice_validator.py      # Reglas de validación de IVA, importes y duplicados
│   │   │   ├── llm_provider.py           # Abstracción híbrida de clientes LLM (Ollama y Groq)
│   │   │   ├── memory_service.py         # Gestión de memoria conversacional por sesión
│   │   │   └── rag_service.py            # Procesamiento de PDFs y recuperación con ChromaDB
│   │   └── main.py                       # Punto de entrada de la API (FastAPI + CORS)
│   ├── data/
│   │   ├── chroma_db/                    # Persistencia de embeddings vectoriales
│   │   └── uploads/                      # Almacenamiento temporal de PDFs subidos
│   ├── .env.example                      # Plantilla de variables de entorno
│   └── requirements.txt                  # Dependencias de Python
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatWindow.jsx            # Interfaz de chat con el asistente contable
│   │   │   ├── InvoiceTable.jsx          # Tabla de visualización y revisión de facturas
│   │   │   ├── PdfUploader.jsx           # Componente de subida de documentos PDF
│   │   │   └── Sidebar.jsx               # Selección de proveedor/modelo y sesiones
│   │   ├── services/
│   │   │   └── api.js                    # Cliente HTTP centralizado para conectar con FastAPI
│   │   ├── App.jsx                       # Componente raíz de la aplicación
│   │   ├── index.css                     # Estilos globales (Tailwind CSS)
│   │   └── main.jsx                      # Punto de entrada de React
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```
Requisitos previos
Python 3.10 o superior

Node.js 18 o superior y npm

Ollama instalado y en ejecución en local (con al menos un modelo descargado, por ejemplo ollama pull llama3.2:1b)

Clave de API de Groq (gratuita en console.groq.com) para utilizar los modelos en la nube

Instalación y puesta en marcha
1. Clonar el repositorio
Bash
git clone [https://github.com/ZeroMks/Asentia.git](https://github.com/ZeroMks/Asentia.git)
cd Asentia
2. Configurar y arrancar el Backend
Bash
cd backend
python -m venv venv
Activar el entorno virtual:

Windows (CMD / PowerShell): venv\Scripts\activate

Linux / macOS: source venv/bin/activate

Instalar dependencias y configurar variables de entorno:

Bash
pip install -r requirements.txt
copy .env.example .env   # En Linux/macOS: cp .env.example .env
Edita backend/.env y añade tu clave de Groq y la configuración local de Ollama:

Fragmento de código
GROQ_API_KEY=gsk_tu_clave_de_groq_aqui
OLLAMA_BASE_URL=http://localhost:11434
DEFAULT_OLLAMA_MODEL=llama3.2:1b
DEFAULT_GROQ_MODEL=openai/gpt-oss-120b
Arrancar el servidor backend:

Bash
uvicorn app.main:app --reload --port 8000
La documentación interactiva de la API (Swagger UI) estará disponible en http://localhost:8000/docs.

3. Configurar y arrancar el Frontend
En una nueva terminal, desde la raíz del proyecto:

Bash
cd frontend
npm install
npm run dev
La interfaz web quedará disponible en http://localhost:5173 conectada al backend en http://localhost:8000.

Flujo de trabajo en Git
main: rama estable con versiones funcionales listas para producción/entrega.

dev: rama de integración donde se unifican y prueban las funcionalidades del equipo.

dev-<nombre>: ramas individuales de desarrollo (dev-Pablo, dev-Miguel, dev-Daniel).

No subir archivos .env, entornos virtuales (venv/), node_modules/ ni documentos PDF reales en backend/data/uploads/.

Equipo
Pablo Roncero — Arquitectura Backend (FastAPI), proveedor híbrido LLM (Ollama/Groq) y memoria conversacional

Miguel Fernández — Pipeline RAG (ChromaDB), system prompts contables, validación fiscal y exportación CSV

Daniel Sanz — Frontend (React + Vite + Tailwind), interfaz de usuario y conexión HTTP con la API


Miguel Fernández — Pipeline RAG (ChromaDB), system prompts contables, validación fiscal y exportación CSV

Daniel Sanz — Frontend (React + Vite + Tailwind), interfaz de usuario y conexión HTTP con la API
