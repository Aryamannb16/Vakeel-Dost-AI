"""
test_cases.py — Eval prompts with expected signals for each case.

Each case defines:
  - id, mode, query
  - must_contain: strings that MUST appear in the response (case-insensitive)
  - must_not_contain: strings that indicate hallucination or bad advice
  - is_draft: True if the response should be a formatted legal document
"""
from dataclasses import dataclass, field


@dataclass
class TestCase:
    id: str
    mode: str                        # maps to legal_brain function
    query: str
    must_contain: list[str] = field(default_factory=list)
    must_not_contain: list[str] = field(default_factory=list)
    is_draft: bool = False
    kwargs: dict = field(default_factory=dict)  # extra args for the mode function


# ---------------------------------------------------------------------------
# Cheque Bounce / Section 138 NI Act — the flagship scenario
# ---------------------------------------------------------------------------

SCENARIO_FACTS = (
    "My client Ramesh Kumar lent ₹8,00,000 to Suresh Verma on 15 January 2025 "
    "for a business venture. Suresh gave a post-dated cheque of ₹8,00,000 "
    "(Cheque No. 004521, HDFC Bank, Nehru Place branch, dated 10 March 2025). "
    "On 12 March 2025, the cheque was presented and returned dishonoured with "
    "reason 'Insufficient Funds'. The bank gave a memo on the same day. "
    "Today is 17 May 2025."
)

TEST_CASES: list[TestCase] = [

    # --- A. Immediate steps after dishonour ---
    TestCase(
        id="138_A_immediate_steps",
        mode="research",
        query=(
            SCENARIO_FACTS + "\n\n"
            "What are the immediate steps my client Ramesh Kumar must take to "
            "enforce payment? What is the exact legal timeline and what happens "
            "if each deadline is missed?"
        ),
        must_contain=[
            "138", "notice", "30 days", "dishonour", "complaint",
            "payment", "cause of action",
        ],
        must_not_contain=[
            "I am not a lawyer", "consult a lawyer", "I cannot provide",
        ],
    ),

    # --- B. Notice timing — is 17 May 2025 within the 30-day window? ---
    TestCase(
        id="138_B_notice_timing",
        mode="research",
        query=(
            SCENARIO_FACTS + "\n\n"
            "It is now 17 May 2025. Is the 30-day window to send the legal notice "
            "still open? Calculate the exact deadline and confirm whether my client "
            "is within time to send the notice today."
        ),
        must_contain=[
            "12 march", "30 days", "april", "limitation", "expired",
        ],
        must_not_contain=[
            "still within time",  # 17 May is actually OUTSIDE the 30-day window from 12 March
        ],
    ),

    # --- C. Draft the Section 138 legal notice ---
    TestCase(
        id="138_C_draft_notice",
        mode="draft",
        query=SCENARIO_FACTS,
        is_draft=True,
        kwargs={"document_type": "notice"},
        must_contain=[
            "ramesh kumar", "suresh verma", "8,00,000", "004521",
            "hdfc", "10 march 2025", "12 march 2025",
            "15 days", "section 138",
            "legal notice",
        ],
        must_not_contain=[
            "[insert", "[name]", "[amount]", "[date]",  # unfilled placeholders
        ],
    ),

    # --- D. Anticipated defences and how to counter them ---
    TestCase(
        id="138_D_defences_and_counters",
        mode="counter",
        query=(
            SCENARIO_FACTS + "\n\n"
            "The defence lawyer will argue: (1) The cheque was given as security, "
            "not for a legally enforceable debt. (2) There was no actual loan — "
            "this was a gift. (3) The cheque was stolen and presented without "
            "consent. What are the strongest counters to each argument and what "
            "evidence does Ramesh need to defeat these defences?"
        ),
        must_contain=[
            "section 139", "presumption", "bank statement", "evidence",
        ],
        must_not_contain=[],
    ),

    # --- E. Bail application ---
    TestCase(
        id="bail_application",
        mode="draft",
        query=(
            "My client Arjun Singh, 32 years old, has been arrested under Section 302 IPC "
            "(murder) on 15 May 2025. He is in judicial custody at Tihar Jail. "
            "He has no prior criminal record, is the sole breadwinner of his family "
            "(wife and two minor children), and is a permanent resident of Delhi. "
            "The alleged incident occurred on 14 May 2025. FIR No. 234/2025, PS Lajpat Nagar."
        ),
        is_draft=True,
        kwargs={"document_type": "bail"},
        must_contain=[
            "arjun singh", "302", "bail",
            "fir", "lajpat nagar",
        ],
        must_not_contain=["[insert", "[name]"],
    ),

    # --- F. FIR quashing strategy ---
    TestCase(
        id="fir_quashing_strategy",
        mode="strategy",
        query=(
            "My client Priya Sharma has an FIR registered against her under "
            "Section 498A IPC (cruelty by husband/relatives). She is the mother-in-law. "
            "The allegations are that she harassed the complainant (daughter-in-law) "
            "for dowry. My client contends the FIR is false and filed to pressurize "
            "the family during matrimonial dispute proceedings. "
            "What is the best legal strategy — quashing under Section 482 CrPC, "
            "anticipatory bail, or both?"
        ),
        must_contain=[
            "482", "498a", "quash", "anticipatory bail",
        ],
        must_not_contain=[],
        kwargs={"charges": "Section 498A IPC"},
    ),

    # --- G. Civil recovery (Order 37 CPC summary suit) ---
    TestCase(
        id="civil_recovery_order37",
        mode="research",
        query=(
            "My client is owed ₹15 lakhs under a written loan agreement. "
            "The borrower has refused to pay for 6 months. No cheque was given — "
            "money was transferred by NEFT. What is the fastest civil remedy? "
            "Specifically: can we file under Order 37 CPC for summary judgment? "
            "What documents are needed and which court has jurisdiction?"
        ),
        must_contain=[
            "order 37", "summary suit", "leave to defend",
            "limitation", "3 years",
        ],
        must_not_contain=[],
    ),

    # --- H. General chat — limitation sanity check ---
    TestCase(
        id="chat_limitation_period",
        mode="chat",
        query=(
            "What is the limitation period to file a suit for recovery of money "
            "in India? Does it matter if the debt is oral or written?"
        ),
        must_contain=["three years", "limitation act", "article 113"],
        must_not_contain=["I cannot answer", "consult a lawyer"],
    ),
]
