from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from jose import jwt, JWTError
from config import get_settings
from scrubber.anonymiser import Anonymiser
from retrieval.searcher import LegalSearcher
from llm.drafter import LegalDrafter
from verification.checker import CitationChecker
import uuid
import io
from datetime import datetime

settings = get_settings()
router = APIRouter(prefix="/query", tags=["query"])
anonymiser = Anonymiser()
searcher = LegalSearcher()
drafter = LegalDrafter()
checker = CitationChecker()


class QueryRequest(BaseModel):
    query: str
    document_type: str = "research"
    session_id: str = None


class ExportRequest(BaseModel):
    draft: str
    document_type: str = "research"
    sources: list = []


def get_user_id(authorization: str = None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.replace("Bearer ", "")
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


@router.post("/")
def process_query(
    request: QueryRequest,
    authorization: str = Header(None)
):
    user_id = get_user_id(authorization)
    session_id = request.session_id or str(uuid.uuid4())

    print(f"\n[1/5] Scrubbing PII...")
    scrubbed_query, session_id = anonymiser.scrub(
        request.query, user_id, session_id
    )

    print(f"[2/5] Searching judgments...")
    chunks = searcher.search(scrubbed_query, top_k=8)

    print(f"[3/5] Verifying chunks...")
    verified_chunks = checker.verify_chunks(chunks)

    print(f"[4/5] Generating draft...")
    draft_result = drafter.draft(
        scrubbed_query,
        verified_chunks,
        request.document_type
    )

    if not draft_result["success"]:
        raise HTTPException(status_code=500, detail="Draft generation failed")

    print(f"[5/5] Reinjecting names...")
    final_draft = anonymiser.reinject(draft_result["draft"], session_id)

    return {
        "draft": final_draft,
        "document_type": request.document_type,
        "sources": verified_chunks,
        "session_id": session_id,
        "chunks_used": draft_result["chunks_used"],
    }


@router.post("/export")
def export_docx(
    request: ExportRequest,
    authorization: str = Header(None)
):
    get_user_id(authorization)

    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    title = doc.add_heading("Vakeel Dost AI — Legal Draft", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_paragraph(
        f"Document Type: {request.document_type.replace('_', ' ').title()}\n"
        f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}"
    )
    meta.style.font.size = Pt(10)
    doc.add_paragraph("")

    for line in request.draft.split("\n"):
        stripped = line.strip()
        if not stripped:
            doc.add_paragraph("")
            continue
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:], 3)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], 2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:], 1)
        else:
            p = doc.add_paragraph()
            # Handle **bold** text
            if "**" in stripped:
                parts = stripped.split("**")
                for idx, part in enumerate(parts):
                    run = p.add_run(part)
                    run.bold = (idx % 2 == 1)
            else:
                p.add_run(stripped)

    if request.sources:
        doc.add_page_break()
        doc.add_heading("Source Judgments", 1)
        for i, source in enumerate(request.sources, 1):
            case_name = source.get("case_name", "Unknown")
            court = source.get("court", "Unknown")
            year = source.get("year", "")
            url = source.get("source_url", "")
            p = doc.add_paragraph(f"{i}. {case_name}")
            p.add_run(f"\n   Court: {court} | Year: {year}")
            if url:
                p.add_run(f"\n   Source: {url}")

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)

    return Response(
        content=buffer.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": "attachment; filename=vakeel-dost-draft.docx"
        }
    )
