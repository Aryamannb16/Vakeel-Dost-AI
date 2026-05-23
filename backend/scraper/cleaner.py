# ============================================================
# scraper/cleaner.py
# ============================================================
# This file takes raw judgment text and cleans it up.
# It also splits long judgments into smaller chunks
# that are the right size for AI to process.
#
# Why chunks? AI can only read limited text at once.
# We split into 800-word pieces with 100-word overlaps
# so nothing important gets cut off at the edges.
# ============================================================

import re


class JudgmentCleaner:
    """
    Cleans and chunks raw judgment text.

    Usage:
        cleaner = JudgmentCleaner()
        clean_text = cleaner.clean(raw_text)
        chunks = cleaner.chunk(clean_text)
    """

    # ── Clean the raw text ────────────────────────────────────
    def clean(self, raw_text: str) -> str:
        """
        Removes junk from raw judgment text.
        Returns clean readable text.
        """
        if not raw_text:
            return ""

        text = raw_text

        # Remove page numbers sitting alone on a line
        text = re.sub(r"\n\s*\d{1,4}\s*\n", "\n", text)

        # Remove court stamps
        text = re.sub(
            r"\b(REPORTABLE|NOT REPORTABLE|NON-REPORTABLE)\b",
            "",
            text,
            flags=re.IGNORECASE
        )

        # Remove excessive blank lines — max 2 in a row
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove excessive spaces — max 1 in a row
        text = re.sub(r" {2,}", " ", text)

        # Remove common headers that repeat on every page
        text = re.sub(
            r"IN THE SUPREME COURT OF INDIA\s*",
            "",
            text
        )
        text = re.sub(
            r"(CIVIL|CRIMINAL) APPELLATE JURISDICTION\s*",
            "",
            text
        )

        return text.strip()

    # ── Split into chunks ─────────────────────────────────────
    def chunk(
        self,
        text: str,
        chunk_size: int = 800,
        overlap: int = 100
    ) -> list[str]:
        """
        Splits text into overlapping chunks for vector search.

        Args:
            text: Clean judgment text
            chunk_size: Words per chunk
            overlap: Words shared between neighbouring chunks

        Returns:
            List of text chunks ready for embedding
        """
        if not text:
            return []

        words = text.split()

        if len(words) == 0:
            return []

        chunks = []
        start = 0

        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunk = " ".join(words[start:end])

            # Only keep chunks with real content
            if len(chunk.strip()) > 100:
                chunks.append(chunk)

            # Move forward by chunk_size minus overlap
            # This creates the overlap between chunks
            start += chunk_size - overlap

        return chunks

    # ── Clean and chunk in one step ───────────────────────────
    def clean_and_chunk(self, raw_text: str) -> list[str]:
        """
        Convenience method — cleans then chunks in one call.

        Usage:
            chunks = cleaner.clean_and_chunk(raw_judgment_text)
        """
        clean_text = self.clean(raw_text)
        return self.chunk(clean_text)


# ── Quick test ────────────────────────────────────────────────
if __name__ == "__main__":
    sample = """
    IN THE SUPREME COURT OF INDIA
    CRIMINAL APPELLATE JURISDICTION

    1

    The appellant was convicted under Section 302 IPC by the
    Sessions Court. The High Court affirmed the conviction.
    The matter comes before this Court on appeal.

    2

    The learned counsel for the appellant submitted that the
    evidence on record does not establish the guilt of the
    accused beyond reasonable doubt.
    """

    cleaner = JudgmentCleaner()
    chunks = cleaner.clean_and_chunk(sample)

    print(f"✅ Cleaner working — produced {len(chunks)} chunks")
    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i+1}:")
        print(chunk[:100] + "...")