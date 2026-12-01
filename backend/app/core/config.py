import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    PROJECT_NAME: str = "Asentia Copiloto Contable API"
    VERSION: str = "0.1.0"

    # Claves y URLs de proveedores LLM
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    # Modelos disponibles para el selector del frontend
    OLLAMA_MODELS: list[str] = ["llama3.2", "mistral"]
    GEMINI_MODELS: list[str] = ["gemini-2.5-flash", "gemini-2.5-pro"]

    # Orígenes permitidos para CORS (Vite React)
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


settings = Settings()