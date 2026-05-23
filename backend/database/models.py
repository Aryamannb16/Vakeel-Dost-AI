# ============================================================
# database/models.py
# ============================================================
# This file defines every table in our database.
# Each class = one table.
# Add a new class here to create a new table.
# ============================================================

from sqlalchemy import (
    Column, String, Text, Boolean,
    Integer, Float, DateTime, Date,
    ARRAY, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from database.connection import Base
import uuid


# ── Table 1: Users ───────────────────────────────────────────
class User(Base):
    """
    Stores lawyer accounts.
    One row = one lawyer using Vakeel Dost AI.
    """
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    full_name = Column(String(255))
    bar_number = Column(String(50))    # Bar Council enrollment number
    plan = Column(String(20), default="trial")  # trial, practitioner, professional
    queries_used = Column(Integer, default=0)   # Track usage for plan limits
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ── Table 2: Judgments ───────────────────────────────────────
class Judgment(Base):
    """
    Stores metadata about each judgment we have scraped.
    The actual text is stored in chunks in JudgmentChunk.
    One row = one court judgment.
    """
    __tablename__ = "judgments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doc_id = Column(String(100), unique=True, nullable=False)  # Indian Kanoon ID
    title = Column(Text)
    case_name = Column(Text)
    court = Column(String(100))        # Supreme Court, Delhi HC, etc.
    date = Column(Date)
    year = Column(Integer)
    judges = Column(ARRAY(Text))       # List of judge names
    subject_tags = Column(ARRAY(Text)) # Topics: bail, property, NI Act, etc.
    source_url = Column(Text)
    is_scraped = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())


# ── Table 3: Judgment Chunks ─────────────────────────────────
class JudgmentChunk(Base):
    """
    Stores judgment text cut into small pieces for vector search.
    One judgment = many chunks.
    The embedding column stores the vector for similarity search.
    """
    __tablename__ = "judgment_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    judgment_id = Column(String(100), nullable=False)  # Links to Judgment.doc_id
    chunk_index = Column(Integer, nullable=False)       # Order of chunk in judgment
    content = Column(Text, nullable=False)              # The actual text
    embedding = Column(Vector(3072))                    # gemini-embedding-2 = 3072 dims
    created_at = Column(DateTime, server_default=func.now())


# ── Table 4: Citations ───────────────────────────────────────
class Citation(Base):
    """
    Stores citation metadata and good law status.
    This is what we check when verifying citations in drafts.
    One row = one verified citation.
    """
    __tablename__ = "citations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doc_id = Column(String(100), unique=True)           # Links to Judgment.doc_id
    case_name = Column(Text, nullable=False)
    neutral_citation = Column(String(200))              # e.g. 2024 INSC 123
    court = Column(String(100))
    date = Column(Date)
    is_good_law = Column(Boolean, default=True)         # False if overruled
    overruled_by = Column(String(200))                  # Citation that overruled this
    distinguished_by = Column(ARRAY(Text))              # Citations that distinguished this
    created_at = Column(DateTime, server_default=func.now())


# ── Table 5: Anonymisation Maps ──────────────────────────────
class AnonMap(Base):
    """
    Stores PII anonymisation maps for each session.
    Ram Sharma → CLIENT_A mapping lives here temporarily.
    Auto-deleted after 8 hours for privacy.
    """
    __tablename__ = "anon_maps"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(String(100), unique=True, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    map_data = Column(JSONB, nullable=False)            # The actual mapping stored as JSON
    created_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime, nullable=False)       # Delete after this time


# ── Table 6: Query History ───────────────────────────────────
class QueryHistory(Base):
    __tablename__ = "query_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    query_type = Column(String(50))
    created_at = Column(DateTime, server_default=func.now())


# ── Table 7: Matters ─────────────────────────────────────────
class Matter(Base):
    """
    A legal matter / case file. Advocates create one matter per client case.
    Conversations can be linked to a matter for organised history.
    """
    __tablename__ = "matters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    client_name = Column(String(255))
    matter_type = Column(String(50), default="general")  # criminal, civil, family, commercial, etc.
    status = Column(String(20), default="active")        # active, closed, pending
    court = Column(String(200))
    case_number = Column(String(100))
    next_hearing = Column(Date)
    notes = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ── Table 8: Conversations ───────────────────────────────────
class Conversation(Base):
    """
    A saved chat session. Each conversation belongs to a user and optionally a matter.
    """
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    matter_id = Column(UUID(as_uuid=True), ForeignKey("matters.id"), nullable=True)
    title = Column(String(255), default="New conversation")
    mode = Column(String(50))
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ── Table 9: Conversation Messages ──────────────────────────
class ConversationMessage(Base):
    """
    Individual messages within a saved conversation.
    Stores full response content, sources, and AI analysis metadata.
    """
    __tablename__ = "conversation_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)     # user | assistant
    content = Column(Text, nullable=False)
    mode = Column(String(50))
    model_used = Column(String(100))
    sources = Column(JSONB)
    auto_classification = Column(JSONB)
    created_at = Column(DateTime, server_default=func.now())


# ── Table 6: Share Links ──────────────────────────────────────
class ShareLink(Base):
    """
    Read-only share tokens for matters or conversations.
    Anyone with the token can view the shared resource (no auth required).
    """
    __tablename__ = "share_links"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id   = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token      = Column(String(64), unique=True, nullable=False, index=True)
    resource   = Column(String(20), nullable=False)   # "matter" | "conversation"
    resource_id = Column(UUID(as_uuid=True), nullable=False)
    label      = Column(String(200))
    is_active  = Column(Boolean, default=True)
    expires_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())


# ── Table 7: Audit Log ────────────────────────────────────────
class AuditLog(Base):
    """
    Append-only audit trail of every query made through the system.
    Used for compliance, billing analytics, and firm-level oversight.
    """
    __tablename__ = "audit_log"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id    = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    mode       = Column(String(50))
    query_hash = Column(String(64))   # SHA-256 of query (never store raw query in audit log)
    model_used = Column(String(100))
    tokens_in  = Column(Integer)
    tokens_out = Column(Integer)
    latency_ms = Column(Integer)
    status     = Column(String(20), default="ok")  # ok | error | fallback
    created_at = Column(DateTime, server_default=func.now())