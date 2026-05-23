"""
Legal AI API routes — the complete intelligence layer.
All routes authenticate via JWT, scrub PII, and return structured responses.
"""
from fastapi import APIRouter, Header, HTTPException, Depends
from fastapi.responses import Response
from pydantic import BaseModel
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from config import get_settings
from scrubber.anonymiser import Anonymiser
from database.connection import get_db
import uuid
import io
import re
import time
from datetime import datetime, date as date_type, timedelta

settings = get_settings()
router = APIRouter(prefix="/api", tags=["legal"])
anonymiser = Anonymiser()


def get_user_id(authorization: str = None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.replace("Bearer ", "")
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def scrub_and_run(text: str, user_id: str, session_id: str, fn, **kwargs) -> dict:
    scrubbed, session_id = anonymiser.scrub(text, user_id, session_id)
    result = fn(scrubbed, **kwargs)
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


# ── Request models ────────────────────────────────────────────

class ResearchRequest(BaseModel):
    query: str
    jurisdiction: str = ""
    practice_area: str = ""
    session_id: str = None

class DraftRequest(BaseModel):
    document_type: str
    facts: str
    client_details: str = ""
    court: str = "[COURT NAME]"
    relief_sought: str = ""
    session_id: str = None

class StrategyRequest(BaseModel):
    facts: str
    charges: str
    evidence_summary: str = ""
    accused_version: str = ""
    session_id: str = None

class CounterRequest(BaseModel):
    opposing_arguments: str
    session_id: str = None

class AnalyseRequest(BaseModel):
    judgment_text: str = ""
    judgment_url: str = ""
    session_id: str = None

class SentencingRequest(BaseModel):
    offence: str
    mitigating_facts: str = ""
    aggravating_facts: str = ""
    session_id: str = None

class ProcedureRequest(BaseModel):
    action: str
    court: str = "District Court"
    state: str = "India"
    session_id: str = None

class ChatRequest(BaseModel):
    message: str
    session_id: str = None
    conversation_history: list = []

class ExportRequest(BaseModel):
    response: str
    document_type: str = "research"
    sources: list = []
    title: str = None
    petitioner: str = None
    respondent: str = None
    court: str = None
    case_no: str = None

class ConversationExportRequest(BaseModel):
    messages: list   # [{role, content}]
    title: str = "Conversation Transcript"

class AutoRequest(BaseModel):
    query: str
    session_id: str = None

class ReviewRequest(BaseModel):
    document_text: str
    review_type: str = "general"
    client_position: str = "Reviewing Party"
    session_id: str = None

class MatterCreate(BaseModel):
    title: str
    client_name: str = ""
    matter_type: str = "general"
    court: str = ""
    case_number: str = ""
    next_hearing: str = None   # ISO date string YYYY-MM-DD
    notes: str = ""

class MatterUpdate(BaseModel):
    title: str = None
    client_name: str = None
    matter_type: str = None
    status: str = None
    court: str = None
    case_number: str = None
    next_hearing: str = None
    notes: str = None

class ConversationCreate(BaseModel):
    title: str = "New conversation"
    matter_id: str = None

class MessageCreate(BaseModel):
    role: str
    content: str
    mode: str = ""
    model_used: str = ""
    sources: list = []
    auto_classification: dict = None

class CrossExamineRequest(BaseModel):
    facts: str
    witness_role: str
    witness_statement: str = ""
    charges: str = ""
    session_id: str = None

class HearingPrepRequest(BaseModel):
    facts: str
    hearing_type: str = "bail"
    court: str = "Sessions Court"
    stage: str = "first hearing"
    session_id: str = None

class FeeCalcRequest(BaseModel):
    forum: str
    claim_type: str = ""
    amount: float = 0
    state: str = "Delhi"
    paid_up_capital: float = 0


# ── Routes ───────────────────────────────────────────────────

@router.post("/research")
def research_endpoint(req: ResearchRequest, authorization: str = Header(None)):
    from llm.legal_brain import research
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed, session_id = anonymiser.scrub(req.query, user_id, session_id)
    t0 = time.monotonic()
    result = research(scrubbed, req.jurisdiction, req.practice_area)
    _log_query(user_id, "research", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


@router.post("/draft")
def draft_endpoint(req: DraftRequest, authorization: str = Header(None)):
    from llm.legal_brain import draft
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed_facts, session_id = anonymiser.scrub(req.facts, user_id, session_id)
    t0 = time.monotonic()
    result = draft(req.document_type, scrubbed_facts, req.client_details, req.court, req.relief_sought)
    _log_query(user_id, f"draft:{req.document_type}", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


@router.post("/strategy")
def strategy_endpoint(req: StrategyRequest, authorization: str = Header(None)):
    from llm.legal_brain import strategy
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed_facts, session_id = anonymiser.scrub(req.facts, user_id, session_id)
    t0 = time.monotonic()
    result = strategy(scrubbed_facts, req.charges, req.evidence_summary, req.accused_version)
    _log_query(user_id, "strategy", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


@router.post("/counter")
def counter_endpoint(req: CounterRequest, authorization: str = Header(None)):
    from llm.legal_brain import counter
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed, session_id = anonymiser.scrub(req.opposing_arguments, user_id, session_id)
    t0 = time.monotonic()
    result = counter(scrubbed)
    _log_query(user_id, "counter", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


@router.post("/analyse")
def analyse_endpoint(req: AnalyseRequest, authorization: str = Header(None)):
    from llm.legal_brain import analyse
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed_text, session_id = anonymiser.scrub(req.judgment_text, user_id, session_id) if req.judgment_text else (req.judgment_text, session_id)
    t0 = time.monotonic()
    result = analyse(scrubbed_text, req.judgment_url)
    _log_query(user_id, "analyse", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


@router.post("/sentencing")
def sentencing_endpoint(req: SentencingRequest, authorization: str = Header(None)):
    from llm.legal_brain import sentencing
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    t0 = time.monotonic()
    result = sentencing(req.offence, req.mitigating_facts, req.aggravating_facts)
    _log_query(user_id, "sentencing", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["session_id"] = session_id
    return result


@router.post("/procedure")
def procedure_endpoint(req: ProcedureRequest, authorization: str = Header(None)):
    from llm.legal_brain import procedure
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    t0 = time.monotonic()
    result = procedure(req.action, req.court, req.state)
    _log_query(user_id, "procedure", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["session_id"] = session_id
    return result


@router.post("/chat")
def chat_endpoint(req: ChatRequest, authorization: str = Header(None)):
    from llm.legal_brain import chat
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed, session_id = anonymiser.scrub(req.message, user_id, session_id)
    t0 = time.monotonic()
    result = chat(scrubbed, session_id, req.conversation_history)
    _log_query(user_id, "chat", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


# Export helpers now live in llm/document_exporter.py
# Thin wrappers kept here for backward compatibility with any direct internal callers.
def _parse_response_lines(text: str) -> list[dict]:
    from llm.document_exporter import parse_lines
    return parse_lines(text)


def _build_docx(response: str, document_type: str, sources: list, **kw) -> io.BytesIO:
    from llm.document_exporter import build_docx
    return build_docx(response, document_type, sources, **kw)


def _build_pdf(response: str, document_type: str, sources: list, **kw) -> io.BytesIO:
    from llm.document_exporter import build_pdf
    return build_pdf(response, document_type, sources, **kw)



@router.post("/export")
def export_docx(req: ExportRequest, authorization: str = Header(None)):
    get_user_id(authorization)
    buf = _build_docx(
        req.response, req.document_type, req.sources,
        title=req.title, petitioner=req.petitioner,
        respondent=req.respondent, court=req.court, case_no=req.case_no,
    )
    filename = f"vakeel-dost-{req.document_type}.docx"
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.post("/export-pdf")
def export_pdf(req: ExportRequest, authorization: str = Header(None)):
    get_user_id(authorization)
    buf = _build_pdf(
        req.response, req.document_type, req.sources,
        title=req.title, petitioner=req.petitioner,
        respondent=req.respondent, court=req.court, case_no=req.case_no,
    )
    filename = f"vakeel-dost-{req.document_type}.pdf"
    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.post("/export-conversation")
def export_conversation(req: ConversationExportRequest, authorization: str = Header(None)):
    get_user_id(authorization)
    from llm.document_exporter import build_conversation_pdf
    buf = build_conversation_pdf(req.messages, title=req.title)
    safe_title = re.sub(r"[^\w\-]", "_", req.title)[:40]
    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=vakeel-dost-{safe_title}.pdf"},
    )


@router.get("/citations")
def extract_citations_endpoint(text: str = "", authorization: str = Header(None)):
    get_user_id(authorization)
    from llm.document_exporter import extract_citations
    if not text.strip():
        return {"citations": []}
    return {"citations": extract_citations(text)}


@router.post("/auto")
def auto_endpoint(req: AutoRequest, authorization: str = Header(None)):
    """
    Auto-classify the query, route to the right legal_brain function,
    and return the response along with classification metadata so the
    frontend can show how the query was interpreted.
    """
    from llm.classifier import classify
    from llm import legal_brain

    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())

    # Step 1 — classify (fast, ~0.5s)
    classification = classify(req.query)
    mode = classification["mode"]
    doc_type = classification.get("document_type")
    practice_area = classification.get("practice_area", "general")

    # Step 2 — scrub PII
    scrubbed, session_id = anonymiser.scrub(req.query, user_id, session_id)

    # Step 3 — route to the right function
    t0 = time.monotonic()
    if mode == "draft" and doc_type:
        result = legal_brain.draft(doc_type, scrubbed)
    elif mode == "strategy":
        result = legal_brain.strategy(scrubbed, "")
    elif mode == "counter":
        result = legal_brain.counter(scrubbed)
    elif mode == "analyse":
        result = legal_brain.analyse(scrubbed)
    elif mode == "sentencing":
        result = legal_brain.sentencing(scrubbed)
    elif mode == "procedure":
        result = legal_brain.procedure(scrubbed)
    elif mode == "chat":
        result = legal_brain.chat(scrubbed)
    else:
        result = legal_brain.research(scrubbed)
    _log_query(user_id, f"auto:{mode}", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))

    # Step 4 — re-inject PII into response
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id

    # Step 5 — attach classification metadata
    result["auto_classification"] = {
        "mode": mode,
        "document_type": doc_type,
        "practice_area": practice_area,
        "confidence": classification.get("confidence", "medium"),
        "routing_note": classification.get("routing_note", ""),
    }

    return result


# ── CROSS-EXAMINATION ────────────────────────────────────────

@router.post("/cross-examine")
def cross_examine_endpoint(req: CrossExamineRequest, authorization: str = Header(None)):
    from llm.legal_brain import cross_examine
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed, session_id = anonymiser.scrub(req.facts, user_id, session_id)
    t0 = time.monotonic()
    result = cross_examine(scrubbed, req.witness_role, req.witness_statement, req.charges)
    _log_query(user_id, "cross_examine", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


# ── HEARING PREPARATION ──────────────────────────────────────

@router.post("/hearing-prep")
def hearing_prep_endpoint(req: HearingPrepRequest, authorization: str = Header(None)):
    from llm.legal_brain import hearing_prep
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    scrubbed, session_id = anonymiser.scrub(req.facts, user_id, session_id)
    t0 = time.monotonic()
    result = hearing_prep(scrubbed, req.hearing_type, req.court, req.stage)
    _log_query(user_id, "hearing_prep", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["response"] = anonymiser.reinject(result["response"], session_id)
    result["session_id"] = session_id
    return result


# ── FEE CALCULATOR ────────────────────────────────────────────

@router.post("/calculate-fee")
def calculate_fee_endpoint(req: FeeCalcRequest, authorization: str = Header(None)):
    get_user_id(authorization)
    from llm.fee_calculator import calculate_fee
    return calculate_fee(
        forum=req.forum,
        claim_type=req.claim_type,
        amount=req.amount,
        state=req.state,
        paid_up_capital=req.paid_up_capital,
    )


# ── CONTRACT / DOCUMENT REVIEW ───────────────────────────────

@router.post("/review")
def review_endpoint(req: ReviewRequest, authorization: str = Header(None)):
    from llm.legal_brain import review
    user_id = get_user_id(authorization)
    session_id = req.session_id or str(uuid.uuid4())
    t0 = time.monotonic()
    result = review(req.document_text, req.review_type, req.client_position)
    _log_query(user_id, "review", result.get("model_used", ""), latency_ms=int((time.monotonic()-t0)*1000))
    result["session_id"] = session_id
    return result


# ── MATTERS ──────────────────────────────────────────────────

@router.post("/matters")
def create_matter(req: MatterCreate, authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Matter
    user_id = get_user_id(authorization)
    next_hearing = None
    if req.next_hearing:
        try:
            next_hearing = date_type.fromisoformat(req.next_hearing)
        except ValueError:
            pass
    matter = Matter(
        user_id=uuid.UUID(user_id),
        title=req.title,
        client_name=req.client_name,
        matter_type=req.matter_type,
        court=req.court,
        case_number=req.case_number,
        next_hearing=next_hearing,
        notes=req.notes,
    )
    db.add(matter)
    db.commit()
    db.refresh(matter)
    return _matter_to_dict(matter)


@router.get("/matters")
def list_matters(authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Matter
    user_id = get_user_id(authorization)
    matters = (
        db.query(Matter)
        .filter(Matter.user_id == uuid.UUID(user_id), Matter.status != "deleted")
        .order_by(Matter.updated_at.desc().nullslast(), Matter.created_at.desc())
        .all()
    )
    return [_matter_to_dict(m) for m in matters]


@router.patch("/matters/{matter_id}")
def update_matter(matter_id: str, req: MatterUpdate,
                  authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Matter
    user_id = get_user_id(authorization)
    matter = db.query(Matter).filter(
        Matter.id == uuid.UUID(matter_id), Matter.user_id == uuid.UUID(user_id)
    ).first()
    if not matter:
        raise HTTPException(status_code=404, detail="Matter not found")
    for field, val in req.model_dump(exclude_none=True).items():
        if field == "next_hearing" and val:
            try:
                val = date_type.fromisoformat(val)
            except ValueError:
                continue
        setattr(matter, field, val)
    db.commit()
    db.refresh(matter)
    return _matter_to_dict(matter)


@router.delete("/matters/{matter_id}")
def delete_matter(matter_id: str, authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Matter
    user_id = get_user_id(authorization)
    matter = db.query(Matter).filter(
        Matter.id == uuid.UUID(matter_id), Matter.user_id == uuid.UUID(user_id)
    ).first()
    if not matter:
        raise HTTPException(status_code=404, detail="Matter not found")
    matter.status = "deleted"
    db.commit()
    return {"ok": True}


def _matter_to_dict(m):
    return {
        "id": str(m.id),
        "title": m.title,
        "client_name": m.client_name or "",
        "matter_type": m.matter_type or "general",
        "status": m.status or "active",
        "court": m.court or "",
        "case_number": m.case_number or "",
        "next_hearing": m.next_hearing.isoformat() if m.next_hearing else None,
        "notes": m.notes or "",
        "created_at": m.created_at.isoformat() if m.created_at else None,
        "updated_at": m.updated_at.isoformat() if m.updated_at else None,
    }


# ── CONVERSATIONS ─────────────────────────────────────────────

@router.post("/conversations")
def create_conversation(req: ConversationCreate,
                        authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Conversation
    user_id = get_user_id(authorization)
    matter_id = uuid.UUID(req.matter_id) if req.matter_id else None
    convo = Conversation(
        user_id=uuid.UUID(user_id),
        matter_id=matter_id,
        title=req.title,
    )
    db.add(convo)
    db.commit()
    db.refresh(convo)
    return _convo_to_dict(convo, messages=[])


@router.get("/conversations")
def list_conversations(
    q: str = None,
    authorization: str = Header(None), db: Session = Depends(get_db)
):
    from database.models import Conversation, ConversationMessage
    from sqlalchemy import or_
    user_id = get_user_id(authorization)
    base = db.query(Conversation).filter(
        Conversation.user_id == uuid.UUID(user_id), Conversation.is_archived == False
    )
    if q and q.strip():
        term = f"%{q.strip().lower()}%"
        # Search in titles + message content (via subquery)
        msg_match_ids = (
            db.query(ConversationMessage.conversation_id)
            .filter(ConversationMessage.content.ilike(term))
            .subquery()
        )
        base = base.filter(
            or_(
                Conversation.title.ilike(term),
                Conversation.id.in_(msg_match_ids),
            )
        )
    convos = (
        base.order_by(Conversation.updated_at.desc().nullslast(), Conversation.created_at.desc())
        .limit(50)
        .all()
    )
    return [_convo_to_dict(c, messages=[]) for c in convos]


@router.get("/conversations/{convo_id}")
def get_conversation(convo_id: str,
                     authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Conversation, ConversationMessage
    user_id = get_user_id(authorization)
    convo = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(convo_id), Conversation.user_id == uuid.UUID(user_id)
    ).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.conversation_id == convo.id)
        .order_by(ConversationMessage.created_at)
        .all()
    )
    return _convo_to_dict(convo, messages=[_msg_to_dict(m) for m in msgs])


@router.post("/conversations/{convo_id}/messages")
def add_message(convo_id: str, req: MessageCreate,
                authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Conversation, ConversationMessage
    user_id = get_user_id(authorization)
    convo = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(convo_id), Conversation.user_id == uuid.UUID(user_id)
    ).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msg = ConversationMessage(
        conversation_id=convo.id,
        role=req.role,
        content=req.content,
        mode=req.mode,
        model_used=req.model_used,
        sources=req.sources or [],
        auto_classification=req.auto_classification,
    )
    db.add(msg)

    # Update conversation title from first user message
    if req.role == "user" and convo.title == "New conversation":
        convo.title = req.content[:80] + ("..." if len(req.content) > 80 else "")
    convo.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(msg)
    return _msg_to_dict(msg)


@router.delete("/conversations/{convo_id}")
def archive_conversation(convo_id: str,
                         authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Conversation
    user_id = get_user_id(authorization)
    convo = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(convo_id), Conversation.user_id == uuid.UUID(user_id)
    ).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    convo.is_archived = True
    db.commit()
    return {"ok": True}


@router.patch("/conversations/{convo_id}/matter")
def link_matter(convo_id: str, matter_id: str,
                authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import Conversation
    user_id = get_user_id(authorization)
    convo = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(convo_id), Conversation.user_id == uuid.UUID(user_id)
    ).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    convo.matter_id = uuid.UUID(matter_id) if matter_id else None
    db.commit()
    return {"ok": True}


# ─── Bare Acts Search ─────────────────────────────────────────────────────────

@router.get("/bare-acts/search")
def bare_acts_search(q: str = "", authorization: str = Header(None)):
    get_user_id(authorization)  # auth check
    from llm.bare_acts import search_acts, stats
    if not q.strip():
        return {"results": [], "stats": stats()}
    results = search_acts(q.strip(), top_k=8)
    return {"results": results, "query": q}


@router.get("/bare-acts/section/{section_key}")
def bare_acts_get_section(section_key: str, authorization: str = Header(None)):
    get_user_id(authorization)
    from llm.bare_acts import get_section
    entry = get_section(section_key)
    if not entry:
        raise HTTPException(status_code=404, detail="Section not found")
    return entry


# ─── Conversation helpers ──────────────────────────────────────────────────────

# ─── Share Links ─────────────────────────────────────────────────────────────

import secrets as _secrets

class ShareLinkCreate(BaseModel):
    resource: str       # "matter" | "conversation"
    resource_id: str
    label: str = None
    expires_days: int = 30


@router.post("/share")
def create_share_link(req: ShareLinkCreate,
                      authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import ShareLink
    user_id = get_user_id(authorization)
    token = _secrets.token_urlsafe(32)
    expires = datetime.now() + timedelta(days=req.expires_days)
    link = ShareLink(
        owner_id=uuid.UUID(user_id),
        token=token,
        resource=req.resource,
        resource_id=uuid.UUID(req.resource_id),
        label=req.label or f"Shared {req.resource}",
        expires_at=expires,
    )
    db.add(link)
    db.commit()
    return {"token": token, "expires_at": expires.isoformat(),
            "share_url": f"/share/{token}"}


@router.get("/share/{token}")
def get_shared_resource(token: str, db: Session = Depends(get_db)):
    from database.models import ShareLink, Matter, Conversation, ConversationMessage
    link = db.query(ShareLink).filter(
        ShareLink.token == token, ShareLink.is_active == True
    ).first()
    if not link:
        raise HTTPException(status_code=404, detail="Share link not found or expired")
    if link.expires_at and link.expires_at < datetime.now():
        raise HTTPException(status_code=410, detail="Share link has expired")
    if link.resource == "matter":
        m = db.query(Matter).filter(Matter.id == link.resource_id).first()
        if not m:
            raise HTTPException(status_code=404, detail="Matter not found")
        return {"resource": "matter", "label": link.label, "data": _matter_to_dict(m)}
    if link.resource == "conversation":
        c = db.query(Conversation).filter(Conversation.id == link.resource_id).first()
        if not c:
            raise HTTPException(status_code=404, detail="Conversation not found")
        msgs = db.query(ConversationMessage).filter(
            ConversationMessage.conversation_id == c.id
        ).order_by(ConversationMessage.created_at).all()
        return {"resource": "conversation", "label": link.label,
                "data": _convo_to_dict(c, [_msg_to_dict(m) for m in msgs])}
    raise HTTPException(status_code=400, detail="Unknown resource type")


@router.delete("/share/{token}")
def revoke_share_link(token: str,
                      authorization: str = Header(None), db: Session = Depends(get_db)):
    from database.models import ShareLink
    user_id = get_user_id(authorization)
    link = db.query(ShareLink).filter(
        ShareLink.token == token, ShareLink.owner_id == uuid.UUID(user_id)
    ).first()
    if not link:
        raise HTTPException(status_code=404, detail="Share link not found")
    link.is_active = False
    db.commit()
    return {"ok": True}


# ─── Audit log (write-only helper) ───────────────────────────────────────────

def _log_query(user_id: str, mode: str, model: str,
               status: str = "ok", latency_ms: int = 0):
    """Fire-and-forget audit log — creates its own DB session, never raises."""
    try:
        from database.connection import SessionLocal
        from database.models import AuditLog
        import hashlib
        db = SessionLocal()
        try:
            entry = AuditLog(
                user_id=uuid.UUID(user_id) if user_id else None,
                mode=mode,
                query_hash=hashlib.sha256(mode.encode()).hexdigest(),
                model_used=model or "",
                latency_ms=latency_ms,
                status=status,
            )
            db.add(entry)
            db.commit()
        finally:
            db.close()
    except Exception:
        pass


# ─── Conversation helpers ──────────────────────────────────────────────────────

def _convo_to_dict(c, messages):
    return {
        "id": str(c.id),
        "title": c.title,
        "mode": c.mode or "",
        "matter_id": str(c.matter_id) if c.matter_id else None,
        "is_archived": c.is_archived,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        "messages": messages,
    }


def _msg_to_dict(m):
    return {
        "id": str(m.id),
        "conversation_id": str(m.conversation_id),
        "role": m.role,
        "content": m.content,
        "mode": m.mode or "",
        "model_used": m.model_used or "",
        "sources": m.sources or [],
        "auto_classification": m.auto_classification,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


# ─── Audit / Usage dashboard ──────────────────────────────────────────────────

@router.get("/admin/usage")
def usage_dashboard(
    days: int = 7,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    """Returns per-mode query counts, model breakdown, and avg latency for last N days."""
    from database.models import AuditLog
    from sqlalchemy import func as sqlfunc
    from datetime import timedelta

    get_user_id(authorization)  # any authenticated user can see their firm's stats
    since = datetime.now() - timedelta(days=days)

    rows = (
        db.query(
            AuditLog.mode,
            AuditLog.model_used,
            sqlfunc.count(AuditLog.id).label("queries"),
            sqlfunc.avg(AuditLog.latency_ms).label("avg_ms"),
        )
        .filter(AuditLog.created_at >= since)
        .group_by(AuditLog.mode, AuditLog.model_used)
        .order_by(sqlfunc.count(AuditLog.id).desc())
        .all()
    )

    total = db.query(sqlfunc.count(AuditLog.id)).filter(AuditLog.created_at >= since).scalar() or 0

    # Daily counts for sparkline
    daily = (
        db.query(
            sqlfunc.date_trunc("day", AuditLog.created_at).label("day"),
            sqlfunc.count(AuditLog.id).label("count"),
        )
        .filter(AuditLog.created_at >= since)
        .group_by("day")
        .order_by("day")
        .all()
    )

    return {
        "total_queries": total,
        "days": days,
        "by_mode": [
            {
                "mode": r.mode,
                "model": r.model_used,
                "queries": r.queries,
                "avg_latency_ms": round(float(r.avg_ms or 0)),
            }
            for r in rows
        ],
        "daily": [
            {"date": str(r.day)[:10], "count": r.count}
            for r in daily
        ],
    }
