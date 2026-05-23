# ============================================================
# embeddings/embedder.py
# ============================================================
# Converts text chunks into vectors (embeddings) using
# Google Gemini. A vector captures the meaning of text
# so similar meaning = similar numbers = better search.
# ============================================================

import time
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from config import get_settings
from database.connection import SessionLocal
from database.models import Judgment, JudgmentChunk
from scraper.cleaner import JudgmentCleaner

settings = get_settings()

# Set up Gemini client
client = genai.Client(api_key=settings.GEMINI_API_KEY)


class Embedder:
    """
    Converts judgment text into vectors and stores them.

    Usage:
        embedder = Embedder()
        embedder.embed_judgment(doc_id="12345", text="judgment text...")
    """

    def __init__(self):
        self.cleaner = JudgmentCleaner()
        self.delay = 0.5

    # ── Get embedding for a search query ─────────────────────
    def get_query_embedding(self, query: str) -> list[float] | None:
        """
        Gets embedding vector for a search query.
        Returns a list of numbers, or None if it fails.
        """
        try:
            result = client.models.embed_content(
                model="models/gemini-embedding-2",
                contents=query,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_QUERY"
                )
            )
            return result.embeddings[0].values

        except Exception as e:
            print(f"   ❌ Query embedding failed: {e}")
            return None

    # ── Get embedding for a document chunk ───────────────────
    def _get_embedding(self, text: str) -> list[float] | None:
        """
        Gets embedding vector for a judgment chunk.
        """
        try:
            result = client.models.embed_content(
                model="models/gemini-embedding-2",
                contents=text,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT"
                )
            )
            return result.embeddings[0].values

        except Exception as e:
            print(f"   ❌ Embedding failed: {e}")
            return None

    # ── Embed a single judgment ───────────────────────────────
    def embed_judgment(self, doc_id: str, raw_text: str) -> int:
        """
        Cleans, chunks, embeds and saves a judgment.
        Returns number of chunks saved.
        """
        chunks = self.cleaner.clean_and_chunk(raw_text)

        if not chunks:
            print(f"   ⚠️  No chunks for {doc_id}")
            return 0

        print(f"   📝 Embedding {len(chunks)} chunks for {doc_id}")

        saved = 0
        db: Session = SessionLocal()

        try:
            for i, chunk_text in enumerate(chunks):
                embedding = self._get_embedding(chunk_text)

                if embedding is None:
                    continue

                chunk = JudgmentChunk(
                    judgment_id=doc_id,
                    chunk_index=i,
                    content=chunk_text,
                    embedding=embedding
                )

                db.add(chunk)
                saved += 1
                time.sleep(self.delay)

            db.commit()
            print(f"   ✅ Saved {saved} chunks")
            return saved

        except Exception as e:
            print(f"   ❌ Failed: {e}")
            db.rollback()
            return 0

        finally:
            db.close()

    # ── Embed all pending judgments ───────────────────────────
    def embed_all_pending(self):
        """
        Embeds all scraped judgments that haven't been
        embedded yet.
        """
        db: Session = SessionLocal()

        try:
            scraped = db.query(Judgment).filter(
                Judgment.is_scraped == True
            ).all()

            embedded_ids = {
                row[0] for row in
                db.query(JudgmentChunk.judgment_id).distinct().all()
            }

            pending = [
                j for j in scraped
                if j.doc_id not in embedded_ids
            ]

            print(f"\n📊 Scraped: {len(scraped)}")
            print(f"   Embedded: {len(embedded_ids)}")
            print(f"   Pending:  {len(pending)}")

            if not pending:
                print("✅ All judgments embedded")
                return

            for i, judgment in enumerate(pending, 1):
                print(f"\n[{i}/{len(pending)}] {judgment.title[:50]}...")

                if not judgment.source_url:
                    continue

                import requests
                from bs4 import BeautifulSoup

                try:
                    response = requests.get(
                        judgment.source_url, timeout=10
                    )
                    soup = BeautifulSoup(response.text, "html.parser")
                    content_div = soup.find("div", id="judgments")
                    if content_div:
                        text = content_div.get_text(
                            separator="\n", strip=True
                        )
                        self.embed_judgment(judgment.doc_id, text)
                except Exception as e:
                    print(f"   ❌ Could not fetch: {e}")

                time.sleep(1)

        finally:
            db.close()


# ── Test ──────────────────────────────────────────────────────
if __name__ == "__main__":
    embedder = Embedder()
    result = embedder.get_query_embedding("bail application murder")
    if result:
        print(f"✅ Embedder working — {len(result)} dimensions")
    else:
        print("❌ Embedder failed")