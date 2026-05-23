"""
reasoning_profiles.py — Per-mode reasoning frameworks for Vakeel Dost AI.

Each mode forces the LLM to think through a specific set of dimensions
BEFORE generating the final output. The internal analysis block is stripped
from the user-facing response but used to ground the answer.

Architecture:
    User Query → Reasoning Profile Prompt → LLM
    LLM outputs: <LITIGATION_ANALYSIS>{json}</LITIGATION_ANALYSIS> + final answer
    Backend parses out the analysis, stores it, shows only the final answer

This is how we go from one-shot generation to structured reasoning.
"""

# ---------------------------------------------------------------------------
# Hidden litigation analysis template — injected into EVERY prompt
# ---------------------------------------------------------------------------

LITIGATION_ANALYSIS_INSTRUCTION = """
MANDATORY FIRST STEP — internal analysis (hidden from user output):
<LITIGATION_ANALYSIS>
{"key_facts":[],"legal_issues":[],"deadlines":[],"required_documents":[],"opponent_arguments":[],"counter_arguments":[],"recommended_actions":[]}
</LITIGATION_ANALYSIS>
Fill every field with facts from THIS query. After </LITIGATION_ANALYSIS> write the final user-facing answer.
"""

# ---------------------------------------------------------------------------
# Per-mode reasoning profiles — concise thinking frameworks
# ---------------------------------------------------------------------------

REASONING_PROFILES = {

    "research": (
        "RESEARCH MODE: Think → (1) material facts + client position "
        "(2) exact statute+section + ingredients to prove "
        "(3) law applied to these specific facts "
        "(4) limitation deadlines — any imminent? "
        "(5) evidence chain + weakest link "
        "(6) strongest opposing argument + how to counter "
        "(7) tactical sequence + parallel remedies."
    ),

    "draft": (
        "DRAFT MODE: Before drafting → (1) parties + cause of action "
        "(2) material facts sequence with dates/amounts "
        "(3) statutory basis — are all ingredients satisfied? "
        "(4) demand/prayer — exact quantum "
        "(5) consequences if ignored + civil remedy reservation "
        "(6) mandatory clauses + verification block."
    ),

    "strategy": (
        "STRATEGY MODE: Think → (1) client exposure + worst/best case "
        "(2) prosecution's strongest evidence chain + weakest point "
        "(3) primary defence + fallback positions "
        "(4) procedural levers: 482/quashing/bail/stay "
        "(5) evidence to protect + evidence to obtain "
        "(6) settlement leverage + BATNA."
    ),

    "counter": (
        "COUNTER MODE: For each argument → (1) flaw: factual or legal? "
        "(2) statute/precedent that defeats it "
        "(3) presumption in our favour "
        "(4) evidence needed to prove the counter "
        "(5) cross-exam question that destroys it "
        "(6) concede or fight? — conceding weak points builds credibility."
    ),

    "analyse": (
        "ANALYSE MODE: Extract → (1) ratio decidendi: binding holding + essential facts "
        "(2) obiter: persuasive but not binding "
        "(3) rule of law in one sentence "
        "(4) cases overruled or distinguished "
        "(5) how to USE this judgment + how to DISTINGUISH it when cited against you."
    ),

    "sentencing": (
        "SENTENCING MODE: Research → (1) statutory max + mandatory minimum "
        "(2) actual sentencing range in comparable cases "
        "(3) mitigating factors: first offender, age, restitution, cooperation "
        "(4) aggravating factors: premeditation, position of trust, recidivism "
        "(5) probation/suspended sentence availability."
    ),

    "procedure": (
        "PROCEDURE MODE: Map → (1) correct court + pecuniary/territorial jurisdiction "
        "(2) exact form + court fees + registry counter "
        "(3) limitation check + condonation if needed "
        "(4) documents required + attestation/notarisation "
        "(5) procedural traps courts commonly reject on."
    ),

    "chat": (
        "CHAT MODE: (1) what is actually being asked — procedural, substantive, or strategic? "
        "(2) answer as a senior colleague in chambers — direct, practical, no textbook "
        "(3) add caveat only if acting on this answer without more facts could cause harm."
    ),
}


def get_reasoning_profile(mode: str) -> str:
    """Return the reasoning profile prompt for a given mode."""
    return REASONING_PROFILES.get(mode, REASONING_PROFILES["research"])


def build_two_pass_prompt(mode: str, raw_prompt: str) -> str:
    """
    Combine the reasoning profile + litigation analysis instruction + the actual prompt.

    The litigation analysis instruction goes at the END (closest to the model's first token)
    so it's the freshest instruction when generation begins.
    """
    profile = get_reasoning_profile(mode)
    return (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "YOUR TASK:\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        + raw_prompt.strip()
        + "\n\n"
        + "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "REASONING INSTRUCTION (" + mode.upper() + " MODE):\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        + profile.strip()
        + "\n\n"
        + LITIGATION_ANALYSIS_INSTRUCTION.strip()
        + "\n\nBegin your response with the <LITIGATION_ANALYSIS> block now:"
    )


def extract_litigation_analysis(response: str) -> tuple[str, dict | None]:
    """
    Parse the <LITIGATION_ANALYSIS> block out of the LLM response.

    Returns:
        (clean_response, analysis_dict)
        clean_response: the user-facing answer (everything after the closing tag)
        analysis_dict: parsed JSON from the internal block, or None if not found
    """
    import re
    import json

    pattern = re.compile(
        r'<LITIGATION_ANALYSIS>\s*(.*?)\s*</LITIGATION_ANALYSIS>',
        re.DOTALL | re.IGNORECASE,
    )
    match = pattern.search(response)

    if not match:
        return response.strip(), None

    raw_json = match.group(1).strip()
    analysis = None
    try:
        analysis = json.loads(raw_json)
    except json.JSONDecodeError:
        # Attempt to extract partial data with regex if JSON is malformed
        analysis = {"raw": raw_json}

    # Everything after the closing tag is the user-facing answer
    after_tag = response[match.end():].strip()

    # If nothing after tag, fall back to everything before the opening tag
    if not after_tag:
        after_tag = response[:match.start()].strip()

    return after_tag, analysis
