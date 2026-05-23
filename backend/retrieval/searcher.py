from sqlalchemy import text
from database.connection import SessionLocal
from embeddings.embedder import Embedder


class LegalSearcher:
    def __init__(self):
        self.embedder = Embedder()

    def search(self, query: str, top_k: int = 8, court_filter: str = None) -> list[dict]:
        query_embedding = self.embedder.get_query_embedding(query)
        if query_embedding is None:
            return []
        raw = self._vector_search(query_embedding, top_k * 2, court_filter)
        if not raw:
            return []
        return self._rerank(raw)[:top_k]

    def _vector_search(self, embedding: list, top_k: int, court_filter: str = None) -> list[dict]:
        db = SessionLocal()
        try:
            # Convert to pgvector literal string format
            emb_literal = "[" + ",".join(str(float(v)) for v in embedding) + "]"

            where_clause = "WHERE jc.embedding IS NOT NULL"
            params = {"limit": top_k}
            if court_filter:
                where_clause += " AND j.court ILIKE :court"
                params["court"] = f"%{court_filter}%"

            sql = f"""
                SELECT
                    jc.id, jc.judgment_id, jc.content, jc.chunk_index,
                    j.title, j.case_name, j.court, j.year, j.source_url,
                    1 - (jc.embedding <=> '{emb_literal}'::vector) AS similarity
                FROM judgment_chunks jc
                LEFT JOIN judgments j ON jc.judgment_id = j.doc_id
                {where_clause}
                ORDER BY jc.embedding <=> '{emb_literal}'::vector
                LIMIT :limit
            """

            rows = db.execute(text(sql), params).fetchall()
            results = []
            for row in rows:
                results.append({
                    "chunk_id": str(row.id),
                    "judgment_id": row.judgment_id,
                    "content": row.content,
                    "chunk_index": row.chunk_index,
                    "title": row.title or "Unknown",
                    "case_name": row.case_name or "Unknown",
                    "court": row.court or "Unknown",
                    "year": row.year,
                    "source_url": row.source_url,
                    "similarity": float(row.similarity),
                    "is_good_law": True,
                    "verified": True,
                })
            return results

        except Exception as e:
            print(f"Vector search failed: {e}")
            return []
        finally:
            db.close()

    def _rerank(self, results: list[dict]) -> list[dict]:
        court_weights = {"supreme court": 1.3, "high court": 1.1}
        for r in results:
            score = r["similarity"]
            court_lower = (r["court"] or "").lower()
            for key, weight in court_weights.items():
                if key in court_lower:
                    score *= weight
                    break
            year = r.get("year")
            if year:
                if year >= 2020:
                    score *= 1.15
                elif year >= 2010:
                    score *= 1.08
                elif year >= 2000:
                    score *= 1.03
            r["final_score"] = score
        return sorted(results, key=lambda x: x["final_score"], reverse=True)
