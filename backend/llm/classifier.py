"""
classifier.py — Fast query classifier for Vakeel Dost AI.

Uses llama-3.1-8b-instant (same cheap model as PII detection) to parse
a user's natural-language query into:
  - mode:          which legal_brain function to call
  - document_type: if mode == "draft", which template to use
  - practice_area: one of the 10 primary practice areas
  - confidence:    high | medium | low
  - routing_note:  one-line explanation of the routing decision

Fallback: if the LLM fails or returns unparseable JSON, rule-based
keyword matching is used.
"""
import json
import re
from config import get_settings
from groq import Groq

settings = get_settings()
_groq = Groq(api_key=settings.GROQ_API_KEY)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MODES = {
    "research":          "Legal research, case law lookup, statutory interpretation",
    "draft":             "Drafting a legal document, notice, application, or petition",
    "strategy":          "Case strategy, defence planning, prosecution analysis",
    "counter":           "Countering / rebutting specific arguments or pleadings",
    "analyse":           "Analysing a judgment, order, or legal document",
    "sentencing":        "Sentencing research, bail quantum, mitigating factors",
    "procedure":         "Step-by-step procedural guidance for filing or appearing",
    "chat":              "General legal question, clarification, or follow-up",
}

DOCUMENT_TYPES = {
    "bail":               "Bail application (regular, Section 437/439 CrPC)",
    "anticipatory_bail":  "Anticipatory bail application (Section 438 CrPC)",
    "notice":             "Legal notice (Section 138 NI Act, demand notice, etc.)",
    "written_statement":  "Written statement / reply in civil suit",
    "writ":               "Writ petition (HC / SC)",
    "affidavit":          "Affidavit",
    "notice_reply":       "Reply to a legal notice received",
    "vakalatnama":        "Vakalatnama (power of attorney to advocate)",
}

PRACTICE_AREAS = [
    "cheque_bounce",    # Section 138 NI Act
    "bail",             # Bail, anticipatory bail, remand
    "fir_quashing",     # Section 482 CrPC, quashing FIR/complaint
    "civil_recovery",   # Money suits, Order 37, execution
    "divorce",          # Matrimonial disputes, maintenance, custody
    "consumer",         # Consumer Protection Act, NCDRC
    "employment",       # Labour disputes, termination, PF/ESI
    "property",         # Title disputes, partition, injunction
    "contract",         # Contract review, breach, damages
    "company",          # Company law, ROC, NCLT compliance
    "criminal_general", # Other criminal matters not covered above
    "general",          # Doesn't fit a specific area
]

_CLASSIFICATION_PROMPT = """You are a legal query classifier for an Indian law AI assistant.

Analyse the user's query and return ONLY a JSON object (no markdown, no explanation).

JSON schema:
{{
  "mode": one of {modes},
  "document_type": one of {doc_types} or null (only set if mode == "draft"),
  "practice_area": one of {areas},
  "confidence": "high" | "medium" | "low",
  "routing_note": "one-line explanation in 10 words or less"
}}

Rules:
- mode = "draft" only when the user explicitly asks to DRAFT / WRITE / PREPARE a document
- mode = "strategy" when user asks about case planning, defence, or how to fight a matter
- mode = "counter" when user wants to rebut specific arguments
- mode = "analyse" when user pastes a judgment or asks to analyse a document
- mode = "procedure" when user asks HOW TO FILE or WHAT IS THE PROCESS
- mode = "research" for everything else that requires legal knowledge
- mode = "chat" ONLY for simple follow-up questions or greetings
- If the query mentions Section 138, cheque, dishonour, NI Act → practice_area = "cheque_bounce"
- If the query mentions bail, arrest, remand, custody → practice_area = "bail"
- If the query mentions quash, 482, FIR cancel → practice_area = "fir_quashing"
- If the query mentions 498A, divorce, maintenance, custody → practice_area = "divorce"

User query:
{query}"""


# ---------------------------------------------------------------------------
# Keyword fallback — used if LLM classification fails
# ---------------------------------------------------------------------------

