# ============================================================
# config.py
# ============================================================
# This file is the single source of truth for all settings.
# Every other file imports from here.
# Never hardcode API keys anywhere else in the project.
# ============================================================

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    All settings are read from the .env file automatically.
    Add a new setting here + in .env and it's available everywhere.
    """

    # ── App ──────────────────────────────────────────────────
    APP_NAME: str = "Vakeel Dost AI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # ── Database ─────────────────────────────────────────────
    DATABASE_URL: str

    # ── AI APIs ──────────────────────────────────────────────
    GROQ_API_KEY: str
    GEMINI_API_KEY: str
    OPENAI_API_KEY: str = ""      # Optional — enables GPT-4o when set

    # ── Security ─────────────────────────────────────────────
    # Used to sign login tokens. Change this to any long random string.
    SECRET_KEY: str
    TOKEN_EXPIRE_HOURS: int = 24

    # ── Retrieval settings ───────────────────────────────────
    # How many judgment chunks to retrieve per query
    TOP_K_RESULTS: int = 8

    # ── LLM settings ─────────────────────────────────────────
    # Model used for drafting (main intelligence)
    GROQ_DRAFT_MODEL: str = "llama-3.3-70b-versatile"

    # Model used for PII detection (cheap and fast)
    GROQ_PII_MODEL: str = "llama-3.1-8b-instant"

    # Model used for embeddings
    GEMINI_EMBEDDING_MODEL: str = "models/gemini-embedding-2"

    # ── Scraper settings ─────────────────────────────────────
    INDIANKANOON_BASE_URL: str = "https://indiankanoon.org"
    # Be polite to their server — wait 1 second between requests
    SCRAPER_DELAY_SECONDS: float = 1.0

    class Config:
        # Tells pydantic to read from the .env file
        env_file = "/Users/abhardw7/vakeel-dost/.env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """
    Returns the settings object.
    lru_cache means this only runs once — settings are loaded
    once at startup and reused everywhere. Efficient and clean.

    Usage in any other file:
        from config import get_settings
        settings = get_settings()
        print(settings.APP_NAME)
    """
    return Settings()
