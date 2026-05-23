import re
from database.connection import SessionLocal
from database.models import Judgment


class CitationChecker:
    CITATION_PATTERNS = [
        r'\b\d{4}\s+(?:SCC|SCR|AIR|CriLJ|MLJ)\s+\d+\b',
        r'\bAIR\s+\d{4}\s+SC\s+\d+\b',
        r'\b\d{4}\s+INSC\s+\d+\b',
    ]

    def extract_citations(self, text: str) -> list[str]:
        citations = []
        for pattern in self.CITATION_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            citations.extend(matches)
        return list(set(citations))

    def verify_chunks(self, chunks: list[dict]) -> list[dict]:
        if not chunks:
            return []
        db = SessionLocal()
        try:
            for chunk in chunks:
                judgment_id = chunk.get("judgment_id")
                if judgment_id:
                    exists = db.query(Judgment).filter(
                        Judgment.doc_id == judgment_id
                    ).first()
                    chunk["verified"] = exists is not None
                else:
                    chunk["verified"] = False
            return chunks
        except Exception as e:
            print(f"Verification failed: {e}")
            return chunks
        finally:
            db.close()
