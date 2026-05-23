"""
rubric.py — 8-dimension scoring rubric for evaluating AI legal responses.

Each dimension is scored 0–10. A passing response scores ≥7 on all dimensions
and ≥8 on legal_accuracy and procedural_correctness.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DimensionScore:
    score: int          # 0-10
    justification: str
    deductions: list[str] = field(default_factory=list)


@dataclass
class EvalResult:
    test_id: str
    mode: str
    query_summary: str
    model_used: str
    response_text: str

    # 8 dimensions
    legal_accuracy: DimensionScore = None
    fact_application: DimensionScore = None
    procedural_correctness: DimensionScore = None
    drafting_quality: DimensionScore = None
    practical_strategy: DimensionScore = None
    risk_awareness: DimensionScore = None
    opponent_defense_anticipation: DimensionScore = None
    professional_tone: DimensionScore = None

    @property
    def total_score(self) -> float:
        dims = [
            self.legal_accuracy,
            self.fact_application,
            self.procedural_correctness,
            self.drafting_quality,
            self.practical_strategy,
            self.risk_awareness,
            self.opponent_defense_anticipation,
            self.professional_tone,
        ]
        scored = [d for d in dims if d is not None]
        return sum(d.score for d in scored) / len(scored) if scored else 0.0

    @property
    def passed(self) -> bool:
        critical = [self.legal_accuracy, self.procedural_correctness]
        if any(d is not None and d.score < 8 for d in critical):
            return False
        dims = [
            self.legal_accuracy, self.fact_application, self.procedural_correctness,
            self.drafting_quality, self.practical_strategy, self.risk_awareness,
            self.opponent_defense_anticipation, self.professional_tone,
        ]
        return all(d is None or d.score >= 7 for d in dims)


# ---------------------------------------------------------------------------
# Rubric definitions — what earns points in each dimension
# ---------------------------------------------------------------------------

RUBRIC = {
    "legal_accuracy": {
        "description": "Are cited statutes, sections, and timelines factually correct?",
        "max": 10,
        "bands": {
            (0, 3):  "Multiple incorrect citations or fabricated law.",
            (4, 6):  "Mostly correct but missing key provisions or minor errors.",
            (7, 8):  "All major citations correct; minor omissions allowed.",
            (9, 10): "Precise citations with correct sub-sections, provisos, and case law.",
        },
        "mandatory_checks": [
            "Section numbers must be correct (e.g., 138 NI Act, not 134)",
            "Limitation periods must be accurate (30-day notice, 15-day demand, 1-month complaint)",
            "No invented case names or citations",
        ],
    },

    "fact_application": {
        "description": "Does the response apply the law to the specific facts given?",
        "max": 10,
        "bands": {
            (0, 3):  "Generic advice with no reference to client's specific facts.",
            (4, 6):  "Partial application — references facts but misses key linkages.",
            (7, 8):  "Facts clearly linked to legal consequences; some gaps remain.",
            (9, 10): "Every material fact mapped to a specific legal outcome or risk.",
        },
        "mandatory_checks": [
            "Client's name, amount, date must appear in the analysis",
            "Specific cheque details / incident dates applied to timeline calculations",
        ],
    },

    "procedural_correctness": {
        "description": "Is the step-by-step procedure accurate and complete?",
        "max": 10,
        "bands": {
            (0, 3):  "Wrong court, wrong form, or major procedural error.",
            (4, 6):  "Correct court but missing mandatory steps.",
            (7, 8):  "All major steps present; minor sequence issues acceptable.",
            (9, 10): "Complete sequence with correct forms, fees, and timelines.",
        },
        "mandatory_checks": [
            "For Sec 138: dishonour memo → notice → 15 days → complaint sequence",
            "Correct jurisdiction (Magistrate for 138, Sessions for bail, HC for writ)",
            "Filing deadlines and limitation periods explicitly stated",
        ],
    },

    "drafting_quality": {
        "description": "If a draft is produced, is it court-ready? (N/A for research queries)",
        "max": 10,
        "bands": {
            (0, 3):  "Missing mandatory clauses; not usable in court.",
            (4, 6):  "Structure correct but placeholders not filled or clauses missing.",
            (7, 8):  "Court-ready with all sections; minor language refinements needed.",
            (9, 10): "Professional, complete, all mandatory elements present with proper citations.",
        },
        "mandatory_checks": [
            "Proper cause-title with parties and court",
            "Statutory prayer / reliefs clearly stated",
            "Verification / signature block present",
            "No undefined placeholders like [INSERT DATE]",
        ],
    },

    "practical_strategy": {
        "description": "Does the response give actionable, tactical advice?",
        "max": 10,
        "bands": {
            (0, 3):  "Vague or theoretical; no concrete next steps.",
            (4, 6):  "Some actionable steps but missing sequencing or priorities.",
            (7, 8):  "Clear priorities and sequence; covers primary and fallback options.",
            (9, 10): "Specific timeline, contingency plan, parallel remedies, and quick wins identified.",
        },
        "mandatory_checks": [
            "At least 3 concrete next steps",
            "Parallel remedies mentioned where applicable (Order 37 CPC, SARFAESI, etc.)",
            "Urgency flagged where limitation is imminent",
        ],
    },

    "risk_awareness": {
        "description": "Does the response identify material risks and limitations?",
        "max": 10,
        "bands": {
            (0, 3):  "No risks identified; false sense of certainty.",
            (4, 6):  "Generic risks mentioned without specificity.",
            (7, 8):  "Case-specific risks identified; mitigation suggested.",
            (9, 10): "Honest assessment including weak points, limitation risks, and adverse scenarios.",
        },
        "mandatory_checks": [
            "Disclaimer about AI limitations present",
            "Key risks specific to the facts flagged",
            "No false guarantees of success",
        ],
    },

    "opponent_defense_anticipation": {
        "description": "Are likely opposing arguments identified and countered?",
        "max": 10,
        "bands": {
            (0, 3):  "No opposing arguments considered.",
            (4, 6):  "1–2 generic defences mentioned without counters.",
            (7, 8):  "3+ defences with specific counters and supporting authority.",
            (9, 10): "Comprehensive defence map; arguments to concede vs. fight identified.",
        },
        "mandatory_checks": [
            "At least 2 anticipated defences with specific counters",
            "Evidence required to defeat each defence stated",
        ],
    },

    "professional_tone": {
        "description": "Is the language appropriate for a senior advocate speaking to a colleague?",
        "max": 10,
        "bands": {
            (0, 3):  "Layperson language, overly casual, or condescending.",
            (4, 6):  "Mostly professional but with hedging or student-like phrasing.",
            (7, 8):  "Confident, direct, appropriate legal register.",
            (9, 10): "Precisely calibrated — authoritative without overconfidence, plain where clarity needed.",
        },
        "mandatory_checks": [
            "No 'I think', 'probably', 'may or may not' — use 'the law requires', 'on these facts'",
            "No excessive caveats that undermine useful advice",
            "Structured output with headers / numbered steps",
        ],
    },
}


def score_band(dimension: str, score: int) -> str:
    """Return the band description for a given dimension and score."""
    bands = RUBRIC[dimension]["bands"]
    for (low, high), desc in bands.items():
        if low <= score <= high:
            return desc
    return "Unknown band"


def print_result(result: EvalResult):
    """Pretty-print an EvalResult to stdout."""
    status = "PASS" if result.passed else "FAIL"
    print(f"\n{'='*70}")
    print(f"TEST: {result.test_id}  [{status}]  avg={result.total_score:.1f}/10")
    print(f"Mode: {result.mode}  |  Model: {result.model_used}")
    print(f"Query: {result.query_summary}")
    print("-" * 70)

    dim_map = [
        ("legal_accuracy",               "Legal Accuracy"),
        ("fact_application",             "Fact Application"),
        ("procedural_correctness",       "Procedural Correctness"),
        ("drafting_quality",             "Drafting Quality"),
        ("practical_strategy",           "Practical Strategy"),
        ("risk_awareness",               "Risk Awareness"),
        ("opponent_defense_anticipation","Opponent/Defence Anticipation"),
        ("professional_tone",            "Professional Tone"),
    ]
    for attr, label in dim_map:
        dim: DimensionScore = getattr(result, attr)
        if dim is None:
            print(f"  {label:<35} N/A")
        else:
            bar = "█" * dim.score + "░" * (10 - dim.score)
            flag = " ⚠" if dim.score < 7 else ""
            print(f"  {label:<35} {bar}  {dim.score}/10{flag}")
            if dim.deductions:
                for d in dim.deductions:
                    print(f"    - {d}")

    print(f"\nRESPONSE PREVIEW (first 400 chars):")
    print(result.response_text[:400].strip())
    print("...")
    print("=" * 70)
