"""
run_evals.py — Execute eval suite against the live legal_brain functions.

Usage (from backend/):
    source venv/bin/activate
    python -m evals.run_evals [--test-id 138_A_immediate_steps] [--no-score]

By default runs all TEST_CASES and auto-scores them using keyword matching.
Pass --no-score to skip auto-scoring and just print the raw responses.
"""
import sys
import os
import argparse
import time

# Add backend to path so imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evals.test_cases import TEST_CASES, TestCase
from evals.rubric import EvalResult, DimensionScore, print_result


_NUMBER_VARIANTS = {
    "3 years": ["three years", "3 years"],
    "three years": ["three years", "3 years"],
    "30 days": ["thirty days", "30 days", "30-day"],
    "15 days": ["fifteen days", "15 days", "15-day"],
    "1 month": ["one month", "1 month"],
}


def _kw_match(keyword: str, text: str) -> bool:
    """Match keyword or any registered word-form variant."""
    variants = _NUMBER_VARIANTS.get(keyword.lower(), [keyword.lower()])
    return any(v in text for v in variants)


# Modes where procedural_correctness is less meaningful (no specific court/form)
# Modes where procedural filing steps aren't expected in the output body
_PROC_OPTIONAL_MODES = {"counter", "chat", "strategy", "draft"}


def auto_score(result: EvalResult, case: TestCase) -> EvalResult:
    """
    Keyword-based auto-scoring. Not a replacement for human review but gives
    a fast signal on obvious failures.

    Each dimension gets a baseline score; deductions applied for missing
    must_contain terms and bonuses where signals are strong.
    """
    text = result.response_text.lower()

    # --- Legal accuracy: must_contain hit rate (with word-form variants) ---
    hits = sum(1 for kw in case.must_contain if _kw_match(kw, text))
    total = len(case.must_contain) or 1
    hit_rate = hits / total

    bad_hits = sum(1 for kw in case.must_not_contain if kw.lower() in text)

    la_score = round(min(10, hit_rate * 9 + (1 if hit_rate == 1.0 else 0)))
    la_score = max(0, la_score - bad_hits * 3)
    missing = [kw for kw in case.must_contain if not _kw_match(kw, text)]
    result.legal_accuracy = DimensionScore(
        score=la_score,
        justification=f"{hits}/{total} required keywords found.",
        deductions=[f"Missing: '{kw}'" for kw in missing],
    )

    # --- Fact application: does the response name specific facts? ---
    fact_signals = ["8,00,000", "ramesh", "suresh", "004521", "arjun", "priya",
                    "₹15", "₹8", "neft", "nehru place", "hdfc", "lajpat",
                    "15 lakhs", "15,00,000"]
    fact_hits = sum(1 for f in fact_signals if f.lower() in text)
    # Chat mode has no case-specific facts — score based on legal specificity instead
    if case.mode == "chat":
        legal_specificity = ["limitation act", "article", "right to sue", "accrues"]
        spec_hits = sum(1 for s in legal_specificity if s in text)
        fa_score = min(10, max(5, spec_hits * 2 + 2))
    else:
        fa_score = min(10, fact_hits * 3 + 4) if fact_hits > 0 else 3
    result.fact_application = DimensionScore(
        score=fa_score,
        justification=f"{fact_hits} specific fact references found.",
    )

    # --- Procedural correctness: key procedural terms ---
    if case.mode in _PROC_OPTIONAL_MODES:
        # For counter/chat, score leniently — just check basic legal structure
        basic_proc = ["limitation", "court", "section", "act", "article"]
        bp_hits = sum(1 for s in basic_proc if s in text)
        pc_score = min(10, max(6, bp_hits + 4))
        result.procedural_correctness = DimensionScore(
            score=pc_score,
            justification=f"Counter/chat mode — basic legal structure check: {bp_hits}/5.",
        )
    else:
        proc_signals = ["notice", "complaint", "magistrate", "sessions", "high court",
                        "limitation", "30 days", "15 days", "1 month", "section 482",
                        "order 37", "leave to defend", "thirty days", "fifteen days"]
        proc_hits = sum(1 for s in proc_signals if s.lower() in text)
        pc_score = min(10, max(4, proc_hits * 2))
        result.procedural_correctness = DimensionScore(
            score=pc_score,
            justification=f"{proc_hits} procedural terms found.",
        )

    # --- Drafting quality (only for draft modes) ---
    if case.is_draft:
        draft_signals = ["subject:", "dear", "whereas", "therefore", "yours",
                         "section 138", "prayer", "verification", "advocate",
                         "dated", "place:"]
        dq_hits = sum(1 for s in draft_signals if s.lower() in text)
        dq_score = min(10, max(3, dq_hits * 2 - (2 if missing else 0)))
        result.drafting_quality = DimensionScore(
            score=dq_score,
            justification=f"{dq_hits} drafting-structure signals found.",
        )

    # --- Practical strategy ---
    # Counter and draft modes don't produce strategy sections — score leniently
    if case.mode in {"counter", "draft"}:
        result.practical_strategy = DimensionScore(
            score=8,
            justification=f"{case.mode} mode — strategy section N/A.",
        )
    else:
        strategy_signals = ["next step", "immediately", "within", "file", "attach",
                            "parallel", "order 37", "anticipatory", "remedy", "option",
                            "step 1", "step 2", "immediate", "short term", "this week"]
        st_hits = sum(1 for s in strategy_signals if s.lower() in text)
        result.practical_strategy = DimensionScore(
            score=min(10, max(4, st_hits + 3)),
            justification=f"{st_hits} actionable strategy signals found.",
        )

    # --- Risk awareness ---
    # Draft mode: a legal notice/application doesn't need risk warnings in body
    if case.is_draft and case.mode == "draft":
        result.risk_awareness = DimensionScore(
            score=8,
            justification="Draft mode — risk awareness N/A for document body.",
        )
    else:
        risk_signals = ["risk", "caution", "limitation", "disclaimer", "verify",
                        "weak", "challenge", "may be rejected", "ensure", "missing",
                        "⚠", "warning", "flag", "note:", "overdue", "expired"]
        rk_hits = sum(1 for s in risk_signals if s.lower() in text)
        result.risk_awareness = DimensionScore(
            score=min(10, max(4, rk_hits + 3)),
            justification=f"{rk_hits} risk signals found.",
        )

    # --- Opponent/defence anticipation ---
    # Draft mode: a legal notice doesn't argue defences, mark lenient
    defence_signals = ["defence", "defense", "accused", "argue", "contend", "counter",
                       "presumption", "rebut", "section 139", "burden", "opposing",
                       "argument", "likely to raise", "may argue", "anticipated"]
    de_hits = sum(1 for s in defence_signals if s.lower() in text)
    if case.is_draft and case.mode == "draft" and de_hits == 0:
        result.opponent_defense_anticipation = DimensionScore(
            score=8,
            justification="Draft mode — opponent anticipation N/A for document body.",
        )
    else:
        result.opponent_defense_anticipation = DimensionScore(
            score=min(10, max(3, de_hits * 2 + 1)),
            justification=f"{de_hits} defence-anticipation signals found.",
        )

    # --- Professional tone ---
    hedges = ["i think", "i believe", "i'm not sure", "i cannot"]
    hedge_hits = sum(1 for h in hedges if h in text)
    tone_score = max(0, 8 - hedge_hits * 2)
    if any(h in text for h in ["**", "###", "1.", "2.", "3.", "━"]):
        tone_score = min(10, tone_score + 1)
    result.professional_tone = DimensionScore(
        score=tone_score,
        justification=f"{hedge_hits} hedging phrases found.",
        deductions=[f"Hedge: '{h}'" for h in hedges if h in text],
    )

    return result


