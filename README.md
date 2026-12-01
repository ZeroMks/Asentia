# Asentia — Frontend (React + Vite + Tailwind CSS)

Interfaz web de **Asentia Copilot**, diseñada con arquitectura desacoplada para comunicarse con la API REST de FastAPI o ejecutarse de forma autónoma mediante datos simulados (*mocks*).

---

## Stack Tecnológico

* **Core:** React 18 + Vite 5
* **Estilos:** Tailwind CSS 3 + PostCSS
* **Iconografía:** Lucide React (`lucide-react`)

---

## Estructura de Carpetas

```text
frontend/
├── index.html                   # Documento HTML raíz
├── package.json                 # Dependencias y scripts de npm
├── postcss.config.js            # Configuración de PostCSS
├── tailwind.config.js           # Configuración de rutas de Tailwind CSS
├── vite.config.js               # Configuración del servidor de desarrollo (puerto 5173)
└── src/
    ├── main.jsx                 # Punto de entrada de React
    ├── index.css                # Directivas base de Tailwind
    ├── App.jsx                  # Estado global de sesión, proveedor/modelo y layout principal
    ├── components/
    │   ├── Sidebar.jsx          # Conmutador Ollama/API, selector de modelo y lista de PDFs RAG
    │   ├── ChatWindow.jsx       # Historial conversacional, sugerencias rápidas y citas de fuentes
    │   ├── PdfUploader.jsx      # Zona drag & drop para subir facturas o normativa en PDF
    │   └── InvoiceTable.jsx     # Tabla editable, validación matemática Base+IVA=Total y CSV
    └── services/
        └── api.js               # Cliente HTTP centralizado con interruptor USE_MOCK