_KW_MODE = [
    (["draft", "write", "prepare", "draw up", "compose"],              "draft"),
    (["strategy", "how to fight", "defence plan", "approach"],         "strategy"),
    (["counter", "rebut", "reply to", "respond to argument"],          "counter"),
    (["analyse", "analyze", "judgment", "order passed"],               "analyse"),
    (["procedure", "how to file", "process", "steps to", "step by"],   "procedure"),
    (["sentencing", "quantum", "sentence", "how many years"],          "sentencing"),
    (["hello", "hi ", "thanks", "what is your", "can you"],            "chat"),
]

_KW_PRACTICE = [
    (["138", "cheque", "dishonour", "ni act", "negotiable"],           "cheque_bounce"),
    (["bail", "arrest", "remand", "custody", "detained"],              "bail"),
    (["482", "quash", "fir cancel", "fir quash"],                      "fir_quashing"),
    (["498a", "divorce", "maintenance", "custody", "matrimon"],        "divorce"),
    (["consumer", "deficiency", "ncdrc", "district forum"],            "consumer"),
    (["labour", "employment", "termination", "workman", "pf ", "esic"],"employment"),
    (["property", "title", "possession", "partition", "injunction"],   "property"),
    (["contract", "agreement", "breach", "damages", "nda"],            "contract"),
    (["company", "nclt", "roc", "mca", "shareholders"],                "company"),
    (["order 37", "recovery", "money suit", "civil recovery"],         "civil_recovery"),
]

_KW_DOCTYPE = [
    (["bail application"],                      "bail"),
    (["anticipatory bail"],                     "anticipatory_bail"),
    (["legal notice", "notice under 138"],      "notice"),
    (["written statement"],                     "written_statement"),
    (["writ petition", "writ of"],              "writ"),
    (["affidavit"],                             "affidavit"),
    (["reply to notice", "reply to legal"],     "notice_reply"),
    (["vakalatnama"],                           "vakalatnama"),
]


def _keyword_classify(query: str) -> dict:
    q = query.lower()

    mode = "research"
    for keywords, m in _KW_MODE:
        if any(kw in q for kw in keywords):
            mode = m
            break

    practice_area = "general"
    for keywords, pa in _KW_PRACTICE:
        if any(kw in q for kw in keywords):
            practice_area = pa
            break

    document_type = None
    if mode == "draft":
        for keywords, dt in _KW_DOCTYPE:
            if any(kw in q for kw in keywords):
                document_type = dt
                break
        if document_type is None:
            document_type = "notice" if practice_area == "cheque_bounce" else "bail"

    return {
        "mode": mode,
        "document_type": document_type,
        "practice_area": practice_area,
        "confidence": "low",
        "routing_note": "keyword fallback",
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def classify(query: str) -> dict:
    """
    Classify a query and return routing metadata.

    Returns:
        {
            "mode":          str,
            "document_type": str | None,
            "practice_area": str,
            "confidence":    "high" | "medium" | "low",
            "routing_note":  str,
        }
    """
    prompt = _CLASSIFICATION_PROMPT.format(
        modes=list(MODES.keys()),
        doc_types=list(DOCUMENT_TYPES.keys()),
        areas=PRACTICE_AREAS,
        query=query[:1500],   # cap to avoid wasting tokens on huge pastes
    )

    try:
        resp = _groq.chat.completions.create(
            model=settings.GROQ_PII_MODEL,   # fast cheap model
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=200,
        )
        raw = resp.choices[0].message.content.strip()

        # Strip any accidental markdown fences
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        result = json.loads(raw)

        # Validate mode
        if result.get("mode") not in MODES:
            result["mode"] = "research"
        # Validate document_type
        if result.get("mode") != "draft":
            result["document_type"] = None
        elif result.get("document_type") not in DOCUMENT_TYPES:
            result["document_type"] = None
        # Validate practice_area
        if result.get("practice_area") not in PRACTICE_AREAS:
            result["practice_area"] = "general"

        return result

    except Exception as e:
        print(f"   Classifier LLM failed ({e}), using keyword fallback")
        return _keyword_classify(query)