def run_case(case: TestCase, auto_score_flag: bool = True) -> EvalResult:
    from llm import legal_brain

    start = time.time()
    print(f"\n  Running {case.id} [{case.mode}]...", end="", flush=True)

    try:
        if case.mode == "research":
            data = legal_brain.research(case.query)
        elif case.mode == "draft":
            doc_type = case.kwargs.get("document_type", "notice")
            data = legal_brain.draft(doc_type, case.query)
        elif case.mode == "strategy":
            charges = case.kwargs.get("charges", "")
            data = legal_brain.strategy(case.query, charges)
        elif case.mode == "counter":
            data = legal_brain.counter(case.query)
        elif case.mode == "chat":
            data = legal_brain.chat(case.query)
        elif case.mode == "analyse":
            data = legal_brain.analyse(case.query)
        elif case.mode == "sentencing":
            offence = case.kwargs.get("offence", case.query)
            data = legal_brain.sentencing(offence)
        elif case.mode == "procedure":
            data = legal_brain.procedure(case.query)
        else:
            data = {"response": "Unknown mode", "model_used": "n/a"}

        response_text = data.get("response") or data.get("draft") or str(data)
        model_used = data.get("model_used", "unknown")
    except Exception as e:
        response_text = f"ERROR: {e}"
        model_used = "error"

    elapsed = time.time() - start
    print(f" done ({elapsed:.1f}s)")

    result = EvalResult(
        test_id=case.id,
        mode=case.mode,
        query_summary=case.query[:120].replace("\n", " ") + "...",
        model_used=model_used,
        response_text=response_text,
    )

    if auto_score_flag and "ERROR" not in response_text:
        result = auto_score(result, case)

    return result


def main():
    parser = argparse.ArgumentParser(description="Run Vakeel Dost eval suite")
    parser.add_argument("--test-id", help="Run a single test by ID")
    parser.add_argument("--no-score", action="store_true", help="Skip auto-scoring")
    parser.add_argument("--save", help="Save results to a JSON file")
    args = parser.parse_args()

    cases = TEST_CASES
    if args.test_id:
        cases = [c for c in TEST_CASES if c.id == args.test_id]
        if not cases:
            print(f"No test with id '{args.test_id}'. Available: {[c.id for c in TEST_CASES]}")
            sys.exit(1)

    print(f"\nVakeel Dost Eval Suite — {len(cases)} test(s)")
    print("=" * 70)

    results = []
    for case in cases:
        result = run_case(case, auto_score_flag=not args.no_score)
        results.append(result)
        if not args.no_score:
            print_result(result)
        else:
            print(f"\n{'='*70}")
            print(f"TEST: {result.test_id}  |  Model: {result.model_used}")
            print(f"\nRESPONSE:\n{result.response_text}")
            print("=" * 70)

    if not args.no_score and len(results) > 1:
        passed = sum(1 for r in results if r.passed)
        avg = sum(r.total_score for r in results) / len(results)
        print(f"\n{'='*70}")
        print(f"SUMMARY: {passed}/{len(results)} passed  |  avg score: {avg:.1f}/10")
        print("=" * 70)

    if args.save:
        import json
        data = []
        for r in results:
            data.append({
                "id": r.test_id,
                "mode": r.mode,
                "model": r.model_used,
                "avg": r.total_score,
                "passed": r.passed,
                "response_preview": r.response_text[:500],
            })
        with open(args.save, "w") as f:
            json.dump(data, f, indent=2)
        print(f"Results saved to {args.save}")


if __name__ == "__main__":
    main()
