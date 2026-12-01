# Asentia Bot — Asistente Contable con IA para Gestorías

Asistente conversacional especializado en gestión documental y contable para pequeñas y medianas gestorías y asesorías fiscales. Permite subir facturas en PDF, extraer sus datos estructurados, validar coherencia fiscal (IVA, bases imponibles y duplicados) y consultar dudas contables combinando modelos locales y modelos vía API con memoria de conversación.

---

## Funcionalidades principales

- **Ingesta y consulta de facturas en PDF (RAG):** carga de documentos y consultas contextuales sobre los datos extraídos mediante base vectorial (`ChromaDB`).
- **Extracción y validación contable:** identificación de campos clave (emisor, NIF, fecha, base imponible, IVA, total), propuesta de categoría/cuenta contable y detección de incoherencias o duplicados.
- **Selector multimodelo (Local + API):** posibilidad de alternar entre modelos locales (Ollama) y proveedores externos vía API.
- **Memoria conversacional:** mantenimiento del contexto de la sesión para realizar preguntas encadenadas sobre las facturas cargadas.
- **Exportación de datos:** generación de salidas estructuradas listas para incorporar al software contable de la gestoría.

---

## Arquitectura del proyecto

```text
Asentia/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── chat.py               # Endpoints de conversación con el asistente
│   │   │       ├── documents.py          # Subida y gestión de facturas PDF
│   │   │       ├── export.py             # Exportación de datos validados
│   │   │       └── models.py             # Listado y selección de modelos LLM
│   │   ├── core/
│   │   │   ├── config.py                 # Configuración y variables de entorno
│   │   │   └── prompts.py                # System prompts especializados en contabilidad
│   │   ├── schemas/
│   │   │   └── schemas.py                # Modelos Pydantic de entrada/salida
│   │   ├── services/
│   │   │   ├── invoice_validator.py      # Reglas de validación de IVA, importes y duplicados
│   │   │   ├── llm_provider.py           # Abstracción de clientes LLM (Ollama y APIs)
│   │   │   ├── memory_service.py         # Gestión de memoria de conversación
│   │   │   └── rag_service.py            # Procesamiento de PDFs y recuperación con ChromaDB
│   │   └── main.py                       # Punto de entrada de la API (FastAPI)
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
│   │   │   └── Sidebar.jsx               # Selección de modelo, historial y navegación
│   │   ├── services/
│   │   │   └── api.js                    # Cliente HTTP para conectar con el backend
│   │   ├── App.jsx                       # Componente raíz de la aplicación
│   │   ├── index.css                     # Estilos globales
│   │   └── main.jsx                      # Punto de entrada de React
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

---

## Requisitos previos

- **Python** 3.10 o superior
- **Node.js** 18 o superior y `npm`
- **Ollama** instalado y en ejecución (si se desea utilizar un modelo LLM en local)
- Claves de API de los proveedores externos que se quieran habilitar (OpenAI, Anthropic, Google Gemini, etc.)

---

## Instalación y puesta en marcha

### 1. Clonar el repositorio

```bash
git clone [https://github.com/ZeroMks/Asentia.git](https://github.com/ZeroMks/Asentia.git)
cd Asentia
```

### 2. Configurar y arrancar el Backend

```bash
cd backend
python -m venv .venv
```

Activar el entorno virtual:
- **Windows (CMD / PowerShell):** `.venv\Scripts\activate`
- **Linux / macOS:** `source .venv/bin/activate`

Instalar dependencias y configurar variables de entorno:

```bash
pip install -r requirements.txt
copy .env.example .env   # En Linux/macOS: cp .env.example .env
```

Edita `backend/.env` y añade tus claves de API y la URL local de Ollama:

```env
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
OLLAMA_BASE_URL=http://localhost:11434
```

Arrancar el servidor backend:

```bash
uvicorn app.main:app --reload --port 8000
```

### 3. Configurar y arrancar el Frontend

En una nueva terminal, desde la raíz del proyecto:

```bash
cd frontend
npm install
npm run dev
```

La interfaz quedará disponible habitualmente en `http://localhost:5173` conectada al backend en `http://localhost:8000`.

---

## Flujo de trabajo en Git

- `main`: rama estable con versiones funcionales probadas.
- `dev-<nombre>`: ramas de desarrollo por integrante/funcionalidad (`dev-Pablo`, etc.).
- No subir archivos `.env`, entornos virtuales (`.venv/`), `node_modules/` ni documentos PDF reales en `data/uploads/`.

---

## Equipo

- **Pablo Roncero** — Backend, datos, IA e infraestructura
- **Daniel Sanz** — Frontend, UI/UX y producto
- **Miguel Fernández** — Prospección, legal y operaciones
