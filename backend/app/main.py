from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.routes import chat, models
from app.api.routes import documents, export

# Cuando vayáis creando las rutas, las iréis importando aquí:
# from app.api.routes import models, chat, documents, export

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Backend modular para Asentia con soporte híbrido Ollama (local) y Groq (API).",
)

# Configuración CORS para permitir peticiones desde el frontend en React
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["Sistema"])
def health_check():
    return {
        "status": "ok",
        "project": settings.PROJECT_NAME,
        "groq_configured": bool(settings.GROQ_API_KEY),
        "ollama_url": settings.OLLAMA_BASE_URL,
    }


# Registro de routers (descomentar conforme se implementen)
app.include_router(models.router, prefix="/api", tags=["Modelos"])
app.include_router(chat.router, prefix="/api", tags=["Chat"])
app.include_router(documents.router, prefix="/api", tags=["Documentos"])
app.include_router(export.router, prefix="/api", tags=["Exportación"])