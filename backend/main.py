from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.auth import router as auth_router
from api.query import router as query_router
from api.legal import router as legal_router
from config import get_settings

settings = get_settings()

app = FastAPI(title="Vakeel Dost AI", version="1.0.0")


@app.on_event("startup")
def create_tables():
    from database.connection import engine, Base
    import database.models  # noqa — registers all models
    Base.metadata.create_all(bind=engine)

import os

_EXTRA = os.getenv("ALLOWED_ORIGINS", "")
_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:3000",
] + [o.strip() for o in _EXTRA.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_ORIGINS,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(query_router)
app.include_router(legal_router)

@app.get("/")
def root():
    return {"status": "ok", "app": settings.APP_NAME}

@app.get("/health")
def health():
    from database.connection import test_connection
    db_ok = test_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected"
    }