# ============================================================
# database/connection.py
# ============================================================
# This file handles the connection to PostgreSQL.
# Every other file that needs the database imports from here.
# We never write connection code anywhere else.
# ============================================================

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config import get_settings

settings = get_settings()

# ── Create the engine ────────────────────────────────────────
# The engine is the actual connection to PostgreSQL.
# pool_pre_ping=True means it checks the connection is alive
# before using it. Prevents errors if database restarts.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)

# ── Create a session factory ─────────────────────────────────
# A session is like a conversation with the database.
# We open one, do our work, then close it.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# ── Base class for all database models ───────────────────────
# Every table definition in models.py will inherit from this.
class Base(DeclarativeBase):
    pass

# ── Dependency for FastAPI routes ────────────────────────────
def get_db():
    """
    This function is used by FastAPI routes to get a database session.
    It automatically closes the session when the request is done.

    Usage in any route:
        from database.connection import get_db
        from sqlalchemy.orm import Session
        from fastapi import Depends

        @app.get("/something")
        def my_route(db: Session = Depends(get_db)):
            db.query(...)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ── Test the connection ───────────────────────────────────────
def test_connection():
    """
    Call this to verify the database is reachable.
    Returns True if connected, False if not.
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False