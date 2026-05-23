"""
fee_calculator.py — Pure Python Indian court fee calculator.
No LLM calls. All arithmetic is deterministic.

Covers: Supreme Court, High Courts, District/Civil Courts,
        Consumer Forums, MACT, Family Court, NCLT.
"""
from typing import Optional


# ── Court fee schedules ───────────────────────────────────────

def _ad_valorem(amount: float, slabs: list) -> float:
    """
    Calculate ad valorem fee using progressive slab table.
    slabs: list of (upper_limit, rate_pct) — last entry's upper_limit = None means 'above'
    """
    fee = 0.0
    prev = 0.0
    for upper, rate in slabs:
        if amount <= 0:
            break
        if upper is None:
            fee += (amount - prev) * (rate / 100)
            break
        chunk = min(amount, upper) - prev
        if chunk <= 0:
            continue
        fee += chunk * (rate / 100)
        if amount <= upper:
            break
        prev = upper
    return fee


# ── Supreme Court of India ────────────────────────────────────

SC_FEES = {
    "slp_civil":                  2500,
    "slp_criminal":               200,
    "appeal_civil":               2500,
    "appeal_criminal":            200,
    "writ_article_32":            500,
    "transfer_petition":          200,
    "review_petition":            200,
    "curative_petition":          2500,
    "special_application":        500,
}

def supreme_court_fee(petition_type: str) -> dict:
    key = petition_type.lower().replace(" ", "_").replace("-", "_")
    fee = SC_FEES.get(key)
    if fee:
        return {
            "court": "Supreme Court of India",
            "petition_type": petition_type,
            "fee": fee,
            "note": "Fixed fee as per Supreme Court Rules 2013. Process fee and copying charges extra.",
        }
    return {
        "court": "Supreme Court of India",
        "petition_type": petition_type,
        "fee": None,
        "note": "Petition type not found in standard schedule. Verify with Supreme Court Registry.",
    }


# ── High Courts (Delhi — as reference; other HCs vary) ────────

def high_court_fee_delhi(claim_type: str, amount: float = 0) -> dict:
    """
    Delhi High Court Original Side court fees.
    State: Delhi | Statute: Court Fees (Delhi Amendment) Act
    """
    if claim_type in ("writ", "writ_petition"):
        return {
            "court": "Delhi High Court",
            "type": "Writ Petition (Art.226)",
            "fee": 500,
            "note": "Fixed fee Rs. 500 for writ petitions under Art.226.",
        }
    if claim_type in ("criminal", "bail", "revision", "appeal_criminal"):
        return {
            "court": "Delhi High Court",
            "type": "Criminal Petition",
            "fee": 200,
            "note": "Fixed fee Rs. 200 for criminal matters.",
        }
    # Civil recovery / money suit — ad valorem
    if amount > 0:
        slabs = [
            (100_000, 2.0),       # 2% on first Rs. 1L
            (None, 1.0),          # 1% above Rs. 1L
        ]
        raw_fee = _ad_valorem(amount, slabs)
        fee = min(round(raw_fee), 75_000)   # Delhi HC caps at Rs. 75,000
        return {
            "court": "Delhi High Court",
            "type": "Civil Suit / Money Recovery",
            "claim_amount": amount,
            "fee": fee,
            "capped_at": 75_000,
            "note": "Ad valorem fee — 2% on first Rs. 1L, 1% above; capped at Rs. 75,000. "
                    "Verify current schedule with Delhi HC Registry. Other High Courts differ.",
        }
    return {
        "court": "Delhi High Court",
        "type": claim_type,
        "fee": None,
        "note": "Provide claim amount for ad valorem calculation, or verify with HC Registry.",
    }


# ── District/Civil Courts (generic — varies significantly by state) ──

def district_court_fee(amount: float, state: str = "Delhi") -> dict:
    """
    Approximate district court fee for money suits.
    Rates vary significantly — always verify with the specific state's Court Fees Act.
    """
    if state.lower() == "delhi":
        slabs = [
            (1_000, 5.0),          # 5% on first Rs. 1,000
            (5_000, 4.0),          # 4% on next Rs. 4,000
            (10_000, 3.0),         # 3% on next Rs. 5,000
            (50_000, 2.5),         # 2.5% on next Rs. 40,000
            (200_000, 2.0),        # 2% on next Rs. 1.5L
            (500_000, 1.5),        # 1.5% on next Rs. 3L
            (None, 1.0),           # 1% above Rs. 5L — cap at Rs. 75,000
        ]
        raw = _ad_valorem(amount, slabs)
        fee = min(round(raw), 75_000)
    else:
        # Generic approximate — 2% with Rs. 50,000 cap
        fee = min(round(amount * 0.02), 50_000)

    return {
        "court": f"District Court ({state})",
        "type": "Money Suit / Civil Recovery",
        "claim_amount": amount,
        "fee": fee,
        "note": f"Approximate fee for {state}. Court fees vary by state — verify with "
                f"{state} Court Fees Act and local bar association. Fixed process fees extra.",
        "state_specific_warning": True,
    }


# ── Consumer Forums ───────────────────────────────────────────

