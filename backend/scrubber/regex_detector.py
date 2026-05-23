# ============================================================
# scrubber/regex_detector.py
# ============================================================
# Detects structured PII using pattern matching.
# Catches formatted identifiers like Aadhaar, PAN, phone
# numbers, case numbers, bank accounts etc.
#
# This runs BEFORE the LLM detector because it's faster
# and catches things the LLM might miss.
# ============================================================

import re
from dataclasses import dataclass


@dataclass
class PIIMatch:
    """
    Represents one piece of detected PII.

    original:    The actual text found e.g. "9876543210"
    placeholder: What we replace it with e.g. "PHONE_1"
    category:    What type of PII it is e.g. "phone"
    start:       Where in the text it starts
    end:         Where in the text it ends
    """
    original: str
    placeholder: str
    category: str
    start: int
    end: int


class RegexPIIDetector:
    """
    Detects structured PII in Indian legal text using regex.

    Usage:
        detector = RegexPIIDetector()
        matches = detector.detect("My client's PAN is ABCDE1234F")
        # Returns list of PIIMatch objects
    """

    # ── PII patterns for Indian legal documents ───────────────
    PATTERNS = {
        # Aadhaar: 12 digits, optionally grouped in 4s
        "aadhaar": r"\b\d{4}\s?\d{4}\s?\d{4}\b",

        # PAN: 5 letters, 4 digits, 1 letter
        "pan": r"\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b",

        # Indian phone numbers
        "phone": r"\b(\+91[\s\-]?)?[6-9]\d{9}\b",

        # Case numbers — common Indian court formats
        "case_number": (
            r"\b(Civil Suit|Criminal Case|W\.P\.|CRL\.A\.|SLP|"
            r"C\.A\.|Writ Petition|O\.S\.|R\.S\.A\.)\s*"
            r"(No\.?|Number)?\s*\d+\s*/\s*\d{4}\b"
        ),

        # FIR numbers
        "fir_number": r"\bFIR\s*(No\.?)?\s*\d+\s*/\s*\d{4}\b",

        # Bank account numbers (9 to 18 digits)
        "bank_account": r"\b\d{9,18}\b",

        # IFSC codes
        "ifsc": r"\b[A-Z]{4}0[A-Z0-9]{6}\b",

        # Voter ID
        "voter_id": r"\b[A-Z]{3}\d{7}\b",

        # Passport number
        "passport": r"\b[A-Z]{1}[0-9]{7}\b",

        # Email addresses
        "email": r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b",

        # Money amounts in Indian format
        "amount": r"₹\s*[\d,]+(?:\.\d{2})?|\bRs\.?\s*[\d,]+(?:\.\d{2})?\b",
    }

    def detect(self, text: str) -> list[PIIMatch]:
        """
        Scans text for all structured PII patterns.
        Returns a list of PIIMatch objects, one per match found.

        Example:
            text = "Call me at 9876543210 or email me at abc@gmail.com"
            matches = detector.detect(text)
            # Returns two PIIMatch objects — one phone, one email
        """
        matches = []
        # Track count per category for placeholder naming
        # e.g. PHONE_1, PHONE_2 etc.
        counters = {}

        for category, pattern in self.PATTERNS.items():
            for match in re.finditer(pattern, text, re.IGNORECASE):
                # Skip very short matches — likely false positives
                if len(match.group().strip()) < 3:
                    continue

                # Increment counter for this category
                counters[category] = counters.get(category, 0) + 1
                placeholder = f"{category.upper()}_{counters[category]}"

                matches.append(PIIMatch(
                    original=match.group(),
                    placeholder=placeholder,
                    category=category,
                    start=match.start(),
                    end=match.end()
                ))

        return matches


# ── Test ──────────────────────────────────────────────────────
if __name__ == "__main__":
    detector = RegexPIIDetector()

    test_text = """
    My client Ram Sharma (PAN: ABCDE1234F, Aadhaar: 1234 5678 9012)
    can be reached at 9876543210 or ram@gmail.com.
    The FIR No. 234/2022 was filed at Jodhpur police station.
    The cheque amount was Rs. 4,50,000.
    His bank account number is 123456789012.
    """

    matches = detector.detect(test_text)
    print(f"✅ Regex detector working — found {len(matches)} PII items:\n")
    for m in matches:
        print(f"   [{m.category}] '{m.original}' → '{m.placeholder}'")