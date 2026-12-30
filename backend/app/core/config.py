import os
from pathlib import Path
from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    PROJECT_NAME: str = "SecureGraphRAG Healthcare"
    DESCRIPTION: str = "An Adaptive and Privacy-Preserving Knowledge Retrieval Framework for Healthcare"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    # Storage paths
    PROJECT_ROOT: Path = PROJECT_ROOT
    UPLOAD_DIR: Path = PROJECT_ROOT / "datasets" / "uploads"
    PROCESSED_DIR: Path = PROJECT_ROOT / "datasets" / "processed"
    GRAPH_DIR: Path = PROJECT_ROOT / "knowledge_graph"
    VECTOR_DIR: Path = PROJECT_ROOT / "vector_database"
    RESULTS_DIR: Path = PROJECT_ROOT / "results"

    # Database
    DATABASE_URL: str = f"sqlite:///{(PROJECT_ROOT / 'datasets' / 'securegraphrag.db').as_posix()}"

    # JWT Authentication
    SECRET_KEY: str = "securegraphrag-healthcare-research-secret-key-2026-btech"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Cloud LLM Configuration (Groq / OpenAI compatible)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = "llama-3.1-8b-instant"

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000"
    ]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()

# Ensure required directories exist
for directory in [
    settings.UPLOAD_DIR,
    settings.PROCESSED_DIR,
    settings.GRAPH_DIR,
    settings.VECTOR_DIR,
    settings.RESULTS_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)