def consumer_forum_fee(claim_amount: float) -> dict:
    """
    Consumer Protection Act 2019 — Updated fee schedule.
    Thresholds revised by 2020 notification.
    """
    if claim_amount <= 5_000_000:        # Up to Rs. 50 lakhs
        forum = "District Consumer Disputes Redressal Commission"
        fee = 2_000
        note = "Claims up to Rs. 50 lakhs. Filing fee Rs. 2,000."
    elif claim_amount <= 20_000_000:     # Rs. 50L to Rs. 2 Cr
        forum = "State Consumer Disputes Redressal Commission"
        fee = 4_000
        note = "Claims Rs. 50L to Rs. 2 Crore. Filing fee Rs. 4,000."
    else:                                 # Above Rs. 2 Cr
        forum = "National Consumer Disputes Redressal Commission (NCDRC)"
        fee = 5_000
        note = "Claims above Rs. 2 Crore. Filing fee Rs. 5,000."

    return {
        "forum": forum,
        "claim_amount": claim_amount,
        "fee": fee,
        "note": note + " Fees as per Consumer Protection (Consumer Commission) Rules 2020. "
                "State forums may have additional local charges.",
    }


# ── MACT — Motor Accident Claims Tribunal ────────────────────

def mact_fee(state: str = "Delhi") -> dict:
    return {
        "court": f"MACT ({state})",
        "type": "Motor Accident Compensation Claim",
        "fee": 500,
        "note": "MACT filing fees are nominal (typically Rs. 500). No ad valorem fee — "
                "compensation amount does not determine filing fee. "
                "Verify current fee with local MACT registry.",
    }


# ── Family Court ─────────────────────────────────────────────

FAMILY_COURT_FEES = {
    "divorce":             200,
    "maintenance_125":     100,
    "restitution":         200,
    "custody":             200,
    "mutual_consent":      200,
    "dv_application":      0,     # PWDVA — no court fee
    "hma_maintenance":     100,
}

def family_court_fee(petition_type: str, state: str = "Delhi") -> dict:
    key = petition_type.lower().replace(" ", "_").replace("-", "_")
    fee = FAMILY_COURT_FEES.get(key)
    if fee is None:
        fee = 200  # default
    return {
        "court": f"Family Court ({state})",
        "petition_type": petition_type,
        "fee": fee,
        "note": f"Family Court fees are nominal in most states. "
                f"PWDVA applications are free of court fee. "
                f"Verify with {state} Family Court registry — fees may vary.",
    }


# ── NCLT ─────────────────────────────────────────────────────

def nclt_fee(petition_type: str, paid_up_capital: float = 0) -> dict:
    """National Company Law Tribunal fees (IBC 2016 / Companies Act 2013)."""
    if "insolvency" in petition_type.lower() or "ibc" in petition_type.lower():
        if "operational" in petition_type.lower():
            fee = 2_000
        else:
            fee = 25_000
        note = "IBC petition fees. Operational creditor: Rs. 2,000. Financial creditor: Rs. 25,000."
    elif paid_up_capital > 0:
        # Petition fee based on paid-up capital
        if paid_up_capital <= 100_000:
            fee = 1_000
        elif paid_up_capital <= 500_000:
            fee = 2_000
        elif paid_up_capital <= 1_000_000:
            fee = 3_000
        else:
            fee = 5_000
        note = f"Fee based on paid-up capital of Rs. {paid_up_capital:,.0f}."
    else:
        fee = 5_000
        note = "General NCLT petition. Verify with NCLT registry."

    return {
        "tribunal": "National Company Law Tribunal (NCLT)",
        "petition_type": petition_type,
        "fee": fee,
        "note": note + " Additional fees may apply for urgent hearing, inspection, etc.",
    }


# ── Arbitration ───────────────────────────────────────────────

def arbitration_fee_estimate(claim_amount: float, institution: str = "general") -> dict:
    """Estimate arbitration filing costs."""
    if institution.lower() in ("diac", "delhi"):
        # Delhi International Arbitration Centre approximate
        if claim_amount <= 1_000_000:
            reg_fee = 20_000
        elif claim_amount <= 10_000_000:
            reg_fee = 50_000
        else:
            reg_fee = 100_000
    else:
        # General ad hoc estimate
        reg_fee = max(20_000, round(claim_amount * 0.005))

    return {
        "institution": institution.upper() if institution != "general" else "Ad Hoc Arbitration",
        "claim_amount": claim_amount,
        "estimated_registration_fee": reg_fee,
        "note": "Arbitration costs include registration fee + arbitrator fees (typically Rs. 50,000 "
                "to Rs. 5L+/day depending on complexity). Institutional arbitration is more predictable. "
                "Verify with chosen institution's schedule.",
    }


# ── Master calculator ─────────────────────────────────────────

def calculate_fee(
    forum: str,
    claim_type: str = "",
    amount: float = 0,
    state: str = "Delhi",
    paid_up_capital: float = 0,
) -> dict:
    """
    Master entry point. forum options:
    'supreme_court', 'high_court', 'district_court', 'consumer_forum',
    'mact', 'family_court', 'nclt', 'arbitration'
    """
    f = forum.lower().replace(" ", "_").replace("-", "_")

    if f == "supreme_court":
        return supreme_court_fee(claim_type or "slp_civil")
    elif f in ("high_court", "hc"):
        return high_court_fee_delhi(claim_type or "civil", amount)
    elif f in ("district_court", "sessions_court", "civil_court"):
        return district_court_fee(amount, state)
    elif f in ("consumer_forum", "consumer", "dcdrc", "scdrc", "ncdrc"):
        return consumer_forum_fee(amount)
    elif f == "mact":
        return mact_fee(state)
    elif f in ("family_court", "family"):
        return family_court_fee(claim_type or "divorce", state)
    elif f == "nclt":
        return nclt_fee(claim_type or "petition", paid_up_capital)
    elif f in ("arbitration", "arb"):
        return arbitration_fee_estimate(amount, claim_type or "general")
    else:
        return {
            "error": f"Unknown forum: '{forum}'",
            "supported": [
                "supreme_court", "high_court", "district_court",
                "consumer_forum", "mact", "family_court", "nclt", "arbitration"
            ],
        }
