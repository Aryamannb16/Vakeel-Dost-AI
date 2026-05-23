"""
procedural_engine.py — Pure Python procedural calculators.

No LLM calls. These are deterministic, reliable calculators for the
most common procedural timelines in Indian litigation.

Used by legal_brain.py to inject hard deadline facts before LLM generation.
"""
from datetime import date, timedelta
import re
from typing import Optional


# ---------------------------------------------------------------------------
# Section 138 NI Act — Cheque Bounce Timeline
# ---------------------------------------------------------------------------

def calculate_138_deadlines(dishonour_date: date) -> dict:
    """
    Calculate the mandatory Section 138 NI Act timeline from dishonour date.

    Section 138 proviso (a), (b), (c):
    - Notice must be sent within 30 days of receiving the dishonour memo
    - Drawer has 15 days from receipt of notice to make payment
    - If no payment, complaint must be filed within 1 month of cause of action

    Assumes notice served on Day 0 for payment window calculation.
    Complaint deadline = notice_deadline + 15 days (payment window) + 30 days (complaint window).
    """
    notice_deadline = dishonour_date + timedelta(days=30)
    # Payment window: 15 days after notice is deemed served (add ~5 days postal)
    # For safety, calculate from notice_deadline itself
    cause_of_action_start = notice_deadline + timedelta(days=15)
    complaint_deadline = cause_of_action_start + timedelta(days=30)

    today = date.today()
    notice_remaining = (notice_deadline - today).days
    complaint_remaining = (complaint_deadline - today).days

    return {
        "dishonour_date": dishonour_date.strftime("%d %B %Y"),
        "notice_deadline": notice_deadline.strftime("%d %B %Y"),
        "notice_deadline_raw": notice_deadline.isoformat(),
        "notice_days_remaining": notice_remaining,
        "notice_status": (
            "URGENT — deadline today" if notice_remaining == 0 else
            f"OVERDUE by {abs(notice_remaining)} days — notice period EXPIRED" if notice_remaining < 0 else
            f"{notice_remaining} days remaining"
        ),
        "payment_window_days": 15,
        "payment_window_note": "15 days from date drawer receives the notice",
        "cause_of_action_earliest": cause_of_action_start.strftime("%d %B %Y"),
        "complaint_deadline": complaint_deadline.strftime("%d %B %Y"),
        "complaint_deadline_raw": complaint_deadline.isoformat(),
        "complaint_days_remaining": complaint_remaining,
        "complaint_status": (
            f"OVERDUE by {abs(complaint_remaining)} days" if complaint_remaining < 0 else
            f"{complaint_remaining} days remaining"
        ),
        "is_notice_expired": notice_remaining < 0,
        "is_complaint_expired": complaint_remaining < 0,
        "warning": (
            "⚠ NOTICE PERIOD EXPIRED — remedies under Section 138 are foreclosed. "
            "Consider Order 37 CPC summary suit or civil recovery."
            if notice_remaining < 0 else
            "⚠ URGENT: Less than 7 days to send notice. Act immediately."
            if 0 <= notice_remaining <= 7 else
            None
        ),
    }


# ---------------------------------------------------------------------------
# Bail Timelines
# ---------------------------------------------------------------------------

def calculate_bail_timelines(arrest_date: date) -> dict:
    """
    Key bail-related deadlines from arrest date.

    - Must be produced before Magistrate within 24 hours (Article 22, Section 57 CrPC)
    - Section 167(2) default bail: 60 days for offences punishable with death/life/>=10y;
      90 days for other offences (if charge-sheet not filed)
    - First remand typically 15 days judicial, 24 hours police
    """
    produced_before_magistrate = arrest_date + timedelta(days=1)
    default_bail_60 = arrest_date + timedelta(days=60)   # serious offences
    default_bail_90 = arrest_date + timedelta(days=90)   # other offences
    today = date.today()

    return {
        "arrest_date": arrest_date.strftime("%d %B %Y"),
        "magistrate_production_deadline": produced_before_magistrate.strftime("%d %B %Y"),
        "default_bail_60_day": default_bail_60.strftime("%d %B %Y"),
        "default_bail_60_remaining": (default_bail_60 - today).days,
        "default_bail_90_day": default_bail_90.strftime("%d %B %Y"),
        "default_bail_90_remaining": (default_bail_90 - today).days,
        "section_167_2_note": (
            "Section 167(2) CrPC: If police fail to file charge-sheet within 60 days "
            "(death/life/≥10y) or 90 days (other), accused is entitled to default bail "
            "as of right — court MUST grant it on application."
        ),
    }


# ---------------------------------------------------------------------------
# Civil Limitation Periods (Limitation Act 1963)
# ---------------------------------------------------------------------------

_LIMITATION_MAP = {
    "money_suit":          (3,  "Article 113 — suit for money"),
    "money_written":       (3,  "Article 36 — suit on written contract"),
    "cheque_bounce":       (3,  "Article 18 — suit on dishonoured negotiable instrument"),
    "specific_performance":(3,  "Article 54 — specific performance of contract"),
    "possession_property": (12, "Article 65 — based on title (adverse possession)"),
    "recovery_possession": (12, "Article 64 — recovery of immovable property"),
    "tort_personal_injury":(3,  "Article 72 — personal injury"),
    "consumer_complaint":  (2,  "Section 69 Consumer Protection Act 2019"),
    "labour_dispute":      (3,  "Industrial Disputes Act — varies by state"),
    "cheque_138_complaint":(1/12, "Section 142 NI Act — 1 month from cause of action"),
}

