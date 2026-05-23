# ============================================================
# scrubber/anonymiser.py
# ============================================================
# This is the main PII scrubbing engine.
# It combines regex + LLM detection, builds an anonymisation
# map, scrubs the text, and can re-inject real values later.
#
# Flow:
#   1. Run regex detector (fast, catches structured PII)
#   2. Run LLM detector (slower, catches names and places)
#   3. Build anonymisation map (Ram Sharma → CLIENT_A)
#   4. Replace all real values with placeholders
#   5. Store map in database for re-injection later
# ============================================================

import json
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.models import AnonMap
from scrubber.regex_detector import RegexPIIDetector
from scrubber.llm_detector import LLMPIIDetector


class Anonymiser:
    """
    Scrubs PII from text and stores the map for re-injection.

    Usage:
        anonymiser = Anonymiser()

        # Scrub the text
        scrubbed, session_id = anonymiser.scrub(text, user_id)

        # Later, restore real values
        restored = anonymiser.reinject(response_text, session_id)
    """

    def __init__(self):
        self.regex_detector = RegexPIIDetector()
        self.llm_detector = LLMPIIDetector()

    # ── Main scrub method ─────────────────────────────────────
    def scrub(
        self,
        text: str,
        user_id: str,
        session_id: str = None
    ) -> tuple[str, str]:
        """
        Detects and replaces all PII in text with placeholders.

        Args:
            text: The original text with real PII
            user_id: The lawyer's user ID
            session_id: Reuse existing session or create new one

        Returns:
            (scrubbed_text, session_id)
            Use session_id later to reinject real values.
        """
        if not session_id:
            session_id = str(uuid.uuid4())

        anon_map = {}
        counters = {
            "CLIENT": 0,
            "PERSON": 0,
            "PLACE": 0,
            "ORG": 0,
        }

        # ── Step 1: Regex detection ───────────────────────────
        regex_matches = self.regex_detector.detect(text)
        for match in regex_matches:
            if match.original not in anon_map:
                anon_map[match.original] = match.placeholder

        # ── Step 2: LLM detection ─────────────────────────────
        llm_results = self.llm_detector.detect(text)

        # First person name = CLIENT_A (likely the lawyer's client)
        # Remaining person names = PERSON_B, PERSON_C etc.
        for i, name in enumerate(llm_results.get("person_names", [])):
            if name and name not in anon_map:
                if i == 0:
                    counters["CLIENT"] += 1
                    suffix = chr(64 + counters["CLIENT"])  # A, B, C...
                    anon_map[name] = f"CLIENT_{suffix}"
                else:
                    counters["PERSON"] += 1
                    suffix = chr(64 + counters["PERSON"])
                    anon_map[name] = f"PERSON_{suffix}"

        for place in llm_results.get("locations", []):
            if place and place not in anon_map:
                counters["PLACE"] += 1
                anon_map[place] = f"PLACE_{counters['PLACE']}"

        for org in llm_results.get("organizations", []):
            if org and org not in anon_map:
                counters["ORG"] += 1
                anon_map[org] = f"ORG_{counters['ORG']}"

        # ── Step 3: Store the map ─────────────────────────────
        self._store_map(session_id, user_id, anon_map)

        # ── Step 4: Replace real values with placeholders ─────
        scrubbed = self._replace_all(text, anon_map)

        print(f"   🔒 Scrubbed {len(anon_map)} PII items")
        return scrubbed, session_id

    # ── Reinject real values ──────────────────────────────────
    def reinject(self, text: str, session_id: str) -> str:
        """
        Restores real values from placeholders.
        Call this on the LLM response before showing to lawyer.

        Args:
            text: LLM response with placeholders
            session_id: The session ID from the original scrub call

        Returns:
            Text with real values restored
        """
        anon_map = self._load_map(session_id)

        if not anon_map:
            return text

        # Reverse the map — placeholder → original
        reverse_map = {v: k for k, v in anon_map.items()}

        result = text
        for placeholder, original in reverse_map.items():
            result = result.replace(placeholder, original)

        return result

    # ── Replace all PII in text ───────────────────────────────
    def _replace_all(self, text: str, anon_map: dict) -> str:
        """
        Replaces all detected PII with their placeholders.
        Sorts by length descending to avoid partial replacements.
        e.g. Replace "Ram Sharma" before "Ram" so we don't
        end up with "CLIENT_A Sharma"
        """
        result = text
        sorted_items = sorted(
            anon_map.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )
        for original, placeholder in sorted_items:
            result = result.replace(original, placeholder)
        return result

    # ── Store map in database ─────────────────────────────────
    def _store_map(
        self,
        session_id: str,
        user_id: str,
        anon_map: dict
    ):
        """Saves the anonymisation map to database."""
        db: Session = SessionLocal()
        try:
            # Delete existing map for this session if any
            db.query(AnonMap).filter(
                AnonMap.session_id == session_id
            ).delete()

            # Convert user_id to UUID if possible, otherwise set to None
            try:
                uid = uuid.UUID(user_id)
            except ValueError:
                uid = None

            # Store new map — expires in 8 hours
            anon_map_row = AnonMap(
                session_id=session_id,
                user_id=uid,
                map_data=anon_map,
                expires_at=datetime.now() + timedelta(hours=8)
            )
            db.add(anon_map_row)
            db.commit()

        except Exception as e:
            print(f"   ❌ Failed to store anon map: {e}")
            db.rollback()
        finally:
            db.close()

    # ── Load map from database ────────────────────────────────
    def _load_map(self, session_id: str) -> dict:
        """Loads the anonymisation map from database."""
        db: Session = SessionLocal()
        try:
            row = db.query(AnonMap).filter(
                AnonMap.session_id == session_id,
                AnonMap.expires_at > datetime.now()
            ).first()

            if not row:
                print(f"   ⚠️  No map found for session {session_id}")
                return {}

            return row.map_data

        except Exception as e:
            print(f"   ❌ Failed to load anon map: {e}")
            return {}
        finally:
            db.close()


# ── Test ──────────────────────────────────────────────────────
if __name__ == "__main__":
    anonymiser = Anonymiser()

    test_text = """
    My client Ram Sharma from Jodhpur was arrested on 15 March 2022.
    His PAN is ABCDE1234F and phone is 9876543210.
    The FIR No. 234/2022 was filed against him.
    """

    print("Original text:")
    print(test_text)

    scrubbed, session_id = anonymiser.scrub(
        test_text,
        user_id="test-user-123"
    )

    print("\nScrubbed text:")
    print(scrubbed)

    reinjected = anonymiser.reinject(scrubbed, session_id)
    print("\nRe-injected text:")
    print(reinjected)

    print("\n✅ Anonymiser working")