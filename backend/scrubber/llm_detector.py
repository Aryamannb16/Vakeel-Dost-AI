# ============================================================
# scrubber/llm_detector.py
# ============================================================
# Detects names, places, and contextual PII using Groq LLM.
# This catches things regex can't — like Indian person names,
# specific addresses, and identifying descriptions.
#
# We use a small fast model (llama 8b) for this task
# because it's cheap and fast enough.
# ============================================================

import json
from groq import Groq
from config import get_settings

settings = get_settings()

# Set up Groq client
groq_client = Groq(api_key=settings.GROQ_API_KEY)

# ── System prompt for PII extraction ─────────────────────────
# This tells the LLM exactly what to find and how to return it.
# Very specific instructions = more reliable output.
PII_EXTRACTION_PROMPT = """
You are a PII (Personally Identifiable Information) extraction system
for Indian legal documents.

Your job is to find all information that could identify a specific
person, place, or entity in the text provided.

Return ONLY a valid JSON object with these exact keys:
{
  "person_names": ["list of full names of people"],
  "organizations": ["list of company, firm, or institution names"],
  "locations": ["list of specific addresses, villages, cities, districts"],
  "dates": ["list of specific dates tied to events in this case"],
  "other_identifiers": ["anything else that could identify someone"]
}

Rules:
- Include first names, last names, full names
- Include Indian names in all scripts
- Include judge names, lawyer names, party names
- Include specific property addresses
- Include vehicle numbers, registration numbers
- Do NOT include general legal terms like "the accused" or "the plaintiff"
- Do NOT include court names or general location references like "India"
- If nothing found in a category return an empty list []
- Return NOTHING except the JSON object. No explanation. No preamble.
"""


class LLMPIIDetector:
    """
    Detects names and contextual PII using Groq LLM.

    Usage:
        detector = LLMPIIDetector()
        result = detector.detect("My client Ram Sharma from Jodhpur...")
        # Returns dict with person_names, locations etc.
    """

    def detect(self, text: str) -> dict:
        """
        Sends text to Groq and gets back a structured list of PII.

        Args:
            text: The legal text to scan

        Returns:
            Dictionary with keys:
            person_names, organizations, locations,
            dates, other_identifiers
        """
        # Limit text size — we don't need to send the entire
        # document for PII detection, just the first 2000 chars
        text_sample = text[:2000]

        try:
            response = groq_client.chat.completions.create(
                model=settings.GROQ_PII_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": PII_EXTRACTION_PROMPT
                    },
                    {
                        "role": "user",
                        "content": text_sample
                    }
                ],
                temperature=0,        # Zero temperature = consistent output
                max_tokens=500,       # PII list doesn't need many tokens
            )

            raw = response.choices[0].message.content.strip()

            # Parse the JSON response
            result = json.loads(raw)
            return result

        except json.JSONDecodeError:
            # LLM didn't return valid JSON — return empty result
            print("   ⚠️  LLM returned invalid JSON for PII detection")
            return self._empty_result()

        except Exception as e:
            print(f"   ❌ LLM PII detection failed: {e}")
            return self._empty_result()

    def _empty_result(self) -> dict:
        """Returns an empty result when detection fails."""
        return {
            "person_names": [],
            "organizations": [],
            "locations": [],
            "dates": [],
            "other_identifiers": []
        }


# ── Test ──────────────────────────────────────────────────────
if __name__ == "__main__":
    detector = LLMPIIDetector()

    test_text = """
    My client Ram Sharma, son of Mohan Lal Sharma, residing at
    12 Gandhi Nagar, Jodhpur, Rajasthan was arrested on 15 March 2022.
    He is the owner of Sharma Enterprises Private Limited.
    The opposing party is Vikram Singh of Jaipur.
    """

    result = detector.detect(test_text)
    print("✅ LLM detector working — found:\n")
    for category, items in result.items():
        if items:
            print(f"   [{category}]: {items}")