def get_limitation_period(suit_type: str, accrual_date: Optional[date] = None) -> dict:
    """
    Return the limitation period for a given suit type.
    If accrual_date is given, also returns the final filing deadline.
    """
    entry = _LIMITATION_MAP.get(suit_type.lower().replace(" ", "_"))
    if not entry:
        return {
            "suit_type": suit_type,
            "years": None,
            "note": "Unknown suit type — verify manually under Limitation Act 1963",
        }

    years, authority = entry
    result = {
        "suit_type": suit_type,
        "years": years,
        "authority": authority,
        "note": f"Limitation period: {years} year(s) from date of accrual",
    }

    if accrual_date:
        if years < 1:
            days = int(years * 30)  # e.g. 1 month = 30 days
            deadline = accrual_date + timedelta(days=days)
        else:
            # Add years (approximate — use exact calendar logic)
            try:
                deadline = accrual_date.replace(year=accrual_date.year + int(years))
            except ValueError:
                deadline = accrual_date + timedelta(days=int(years * 365))
        today = date.today()
        remaining = (deadline - today).days
        result["accrual_date"] = accrual_date.strftime("%d %B %Y")
        result["filing_deadline"] = deadline.strftime("%d %B %Y")
        result["days_remaining"] = remaining
        result["status"] = (
            f"OVERDUE by {abs(remaining)} days" if remaining < 0 else
            f"{remaining} days remaining"
        )

    return result


# ---------------------------------------------------------------------------
# Date extraction from text
# ---------------------------------------------------------------------------

_DATE_PATTERNS = [
    # "12 March 2025", "12th March 2025"
    (r'\b(\d{1,2})(?:st|nd|rd|th)?\s+(January|February|March|April|May|June|July|'
     r'August|September|October|November|December)\s+(\d{4})\b',
     "%d %B %Y"),
    # "March 12, 2025"
    (r'\b(January|February|March|April|May|June|July|August|September|'
     r'October|November|December)\s+(\d{1,2}),?\s+(\d{4})\b',
     None),  # special handling
    # "12/03/2025" or "12-03-2025"
    (r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b', None),
]

_MONTH_MAP = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}

def extract_dates(text: str) -> list[date]:
    """
    Extract date objects from natural-language text.
    Returns a list of unique dates found, sorted ascending.
    """
    found = []
    text_lower = text.lower()

    # Pattern 1: "12 March 2025"
    pat1 = re.compile(
        r'\b(\d{1,2})(?:st|nd|rd|th)?\s+'
        r'(january|february|march|april|may|june|july|august|september|october|november|december)'
        r'\s+(\d{4})\b',
        re.IGNORECASE,
    )
    for m in pat1.finditer(text_lower):
        try:
            found.append(date(int(m.group(3)), _MONTH_MAP[m.group(2)], int(m.group(1))))
        except ValueError:
            pass

    # Pattern 2: "March 12, 2025"
    pat2 = re.compile(
        r'\b(january|february|march|april|may|june|july|august|september|october|november|december)'
        r'\s+(\d{1,2}),?\s+(\d{4})\b',
        re.IGNORECASE,
    )
    for m in pat2.finditer(text_lower):
        try:
            found.append(date(int(m.group(3)), _MONTH_MAP[m.group(1)], int(m.group(2))))
        except ValueError:
            pass

    # Deduplicate and sort
    return sorted(set(found))


def auto_detect_138_deadline(query: str) -> Optional[dict]:
    """
    If the query contains a dishonour date pattern, auto-calculate 138 deadlines.
    Returns None if no dishonour date detected.
    """
    dates = extract_dates(query)
    q_lower = query.lower()

    # Look for dishonour-related context near dates
    dishonour_keywords = [
        "dishonour", "bounce", "returned", "memo", "insufficient",
        "presented", "cheque was", "bank returned",
    ]
    has_138_context = any(kw in q_lower for kw in dishonour_keywords)

    if not has_138_context or not dates:
        return None

    # Use the most recent date as the likely dishonour date
    # (cheque date is usually earlier; dishonour date is later)
    dishonour_date = max(dates)
    return calculate_138_deadlines(dishonour_date)


def format_deadlines_for_prompt(deadlines: Optional[dict]) -> str:
    """
    Format procedural deadline data into a clear block for LLM injection.
    Returns empty string if deadlines is None.
    """
    if not deadlines:
        return ""

    lines = [
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "CALCULATED DEADLINES [procedural engine — reliable]",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"Dishonour date:         {deadlines.get('dishonour_date', 'Unknown')}",
        f"Notice deadline:        {deadlines.get('notice_deadline', 'Unknown')} "
        f"({deadlines.get('notice_status', '')})",
        f"Payment window:         {deadlines.get('payment_window_days', 15)} days from notice service",
        f"Complaint latest by:    {deadlines.get('complaint_deadline', 'Unknown')} "
        f"({deadlines.get('complaint_status', '')})",
    ]
    if deadlines.get("warning"):
        lines.append(f"\n{deadlines['warning']}")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    return "\n".join(lines)
