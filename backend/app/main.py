from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.app.core.config import settings
from backend.app.core.init_db import init_database
from backend.app.services.vector_service import vector_store

# Import all routers
from backend.app.routers.auth_router import router as auth_router
from backend.app.routers.document_router import router as document_router
from backend.app.routers.graph_router import router as graph_router
from backend.app.routers.chat_router import router as chat_router
from backend.app.routers.policy_router import router as policy_router
from backend.app.routers.audit_router import router as audit_router
from backend.app.routers.dashboard_router import router as dashboard_router
from backend.app.routers.evaluation_router import router as evaluation_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure DB tables and seeds exist
    init_database()
    vector_store.build_index_from_db()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    lifespan=lifespan
)

# CORS middleware for React Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for local research deployment
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "Welcome to SecureGraphRAG Healthcare!",
        "framework": "Adaptive & Privacy-Preserving Knowledge Retrieval Framework for Healthcare",
        "status": "online",
        "version": settings.VERSION,
        "docs_url": "/docs"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "vector_index_ready": vector_store.is_fitted
    }

# Register all API routers under /api and root prefixes for flexible routing
routers = [
    auth_router,
    document_router,
    graph_router,
    chat_router,
    policy_router,
    audit_router,
    dashboard_router,
    evaluation_router
]

for r in routers:
    app.include_router(r, prefix=settings.API_PREFIX)
    app.include_router(r)  # Also mount directly for direct access
