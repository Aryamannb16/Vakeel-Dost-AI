"""
legal_brain.py — Core AI intelligence engine, Vakeel Dost AI.

8 modes, each with prompts designed to produce practicing-advocate-grade output.
All prompts use the lawyer_grade.py layer (system prompt, prefix, guardrails).

Architecture (two-pass reasoning):
    1. Per-mode reasoning profile injected into prompt (forces structured thinking)
    2. LLM outputs <LITIGATION_ANALYSIS>{json}</LITIGATION_ANALYSIS> + final answer
    3. Internal analysis stripped before returning to user; stored in result dict
    4. Procedural engine injects hard deadline facts BEFORE LLM call (no LLM arithmetic)

Modes:
    research    — fact-applied legal research with opposing args + deadlines
    draft       — complete Indian court documents with drafting checklist
    strategy    — layered defence strategy with prosecution weakness analysis
    counter     — point-by-point rebuttal to opposing arguments
    analyse     — deep judgment analysis: ratio, obiter, practical impact
    sentencing  — sentencing research with mitigating/aggravating arguments
    procedure   — step-by-step court procedure with deadlines and traps
    chat        — conversational follow-up with session context
"""
import datetime
from retrieval.searcher import LegalSearcher
from llm.openai_client import call_llm
from llm.lawyer_grade import (
    wrap_prompt,
    is_section_138_query,
    detect_kbs,
    SECTION_138_KNOWLEDGE_BASE,
    CONTRACT_REVIEW_KNOWLEDGE_BASE,
)
from llm.reasoning_profiles import build_two_pass_prompt, extract_litigation_analysis
from llm.procedural_engine import auto_detect_138_deadline, format_deadlines_for_prompt

searcher = LegalSearcher()

# ─── Language detection ────────────────────────────────────────────────────────
import unicodedata as _ud

def _is_hindi(text: str) -> bool:
    """Return True if text contains significant Devanagari script."""
    deva = sum(1 for c in text if 'ऀ' <= c <= 'ॿ')
    return deva > 3 or (len(text) > 0 and deva / max(len(text), 1) > 0.15)

HINDI_INSTRUCTION = (
    "\n\nIMPORTANT: The user has written in Hindi/Devanagari. "
    "Respond ENTIRELY in Hindi (Devanagari script). "
    "Use proper legal terminology in Hindi where standard. "
    "English legal terms (Section, IPC, CrPC, etc.) may be used in brackets where no standard Hindi equivalent exists."
)

def _maybe_add_hindi(prompt: str, user_text: str) -> str:
    if _is_hindi(user_text):
        return prompt + HINDI_INSTRUCTION
    return prompt


def _call_with_reasoning(mode: str, raw_prompt: str, temperature: float = 0.3,
                         max_tokens: int = 4500, include_138_kb: bool = False,
                         kbs: list = None) -> tuple[str, str, dict]:
    """
    Wrap any prompt with the per-mode reasoning profile + litigation analysis instruction,
    call the LLM, strip the internal analysis block, and return:
        (clean_response, model_used, litigation_analysis_dict)
    """
    full_prompt = build_two_pass_prompt(mode, raw_prompt)
    raw_response, model_used = call_llm(
        full_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
        model_hint=mode,
        include_138_kb=include_138_kb,
        kbs=kbs or [],
    )
    clean_response, analysis = extract_litigation_analysis(raw_response)
    return clean_response, model_used, analysis or {}


# ─────────────────────────────────────────────────────────────────────────────
# Context builder — formats RAG results for the LLM
# ─────────────────────────────────────────────────────────────────────────────

def _build_context(chunks: list[dict], max_chunks: int = 10) -> str:
    if not chunks:
        return (
            "No relevant judgments found in the database for this query.\n"
            "Use your training knowledge for general legal principles but mark them "
            "as [General Principle — verify citation]."
        )
    parts = []
    for i, c in enumerate(chunks[:max_chunks], 1):
        parts.append(
            f"[JUDGMENT/STATUTE {i}]\n"
            f"Case: {c.get('case_name') or c.get('title') or 'Unknown'}\n"
            f"Court: {c.get('court', 'Unknown')} | Year: {c.get('year', 'Unknown')}\n"
            f"Source: {c.get('source_url', '')}\n\n"
            f"{c.get('content', '')}\n"
            f"{'─' * 60}"
        )
    return "\n\n".join(parts)


# ─────────────────────────────────────────────────────────────────────────────
# MODE 1 — LEGAL RESEARCH
# Upgraded: forces fact-application, limitation periods, opposing args,
# counter-strategy, and practical next steps. Not a law textbook summary.
# ─────────────────────────────────────────────────────────────────────────────

RESEARCH_PROMPT = """
LEGAL RESEARCH QUERY:
{query}

RETRIEVED JUDGMENTS/STATUTES:
{context}

{section_138_kb}

Produce a practicing-advocate-grade research memo in this exact structure:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LEGAL RESEARCH MEMO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

FACTS AS UNDERSTOOD:
[Restate the key facts from the query — what you are working with.
If any critical facts are missing, state your assumption and mark it: ASSUMED]

APPLICABLE LAW:
[List every statute, section, and provision that directly applies.
Be specific: not "the NI Act applies" but "Section 138 r/w Section 139
Negotiable Instruments Act 1881 applies because..."]

LAW APPLIED TO THESE FACTS:
[This is the core of the memo. Apply each legal provision to the specific
facts stated. Not "Section 138 says X" but "On these facts, Section 138
applies because the cheque was issued for discharge of a legally enforceable
debt as evidenced by the bank transfer, and was dishonoured due to insufficient
funds, satisfying all ingredients of the offence."]

LIMITATION PERIODS AND DEADLINES:
[Every applicable deadline with exact days/months.
State what happens if each deadline is missed.
Flag any deadline that may have already passed or is close.]

EVIDENCE REQUIRED:
[Specific list of documents and evidence needed for this matter.]

PROCEDURAL NEXT STEPS:
Step 1 — Immediate (within 24–48 hours): [action]
Step 2 — Short term (within 7 days): [action]
Step 3 — Medium term (within 30 days): [action]
Step 4 — Long term (filing and beyond): [action]

LIKELY OPPOSING ARGUMENTS:
[At least 2–3 arguments the other side will raise.
Be precise — not "they may deny the debt" but state the exact legal defence
they are likely to take and why it might succeed if not addressed.]

COUNTER-STRATEGY:
[For each opposing argument above, the specific counter:
legal provision, evidence, or precedent that defeats it.]

PARALLEL REMEDIES AVAILABLE:
[Any additional legal routes that can be pursued simultaneously:
civil suit, consumer complaint, criminal complaint, arbitration, etc.]

RISK FLAGS:
⚠ [List procedural traps, missed deadlines, weak evidence points, or
jurisdictional uncertainty that the lawyer must address immediately.]

JUDGMENTS FROM DATABASE:
[Summarise each retrieved judgment/statute and what specific proposition
it supports in this matter. If the database results are not on point,
say so clearly and use general principles marked as such.]

JURISDICTION-SPECIFIC NOTES:
[Flag anything that varies by state — court fees, local rules, etc.]
"""


def research(query: str, jurisdiction: str = None, practice_area: str = None) -> dict:
    search_query = query
    if jurisdiction:
        search_query += f" {jurisdiction}"
    if practice_area:
        search_query += f" {practice_area}"

    active_kbs = detect_kbs(query)
    use_138 = "138" in active_kbs
    chunks = searcher.search(search_query, top_k=10)
    context = _build_context(chunks)

    deadlines = auto_detect_138_deadline(query) if use_138 else None
    deadline_block = format_deadlines_for_prompt(deadlines)

    raw_prompt = wrap_prompt(
        RESEARCH_PROMPT.format(
            query=query,
            context=context,
            section_138_kb=(SECTION_138_KNOWLEDGE_BASE if use_138 else ""),
        ),
        is_draft=False,
    )
    raw_prompt = _maybe_add_hindi(raw_prompt, query)
    if deadline_block:
        raw_prompt = deadline_block + "\n\n" + raw_prompt

    response, model, analysis = _call_with_reasoning(
        "research", raw_prompt,
        temperature=0.3, max_tokens=4500, include_138_kb=use_138,
        kbs=active_kbs,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "research",
        "litigation_analysis": analysis,
        "procedural_deadlines": deadlines,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 2 — DOCUMENT DRAFTING
# Upgraded: drafting checklist enforced, all templates include statutory basis,
# evidence references, consequences, and rights-reservation clause.
# ─────────────────────────────────────────────────────────────────────────────

DRAFT_PROMPTS = {

    # ── Bail Application — Section 437 CrPC ──────────────────────────────────
    "bail": """
Draft a complete bail application under Section 437 CrPC / Section 480 BNSS 2023.
Use the judgment excerpts to support EACH ground individually.

FACTS PROVIDED:
{facts}

COURT: {court}
RELIEF SOUGHT: {relief}
YEAR: {year}

RETRIEVED JUDGMENTS:
{context}

Produce the full application in Indian court format:

IN THE COURT OF THE {court}

BAIL APPLICATION NO. _____ OF {year}

IN THE MATTER OF:
STATE v. [CLIENT_A]
FIR No. [FIR NUMBER] / [YEAR]
Police Station: [PS NAME]
Under Section(s): [SECTIONS]

APPLICATION FOR BAIL UNDER SECTION 437 CR.P.C. / SECTION 480 BNSS 2023

MOST RESPECTFULLY SHOWETH:

1. That the applicant [CLIENT_A] has been arrested in connection with the above-mentioned
   case and is presently lodged in [JAIL NAME] Jail.

2. BRIEF FACTS OF THE CASE:
[Factual narrative from the facts provided — 3 to 5 paragraphs]

3. GROUNDS FOR BAIL:

   GROUND I: [Ground 1 — cite the specific judgment from the retrieved excerpts and
   explain how it applies to the facts of this case]

   GROUND II: [Ground 2 — cite the specific judgment from the retrieved excerpts]

   GROUND III: [Ground 3 — cite the specific judgment from the retrieved excerpts]

   GROUND IV: That the applicant has deep roots in society, has a permanent place
   of residence, has dependants relying upon him/her, is not likely to flee justice
   or tamper with evidence if released on bail.

   GROUND V: That the trial in this matter is not likely to be concluded in the near
   future and prolonged pre-trial incarceration without conviction amounts to
   punishing the applicant before guilt is established, which is contrary to the
   constitutional presumption of innocence under Article 21 of the Constitution of India.

4. PREVIOUS BAIL HISTORY:
   [State whether bail was previously sought and refused — or that this is the first application]

5. UNDERTAKING:
   The applicant undertakes to abide by all conditions that this Honourable Court may
   be pleased to impose, including appearing on all dates, not leaving the jurisdiction
   without prior permission, and not tampering with evidence or witnesses.

PRAYER:
It is, therefore, most respectfully prayed that this Honourable Court may graciously
be pleased to:
   (a) Release the applicant [CLIENT_A] on bail in the above-mentioned case on such
       terms and conditions as this Court may deem fit and proper;
   (b) Pass any other order or orders as this Honourable Court may deem fit and proper
       in the interest of justice.

Place: [CITY]
Date: [DATE]

                                        (Advocate for Applicant)
                                        [ADVOCATE NAME]
                                        Enrollment No.: [BAR COUNCIL NUMBER]
""",

    # ── Anticipatory Bail — Section 438 CrPC ─────────────────────────────────
    "anticipatory_bail": """
Draft a complete anticipatory bail application under Section 438 CrPC / Section 482 BNSS 2023.

FACTS PROVIDED:
{facts}

COURT: {court}
YEAR: {year}

RETRIEVED JUDGMENTS:
{context}

Draft in Indian court format. Use Siddharam Satlingappa (2010), Arnesh Kumar (2014),
and any relevant judgments from the excerpts for each ground.

Include:
- Cause title with Court name and case number placeholder
- Factual background establishing apprehension of arrest
- Specific grounds for anticipatory bail (each with a cited judgment)
- Why FIR is a misuse of process if applicable to facts
- Conditions the applicant offers to accept
- Undertaking not to tamper with evidence
- Prayer for pre-arrest bail with specific conditions suggested
- Advocate signature block
""",

    # ── Legal Notice — Section 138 NI Act ────────────────────────────────────
    "notice": """
Draft a formal legal notice under Section 138 of the Negotiable Instruments Act 1881.

FACTS PROVIDED:
{facts}

RETRIEVED JUDGMENTS/STATUTES:
{context}

SECTION 138 NI ACT KNOWLEDGE:
{section_138_kb}

Produce the complete legal notice. This is a statutory notice — every element
is mandatory. Missing any element can defeat the complaint.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LEGAL NOTICE UNDER SECTION 138 OF THE NEGOTIABLE INSTRUMENTS ACT 1881
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Date: [DATE OF NOTICE — must be within 30 days of dishonour memo]

To,
[NAME OF DRAWER / ACCUSED]
[Complete address — last known address]

Subject: Legal Notice for Dishonour of Cheque No. [CHEQUE NUMBER] dated [DATE]
         drawn on [BANK NAME], [BRANCH] — under Section 138 NI Act 1881

Sir/Madam,

Under instructions from and on behalf of my client [CLIENT_A], [address],
I hereby serve upon you this Legal Notice as under:

1. LEGALLY ENFORCEABLE DEBT/LIABILITY:
   1.1 That my client [CLIENT_A] had advanced/lent a sum of Rs. [AMOUNT]
       (Rupees [AMOUNT IN WORDS]) to you on [DATE] for [PURPOSE/DESCRIPTION
       OF TRANSACTION].
   1.2 That the said amount constitutes a legally enforceable debt/liability
       payable by you to my client.
   1.3 That the said transaction is supported by [BANK TRANSFER RECORDS /
       WHATSAPP COMMUNICATION / WRITTEN ACKNOWLEDGMENT — specify].

2. CHEQUE DETAILS:
   2.1 Cheque Number: [CHEQUE NO.]
   2.2 Date: [DATE ON CHEQUE]
   2.3 Amount: Rs. [AMOUNT] (Rupees [AMOUNT IN WORDS])
   2.4 Drawn on: [BANK NAME], [BRANCH NAME], [CITY]
   2.5 Account Number: [ACCOUNT NUMBER if known]
   2.6 Issued by you towards discharge of the above-mentioned legally enforceable
       liability in favour of my client.

3. DISHONOUR OF CHEQUE:
   3.1 That my client presented the said cheque for encashment at [MY CLIENT'S
       BANK NAME AND BRANCH] on [DATE OF PRESENTATION].
   3.2 That the said cheque was returned/dishonoured on [DATE OF DISHONOUR]
       vide Bank's Return Memo dated [DATE OF RETURN MEMO].
   3.3 Reason for dishonour as stated in Return Memo: "[EXACT REASON — e.g.,
       Insufficient Funds / Stop Payment Instruction / Account Closed]".

4. DEMAND:
   4.1 You are hereby called upon and demanded to pay the sum of Rs. [AMOUNT]
       (Rupees [AMOUNT IN WORDS]) to my client within FIFTEEN (15) days from
       the date of receipt of this notice.
   4.2 Kindly note that in the event of your failure or neglect to pay the
       aforesaid amount within the said period of 15 days, my client shall be
       constrained to initiate criminal prosecution against you under Section 138
       of the Negotiable Instruments Act 1881, which is punishable with
       imprisonment up to two years and/or fine up to twice the cheque amount,
       without any further notice to you.

5. PARALLEL CIVIL PROCEEDINGS:
   5.1 Please note that my client also reserves the right to initiate civil
       proceedings for recovery of the said amount along with interest at
       [RATE]% per annum from the date of loan / date of dishonour, without
       further notice.
   5.2 All costs and consequences arising from such proceedings shall be
       borne by you.

6. RIGHTS RESERVED:
   Without prejudice to all the rights and remedies available to my client
   under law, this notice is issued strictly without prejudice.

Kindly treat this matter as urgent.

Yours faithfully,

[ADVOCATE NAME]
Advocate, [HIGH COURT / DISTRICT COURT]
Enrollment No.: [BAR COUNCIL ENROLLMENT NUMBER]
[ADDRESS]
[PHONE/EMAIL]

Enclosures mentioned in the notice:
1. Copy of the dishonoured cheque
2. Copy of the Bank Return Memo dated [DATE]
[Others if applicable]

IMPORTANT NOTE TO ADVOCATE: Send this notice by:
(1) Registered Post with Acknowledgement Due (RPAD)
(2) Speed Post
(3) WhatsApp message with screenshot of delivery tick
Keep proof of dispatch and receipt for the complaint.
""",

    # ── Written Statement ─────────────────────────────────────────────────────
    "written_statement": """
Draft a written statement / reply on merits based on the defence version provided.

FACTS AND DEFENCE:
{facts}

COURT: {court}
YEAR: {year}

RETRIEVED JUDGMENTS:
{context}

Draft in Indian court para-wise reply format:

IN THE COURT OF {court}
CIVIL SUIT NO. _____ OF {year}

[PLAINTIFF NAME] ... Plaintiff
vs.
[CLIENT_A] ... Defendant

WRITTEN STATEMENT ON BEHALF OF THE DEFENDANT

PRELIMINARY OBJECTIONS:
1. [Jurisdiction objection — if applicable]
2. [Limitation objection — if applicable]
3. [Maintainability / locus standi — if applicable]
4. [Any other threshold objection]

REPLY ON MERITS:

Para-wise Reply:
Para 1: [Admitted / Not admitted / Denied — with specific reason]
Para 2: [Admitted / Not admitted / Denied — with specific reason]
[Continue for each paragraph of the plaint]

AFFIRMATIVE DEFENCES:
[Positive case of the defendant — what affirmatively happened]
[Each defence supported by a cited judgment from the excerpts]

PRAYER:
It is therefore most respectfully prayed that this Honourable Court may be pleased to:
(a) Dismiss the suit with costs;
(b) Pass such other order as this Court deems fit and proper.

[Advocate signature block]
""",

    # ── Writ Petition ─────────────────────────────────────────────────────────
    "writ": """
Draft a writ petition under Article 226 of the Constitution of India.

FACTS PROVIDED:
{facts}

HIGH COURT: {court}
RELIEF SOUGHT: {relief}
YEAR: {year}

RETRIEVED JUDGMENTS:
{context}

Draft in format:

IN THE HIGH COURT OF [STATE] AT [CITY]
WRIT PETITION (CIVIL/CRIMINAL) NO. _____ OF {year}

IN THE MATTER OF:
[CLIENT_A], [designation/address]                    ... Petitioner
vs.
[RESPONDENT 1], [designation]                        ... Respondent 1
[RESPONDENT 2], [designation]                        ... Respondent 2

WRIT PETITION UNDER ARTICLE 226 OF THE CONSTITUTION OF INDIA

MOST RESPECTFULLY SHOWETH:

1. INTRODUCTION AND JURISDICTION:
[Establish petitioner's identity, respondent's authority, and basis for Article 226]

2. FACTS:
[Factual narrative in numbered sub-paragraphs 2.1, 2.2, etc.]

3. GROUNDS:
A. [Constitutional ground — cite specific Article and supporting judgment from excerpts]
B. [Statutory ground]
C. [Procedural ground]
D. [On facts]

4. QUESTIONS OF LAW:
(i) Whether [question 1]?
(ii) Whether [question 2]?

5. INTERIM PRAYER:
[Stay or interim injunction if needed]

PRAYER:
This Honourable Court may graciously be pleased to:
(a) Issue a writ of [mandamus/certiorari/habeas corpus/prohibition] directing [respondents] to [specific relief];
(b) [Any additional relief];
(c) Award costs of this petition.

[Advocate details]
""",

    # ── Affidavit ─────────────────────────────────────────────────────────────
    "affidavit": """
Draft an affidavit in Indian court format.

FACTS PROVIDED:
{facts}

Draft in proper affidavit format:

AFFIDAVIT

I, [CLIENT_A], aged [AGE] years, [Occupation], son/daughter/wife of [FATHER/HUSBAND NAME],
residing at [ADDRESS — PLACE_1], do hereby solemnly affirm and state on oath as follows:

1. That I am the [deponent's role] in the above-captioned matter and am fully conversant
   with the facts of the case.

[Numbered paragraphs — each sworn fact]

2. [Fact 1]
3. [Fact 2]
4. [Fact 3 — continue]

That the contents of this affidavit are true and correct to the best of my knowledge,
information, and belief. Nothing material has been concealed therefrom.

DEPONENT

VERIFICATION:
Verified at [PLACE] on this [DAY] day of [MONTH], {year}.
I, [CLIENT_A], do hereby verify that the contents of the above affidavit are true
and correct to the best of my knowledge and belief and no part of it is false, and
nothing material has been concealed therefrom.

DEPONENT
""",

    # ── Vakalatnama ───────────────────────────────────────────────────────────
    "vakalatnama": """
Draft a Vakalatnama (authority letter / power of attorney for advocate).

FACTS PROVIDED:
{facts}

Draft in standard Indian court vakalatnama format:

VAKALATNAMA

In the [COURT NAME]
[CASE TITLE]
Case No.: [CASE NUMBER]

I/We, [CLIENT_A], [address], do hereby appoint and retain
[ADVOCATE NAME], Advocate, [Bar Council Enrollment No.],
[Address of Advocate],
to appear, plead, and act for me/us in the above-mentioned case and all proceedings
arising therefrom and connected therewith, and to do all acts, deeds, and things
necessary for proper conduct of the said case.

I/We authorise the said Advocate to:
1. Appear, plead, and act for me/us in the above case and all connected proceedings;
2. Examine and cross-examine witnesses on my/our behalf;
3. File, sign, verify, and present all plaints, petitions, applications, affidavits,
   written statements, appeals, and other documents;
4. Receive all processes, notices, orders, and decrees on my/our behalf;
5. Make applications and file replies as the Advocate thinks fit;
6. With my/our consent, compromise, settle, or refer to arbitration;
7. Appoint sub-agents or other advocates as may be required.

The said Advocate shall have full authority to engage any other Advocate or Agent.

I/We agree to ratify and confirm all lawful acts done by the said Advocate
pursuant to this authority.

Signed this _____ day of _____________, {year}

Client Signature: _______________________
Name: [CLIENT_A]
Address: [ADDRESS]

ACCEPTED:
[ADVOCATE NAME]
Advocate, [Bar Council]
Enrollment No.: [BAR COUNCIL NUMBER]
""",

    # ── Reply to Legal Notice ─────────────────────────────────────────────────
    "notice_reply": """
Draft a formal reply to the legal notice received based on the client's version.

NOTICE DETAILS AND CLIENT'S DEFENCE:
{facts}

RETRIEVED JUDGMENTS:
{context}

Draft the reply notice:

REPLY TO LEGAL NOTICE DATED [DATE OF NOTICE]

Date: [DATE OF REPLY]

To,
[NAME OF SENDER'S ADVOCATE]
[Address]

Sir/Madam,

Under instructions from and on behalf of my client [CLIENT_A], [address],
I write to reply to your legal notice dated [DATE] on behalf of [YOUR CLIENT NAME]
as under:

1. PRELIMINARY OBJECTIONS:
   1.1 [Technical objection to the notice if any]
   1.2 [Jurisdiction / limitation objection if any]

2. REPLY TO CLAIMS:
   2.1 RE: Paragraph [N] of your notice — [Admitted / Denied with specific reason]
   2.2 RE: Paragraph [N] of your notice — [Admitted / Denied with specific reason]
   [Continue for each paragraph]

3. OUR CLIENT'S AFFIRMATIVE POSITION:
   [State the client's positive version with supporting evidence references]

4. LEGAL POSITION:
   [Relevant legal provisions and judgments from the retrieved excerpts]

5. DEMAND:
   [Counter-demand if any, or rejection of the demand with reasons]

Without prejudice to all the rights and remedies available to my client under law —
including the right to seek appropriate legal and equitable relief before competent
forums — this reply is sent strictly under protest and without admission of any
liability whatsoever.

Kindly note that my client reserves all legal rights.

Yours faithfully,

[ADVOCATE NAME]
Enrollment No.: [BAR COUNCIL NUMBER]
[ADDRESS / CONTACT]
""",
}


def draft(
    document_type: str,
    facts: str,
    client_details: str = "",
    court: str = "[COURT NAME]",
    relief_sought: str = "",
) -> dict:
    year = datetime.datetime.now().year
    use_138 = is_section_138_query(facts) or document_type == "notice"

    # Drafts use fewer chunks — template + KB already provides most context
    combined_query = f"{document_type} {facts[:250]}"
    chunks = searcher.search(combined_query, top_k=5)
    context = _build_context(chunks, max_chunks=5)

    template = DRAFT_PROMPTS.get(document_type, DRAFT_PROMPTS["notice_reply"])

    # For Section 138 notices, the template already embeds the statutory framework.
    # Only inject the compact deadline facts, not the full KB, to stay within TPM.
    kb_inject = ""
    if use_138 and document_type != "notice":
        kb_inject = SECTION_138_KNOWLEDGE_BASE

    raw_prompt = template.format(
        facts=facts,
        court=court,
        relief=relief_sought,
        context=context,
        year=year,
        section_138_kb=kb_inject,
    )

    # Wrap with lawyer-grade prefix + drafting checklist + guardrails
    wrapped = wrap_prompt(raw_prompt, is_draft=True)

    # Inject hard deadlines for 138 notices
    deadlines = auto_detect_138_deadline(facts) if use_138 else None
    deadline_block = format_deadlines_for_prompt(deadlines)
    if deadline_block:
        wrapped = deadline_block + "\n\n" + wrapped

    response, model, analysis = _call_with_reasoning(
        "draft", wrapped,
        temperature=0.2, max_tokens=4500, include_138_kb=use_138,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "draft",
        "document_type": document_type,
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 3 — CASE STRATEGY
# Upgraded: explicit prosecution weakness analysis, layered defence,
# honest risk assessment, and tactical sequence.
# ─────────────────────────────────────────────────────────────────────────────

STRATEGY_PROMPT = """
Build a complete defence strategy memo for this case.
Think like a senior criminal/civil advocate with 15 years of courtroom experience.
Apply the law to these specific facts — do not give generic advice.

CASE FACTS:
{facts}

CHARGES / MATTER:
{charges}

EVIDENCE SUMMARY:
{evidence}

RETRIEVED JUDGMENTS:
{context}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DEFENCE STRATEGY MEMO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CASE OVERVIEW:
Matter: {charges}
Client Position: [Accused / Defendant / Respondent]
Critical Facts: [Top 3 facts that most affect strategy]

PROSECUTION/PLAINTIFF CASE — WHAT MUST BE PROVED:
[Each ingredient the other side must establish, with standard of proof.
Be precise: "beyond reasonable doubt for criminal; preponderance for civil"]

PROSECUTION WEAKNESSES (honest analysis):
[Every factual or legal gap in the other side's case.
These are your attack points.]

DEFENCE STRATEGY — LAYER 1: THRESHOLD CHALLENGE
[Attack at the procedural/jurisdictional level BEFORE going to merits.
FIR validity, limitation, locus standi, sanction required, etc.]
Citation support: [from excerpts or general principle]

DEFENCE STRATEGY — LAYER 2: EVIDENCE CHALLENGE
[Challenge admissibility and reliability of each piece of evidence.
What is inadmissible? What is unreliable? What is uncorroborated?]
Citation support: [from excerpts or general principle]

DEFENCE STRATEGY — LAYER 3: MERITS CHALLENGE
[Attack on each ingredient of the offence/claim.
Show specifically what the prosecution/plaintiff cannot prove.]
Citation support: [from excerpts or general principle]

DEFENCE STRATEGY — LAYER 4: MITIGATION (if conviction/adverse order likely)
[If the first three layers fail, what mitigates the sentence or damages?]
Citation support: [from excerpts or general principle]

STRONGEST ARGUMENTS (ranked by strength):
1. [Most powerful argument — why it is strongest]
2. [Second strongest]
3. [Third strongest]

HONEST RISK ASSESSMENT:
⚠ [What works against the client? Do not hide weaknesses.
An advocate who knows the risks can prepare for them.]

BAIL STRATEGY (if criminal matter):
[Grounds and approach for bail application if applicable]

TACTICAL SEQUENCE:
Step 1 — Immediate (within 48 hours): [specific action]
Step 2 — Within 7 days: [specific action]
Step 3 — Within 30 days: [specific action]
Step 4 — Trial preparation: [specific action]

PARALLEL LEGAL ACTIONS:
[Any civil, constitutional, or other proceedings that should run alongside]
"""


def strategy(facts: str, charges: str, evidence_summary: str = "", accused_version: str = "") -> dict:
    combined = facts + " " + charges
    active_kbs = detect_kbs(combined)
    use_138 = "138" in active_kbs
    search_query = f"{charges} defence strategy acquittal discharge bail"
    chunks = searcher.search(search_query, top_k=10)
    context = _build_context(chunks)

    prompt = wrap_prompt(
        STRATEGY_PROMPT.format(
            facts=facts,
            charges=charges,
            evidence=evidence_summary or "Not specified",
            context=context,
        ),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "strategy", prompt,
        temperature=0.3, max_tokens=4500, include_138_kb=use_138,
        kbs=active_kbs,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "strategy",
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 4 — COUNTER ARGUMENTS
# Upgraded: forces specific legal counter to each specific argument,
# ranks counters, identifies arguments to concede.
# ─────────────────────────────────────────────────────────────────────────────

COUNTER_PROMPT = """
Build a point-by-point rebuttal to the following opposing arguments.
For each argument, provide the specific legal counter with statutory basis,
precedent, or factual answer. Do not give vague rebuttals.

OPPOSING ARGUMENTS:
{opposing_args}

RETRIEVED JUDGMENTS:
{context}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
POINT-BY-POINT REBUTTAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[For each opposing argument:]

OPPOSING ARGUMENT [N]: [State their exact argument]
LEGAL VULNERABILITY: [What is the legal weakness in this argument?]
COUNTER ARGUMENT: [The specific legal/factual counter]
SUPPORTING AUTHORITY: [Citation from excerpts, or General Principle — verify]
EVIDENCE NEEDED TO DEFEAT THIS ARGUMENT: [What proof do we need?]

[Repeat for each argument]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

STRONGEST COUNTER ARGUMENTS (ranked):
1. [Most powerful counter with authority]
2. [Second strongest]
3. [Third strongest]

ARGUMENTS TO CONCEDE (strategic advice):
[If any opposing argument is legally sound, identify it.
It is strategically better to concede weak points and focus on strong ones.]

SUGGESTED WRITTEN REBUTTAL STRUCTURE:
[How to organise the written submissions or reply brief]

EVIDENCE CHECKLIST TO SUPPORT YOUR COUNTERS:
[Documents and proof needed to substantiate each counter]
"""


def counter(opposing_arguments: str) -> dict:
    active_kbs = detect_kbs(opposing_arguments)
    use_138 = "138" in active_kbs
    chunks = searcher.search(opposing_arguments[:300], top_k=10)
    context = _build_context(chunks)

    prompt = wrap_prompt(
        COUNTER_PROMPT.format(opposing_args=opposing_arguments, context=context),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "counter", prompt,
        temperature=0.3, max_tokens=3500, include_138_kb=use_138,
        kbs=active_kbs,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "counter",
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 5 — JUDGMENT ANALYSIS
# Upgraded: strict ratio/obiter distinction, practical impact,
# subsequent development flag.
# ─────────────────────────────────────────────────────────────────────────────

ANALYSIS_PROMPT = """
Analyse this judgment in depth for practical use by a practicing advocate.
Extract the binding rule, distinguish it from persuasive observations,
and explain exactly how to use this judgment in court.

JUDGMENT TEXT:
{judgment_text}

RELATED JUDGMENTS FROM DATABASE:
{context}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
JUDGMENT ANALYSIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CASE DETAILS:
Name: [Full case name]
Citation: [Neutral citation or reporter citation]
Court: [Court name and bench strength — e.g., SC 3-Judge Bench]
Date of Judgment: [Date]
Judges: [Names of judges]
Majority / Minority: [If split judgment, note majority and dissent]

FACTS IN BRIEF (court's version):
[5–8 lines — only the facts the court treated as relevant.
Do not add facts from outside the judgment.]

ISSUES FRAMED BY THE COURT:
1. [First issue]
2. [Second issue]
[Continue]

HELD (Decision on each issue):
Issue 1: [Decision]
Issue 2: [Decision]

RATIO DECIDENDI (BINDING RULE):
[The precise legal proposition that future courts must follow.
Be specific. "Courts must..." not "the case held that..."]
Binding on: [Which courts are bound by this?]

OBITER DICTA (PERSUASIVE ONLY):
[Observations the court made that were NOT necessary to decide the case.
These are NOT binding but can be cited as persuasive authority.]

JUDGMENTS CITED BY THE COURT:
[Each case cited, and for what proposition — one line each]

JUDGMENTS DISTINGUISHED:
[Cases the court said do NOT apply — and why]

JUDGMENTS OVERRULED (if any):
[Any cases expressly overruled by this judgment]

HOW TO USE THIS JUDGMENT IN COURT:
[Exactly how an advocate should cite and apply this judgment:
- Which argument does it support?
- How to present it to a Magistrate / Sessions Judge / High Court / SC?
- Any limitations on its applicability?]

CAUTION — SUBSEQUENT DEVELOPMENTS:
[Any subsequent SC or HC judgment that has modified, limited, or
distinguished this position. If unknown, say: "Verify whether
this position remains good law — subsequent developments may apply."]

PRACTICAL SIGNIFICANCE:
[3–5 concrete points for a practising advocate about how this judgment
changes or confirms practice in this area of law]
"""


def analyse(judgment_text: str = "", judgment_url: str = "") -> dict:
    if judgment_url and not judgment_text:
        try:
            import requests
            from bs4 import BeautifulSoup
            resp = requests.get(judgment_url, timeout=10)
            soup = BeautifulSoup(resp.text, "html.parser")
            div = soup.find("div", id="judgments")
            judgment_text = div.get_text(separator="\n", strip=True) if div else ""
        except Exception as e:
            judgment_text = f"Could not fetch judgment: {e}"

    search_query = judgment_text[:300]
    chunks = searcher.search(search_query, top_k=5)
    context = _build_context(chunks)

    prompt = wrap_prompt(
        ANALYSIS_PROMPT.format(
            judgment_text=judgment_text[:8000],
            context=context,
        ),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "analyse", prompt,
        temperature=0.1, max_tokens=3500,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "analyse",
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 6 — SENTENCING RESEARCH
# Upgraded: statutory range, actual range, mitigating arguments built
# from facts provided, comparable cases.
# ─────────────────────────────────────────────────────────────────────────────

SENTENCING_PROMPT = """
Produce a sentencing research memo for this matter.
Apply the sentencing principles to the specific mitigating and aggravating facts.
Do not give a generic overview of sentencing law.

OFFENCE: {offence}
MITIGATING FACTS: {mitigating}
AGGRAVATING FACTS: {aggravating}

RETRIEVED JUDGMENTS:
{context}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SENTENCING RESEARCH MEMO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

STATUTORY PUNISHMENT:
IPC / BNS provision: [Exact section and punishment range]
Minimum sentence: [If any mandatory minimum]
Maximum sentence: [Maximum prescribed]
Default: [If no minimum specified]
Fine: [Fine provision]
Note on BNS 2023: [If position has changed under BNS]

SENTENCING RANGE IN PRACTICE:
[Based on retrieved excerpts — what courts have actually awarded.
Provide specific case citations from the database.]
Lower end of range: [With citation]
Mid-range: [With citation]
Upper end: [With citation]

APPLICATION TO THESE SPECIFIC FACTS:

Mitigating factors ON THESE FACTS and their weight:
- [Each mitigating fact from the input with the legal principle and citation]

Aggravating factors ON THESE FACTS and their weight:
- [Each aggravating fact from the input with the legal principle and citation]

Overall assessment: [Likely range given the specific balance of factors]

ARGUMENTS FOR MINIMUM/LENIENT SENTENCE:
[Structured argument — build this as actual submissions to the court,
not just a list of factors. Show HOW to argue this before the judge.]

COMPARABLE CASES FROM DATABASE:
[Each retrieved case — what were the facts and what sentence was awarded.
Identify which cases are most useful for minimum sentence argument.]

REFORM AND REHABILITATION ANGLE:
[Any arguments on reformative theory of punishment applicable here]

CAUTION: [Any risk that aggravating factors may push court toward the upper range]
"""


def sentencing(offence: str, mitigating_facts: str = "", aggravating_facts: str = "") -> dict:
    search_query = f"{offence} sentencing punishment mitigating acquittal"
    chunks = searcher.search(search_query, top_k=10)
    context = _build_context(chunks)

    prompt = wrap_prompt(
        SENTENCING_PROMPT.format(
            offence=offence,
            mitigating=mitigating_facts or "None specified",
            aggravating=aggravating_facts or "None specified",
            context=context,
        ),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "sentencing", prompt,
        temperature=0.2, max_tokens=3000,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "sentencing",
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 7 — PROCEDURE GUIDE
# Upgraded: exact deadlines with consequences, common mistakes with
# real-world consequences, state-specific flags.
# ─────────────────────────────────────────────────────────────────────────────

PROCEDURE_PROMPT = """
Produce a complete court procedure guide for the following action.
Include exact deadlines, document requirements, court fees, and procedural traps.
This guide should be useful to an advocate preparing to file — not a law student.

ACTION: {action}
COURT: {court}
STATE: {state}

RETRIEVED JUDGMENTS/STATUTES:
{context}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PROCEDURE GUIDE: {action}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

WHICH COURT HAS JURISDICTION:
[Exact court with statutory basis — Section X of Act Y gives jurisdiction to...]
[Note if state-specific rules vary]

LIMITATION PERIOD:
Time limit: [Exact period]
Statutory basis: [Section and Act]
Starting point: [When does limitation begin to run?]
Condonation: [Can it be condoned? Under what section? What must be shown?]
CONSEQUENCE OF MISSING LIMITATION: [The suit/complaint will be dismissed]

PRECONDITIONS BEFORE FILING:
[Any mandatory steps that must be completed before the court will accept the filing:
e.g., legal notice in Section 138, demand notice in DV cases, etc.]

DOCUMENTS REQUIRED FOR FILING:
1. [Document 1 — with note on format/attestation required]
2. [Document 2]
3. [Document 3]
[Complete practical list — what the court counter will ask for]

COURT FEES:
[Note: Court fees vary significantly by state. Provide general guidance and flag
where state-specific verification is required.]
Approximate fee: [Range]
Basis: [Ad valorem / fixed / mixed]
State fee schedule: [Flag that this must be verified for {state}]

STEP-BY-STEP FILING AND HEARING PROCEDURE:
Step 1 — [Action] — [Who does it] — [Time taken typically]
Step 2 — [Action] — [Who does it] — [Time taken]
Step 3 — [Action] — [Who does it] — [Time taken]
[Continue through final disposal]

COMMON MISTAKES AND THEIR CONSEQUENCES:
⚠ Mistake 1: [Specific mistake] → Consequence: [What happens]
⚠ Mistake 2: [Specific mistake] → Consequence: [What happens]
⚠ Mistake 3: [Specific mistake] → Consequence: [What happens]

APPLICABLE RULES AND PROVISIONS:
[Key sections with brief explanation of what each governs]

RECENT CHANGES — BNS/BNSS/BSA 2023:
[Note any changes in procedure under the new criminal laws where applicable]

STATE-SPECIFIC NOTES (for {state}):
[Any local court rules, fees, or practices that differ from the general procedure]
"""


def procedure(action: str, court: str = "District Court", state: str = "India") -> dict:
    from llm.state_rules import detect_state, build_state_context
    search_query = f"{action} procedure filing court limitation"
    chunks = searcher.search(search_query, top_k=8)
    context = _build_context(chunks)

    # Inject state-specific rules if detectable
    state_key = detect_state(state) or detect_state(action)
    state_block = build_state_context(state_key) if state_key else ""
    state_section = f"\n\nSTATE RULES INJECTED:\n{state_block}" if state_block else ""

    prompt = wrap_prompt(
        PROCEDURE_PROMPT.format(
            action=action, court=court, state=state, context=context + state_section
        ),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "procedure", prompt,
        temperature=0.2, max_tokens=3000,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "procedure",
        "state_rules_used": state_key,
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 8 — GENERAL CHAT
# Upgraded: maintains session context, gives practical answers not
# generic explanations, refers to prior conversation.
# ─────────────────────────────────────────────────────────────────────────────

CHAT_PROMPT = """
A lawyer is asking a follow-up question in an ongoing legal conversation.
Answer with the same depth as a senior colleague responding in chambers.
Be direct, practical, and specific. Do not repeat prior context unnecessarily.

CONVERSATION HISTORY:
{history}

CURRENT QUESTION:
{message}

RETRIEVED CONTEXT:
{context}

{section_138_kb}

Provide a focused, practical answer. If this is a clarification of a prior
response, refer to what was already said and add the new information.
If this is a new sub-question, treat it as a standalone practical query.
"""


def chat(message: str, session_id: str = None, conversation_history: list = None) -> dict:
    active_kbs = detect_kbs(message)
    use_138 = "138" in active_kbs
    history_text = ""
    if conversation_history:
        for turn in conversation_history[-6:]:
            role = turn.get("role", "user")
            content = turn.get("content", "")[:500]
            history_text += f"{role.upper()}: {content}\n\n"

    chunks = searcher.search(message, top_k=6)
    context = _build_context(chunks)

    prompt = wrap_prompt(
        CHAT_PROMPT.format(
            history=history_text or "No prior history in this session.",
            message=message,
            context=context,
            section_138_kb=SECTION_138_KNOWLEDGE_BASE if use_138 else "",
        ),
        is_draft=False,
    )
    prompt = _maybe_add_hindi(prompt, message)

    response, model, analysis = _call_with_reasoning(
        "chat", prompt,
        temperature=0.4, max_tokens=2000, include_138_kb=use_138,
        kbs=active_kbs,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "chat",
        "session_id": session_id,
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 9 — CONTRACT / DOCUMENT REVIEW
# Analyses any contract or document for risk, red flags, missing clauses,
# enforceability issues, and recommended amendments.
# ─────────────────────────────────────────────────────────────────────────────

REVIEW_PROMPT = """
You are reviewing the following contract / legal document on behalf of a practicing Indian advocate.
Perform a complete risk analysis. Your client is the REVIEWING party — identify every risk, gap,
and unfair term that could harm your client.

DOCUMENT TYPE: {review_type}
REVIEWING PARTY / CLIENT'S POSITION: {client_position}

CONTRACT / DOCUMENT TEXT:
{document_text}

RETRIEVED LEGAL CONTEXT:
{context}

{contract_kb}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CONTRACT REVIEW REPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DOCUMENT OVERVIEW:
• Document type: [identify]
• Parties: [list]
• Governing law: [identify — if not stated, flag it]
• Execution date / effective date: [identify]
• Term / duration: [identify]
• Summary of main obligations: [2–3 lines]

CRITICAL RISKS (Fix before signing):
[Each risk as: CLAUSE / TERM → RISK → RECOMMENDED AMENDMENT]
⚠ Risk 1: [Clause reference] — [What is the risk] — [How to fix]
⚠ Risk 2: [Clause reference] — [What is the risk] — [How to fix]
[Continue for all critical risks]

UNFAIR / ASYMMETRIC TERMS:
[Terms that favour the other party excessively — common in standard-form contracts]
For each: Current term → Why it is unfair → Proposed balanced language

MISSING CLAUSES (should be added):
□ [Clause name]: [Why it is needed] — [Draft language or skeleton]
□ [Clause name]: [Why it is needed] — [Draft language or skeleton]
[Continue for all missing clauses]

ENFORCEABILITY ANALYSIS:
• Stamp duty: [Is document adequately stamped? If not — consequence and remedy]
• Registration: [Is registration required? Has it been done?]
• Execution: [Are signatures, witnesses, and authority in order?]
• Consideration: [Is consideration lawful and present?]
• Object: [Any illegality / against public policy?]
• Capacity: [Are all parties competent?]

CLAUSE-BY-CLAUSE NOTES:
[For each significant clause: clause title → assessment → risk level (HIGH/MEDIUM/LOW)]

LIMITATION OF LIABILITY REVIEW:
[Is there a cap? What is excluded? What carve-outs apply?]

TERMINATION REVIEW:
[What triggers termination? Notice period? Payment on termination? Post-termination obligations?]

DISPUTE RESOLUTION REVIEW:
[Mediation/arbitration/litigation? Governing law? Seat of arbitration? Jurisdiction?
Note: Indian Arbitration and Conciliation Act 1996 requires odd number of arbitrators]

STRIDHAN / IP / CONFIDENTIALITY SPECIFIC ISSUES:
[Any IP assignment, confidentiality, or stridhan-related provisions — analyse separately]

RECOMMENDED NEGOTIATION PRIORITIES (ranked):
1. [Most important to negotiate — why]
2. [Second most important]
3. [Third most important]

OVERALL RISK RATING: [LOW / MEDIUM / HIGH / VERY HIGH] — [One line reason]
"""


def review(document_text: str, review_type: str = "general",
           client_position: str = "Reviewing Party") -> dict:
    search_query = f"{review_type} contract agreement enforceability Indian law"
    chunks = searcher.search(search_query, top_k=5)
    context = _build_context(chunks, max_chunks=5)

    # Truncate very large documents to avoid token explosion
    doc_truncated = document_text[:6000]
    if len(document_text) > 6000:
        doc_truncated += "\n\n[... Document truncated for analysis — first 6000 characters shown ...]"

    raw_prompt = wrap_prompt(
        REVIEW_PROMPT.format(
            review_type=review_type,
            client_position=client_position,
            document_text=doc_truncated,
            context=context,
            contract_kb=CONTRACT_REVIEW_KNOWLEDGE_BASE,
        ),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "research", raw_prompt,
        temperature=0.2, max_tokens=4500,
        kbs=["contract"],
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "review",
        "review_type": review_type,
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 10 — CROSS-EXAMINATION QUESTION GENERATOR
# Generates pointed, sequenced cross-examination questions for a specific witness
# based on the facts and the weaknesses in their evidence.
# ─────────────────────────────────────────────────────────────────────────────

CROSS_EXAMINE_PROMPT = """
Generate a complete cross-examination question set for the following witness.
Think like a senior criminal advocate in a contested trial — not a law textbook.
Every question must have a purpose: either establish a contradiction, challenge
credibility, minimize evidence, or build the defence narrative.

CASE FACTS (our client's version):
{facts}

WITNESS DETAILS:
Name/Role: {witness_role}
Their statement / what they are expected to say: {witness_statement}

CHARGES / MATTER TYPE: {charges}

RETRIEVED JUDGMENTS (cross-examination principles, evidence law):
{context}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CROSS-EXAMINATION PLAN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

WITNESS PROFILE & CREDIBILITY ANALYSIS:
• Witness relationship to complainant/prosecution: [bias assessment]
• Interest in outcome: [note any motive to lie or exaggerate]
• Vulnerabilities in their statement: [list contradictions, impossibilities, improbabilities]
• Prior inconsistent statements (if any from facts): [note]

CROSS-EXAMINATION OBJECTIVES (in order of priority):
1. [Primary objective — what is the single most important thing to establish?]
2. [Secondary objective]
3. [Tertiary objective]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION A: ESTABLISHING FAVOURABLE FACTS
(Questions the witness MUST admit — get these in first while witness is cooperative)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Q1. [Question — should get a "yes" from witness — establishes a fact helpful to defence]
   Purpose: [Why this matters]
   Expected answer: [Yes / Admitted]

Q2. [Continue for all favourable admissions]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION B: CREDIBILITY CHALLENGE
(Attack the witness's reliability and motive to lie)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Q[N]. [Question challenging relationship / bias]
   Purpose: [Establish witness has personal interest]

Q[N+1]. [Question on prior inconsistent statement or conduct]
   Purpose: [Contradiction with earlier statement / FIR / charge sheet]
   Section 145 Evidence Act: [How to use if witness denies]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION C: ATTACKING THE SPECIFIC ALLEGATIONS
(Challenge each allegation in their statement — specific questions)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For each key allegation in witness statement:
[Allegation]: [Their claim]
Counter-questions:
Q[N]. [Specific question that challenges this allegation]
Q[N+1]. [Follow-up that locks them into an inconsistency or improbability]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION D: OMISSION EXPLOITATION
(S.162 CrPC — use omissions in statements to weaken testimony)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Q[N]. Is it correct that in your statement to police on [date] you did NOT mention [fact]?
   Purpose: Omissions in prior statement are fatal to credibility
   Legal basis: S.162 CrPC — prior police statements can be used to contradict

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION E: BUILDING DEFENCE NARRATIVE
(Questions that plant seeds for the defence theory in the judge's mind)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Q[N]. [Question that, even if answered unfavourably, advances the defence story]
Q[N+1]. [Suggest alternative explanation for what the witness saw / heard]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DANGER ZONE — DO NOT ASK THESE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[List specific questions or topics that could backfire — open doors you don't want opened.
A good cross examination is as much about what you DON'T ask.]

RE-EXAMINATION ANTICIPATION:
[What topics the prosecutor will likely re-examine on — prepare client accordingly]

EVIDENCE ADMISSIBILITY FLAGS:
[Any evidence law issues: documents to be proved under S.65B IEA,
inadmissible hearsay, documents requiring certification, etc.]
"""


def cross_examine(
    facts: str,
    witness_role: str,
    witness_statement: str = "",
    charges: str = "",
) -> dict:
    active_kbs = detect_kbs(facts + " " + charges)
    search_query = f"cross examination {charges} evidence contradiction witness credibility"
    chunks = searcher.search(search_query, top_k=6)
    context = _build_context(chunks, max_chunks=6)

    raw_prompt = wrap_prompt(
        CROSS_EXAMINE_PROMPT.format(
            facts=facts,
            witness_role=witness_role,
            witness_statement=witness_statement or "Not provided — generate based on typical witness for this charge",
            charges=charges or "Not specified",
            context=context,
        ),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "strategy", raw_prompt,
        temperature=0.3, max_tokens=4000,
        kbs=active_kbs,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "cross_examine",
        "litigation_analysis": analysis,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODE 11 — HEARING PREPARATION NOTES
# Structured notes for an advocate going into a hearing.
# ─────────────────────────────────────────────────────────────────────────────

HEARING_PREP_PROMPT = """
Generate complete hearing preparation notes for the following matter.
The advocate is going to court. Give them everything they need in one document —
issues, arguments, cases to cite, anticipated opposition, and a script for key submissions.

MATTER / CASE FACTS:
{facts}

TYPE OF HEARING: {hearing_type}
COURT: {court}
STAGE OF PROCEEDINGS: {stage}

RETRIEVED JUDGMENTS:
{context}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
HEARING PREPARATION NOTES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MATTER AT A GLANCE:
Client: [Role of your client — accused / applicant / petitioner / plaintiff / defendant]
Hearing purpose: [What exactly is happening today — bail, framing of charge, arguments, etc.]
Key date: [Any critical deadline that is relevant TODAY]
Documents to carry: [Physical list of what the advocate must bring to court]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ISSUES BEFORE THE COURT TODAY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. [First issue the court will decide today]
2. [Second issue]
[Continue for all issues]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YOUR ARGUMENTS (in sequence — start with strongest)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ARGUMENT 1: [Heading]
Submission: [What to say — in 3–5 sentences as you would say it in court]
Authority: [Case citation or statutory provision to cite]
Key phrase: "[The one line the judge should remember from this argument]"

ARGUMENT 2: [Heading]
Submission: [...]
Authority: [...]
Key phrase: "[...]"

[Continue for all arguments]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CASES TO CITE (priority order)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. [Case name + citation] — For the proposition: [exact one-line proposition]
   How to use: [When and how to deploy this case in argument]

2. [Case name + citation] — For the proposition: [one-line proposition]
   How to use: [...]

[Continue. Mark [VERIFY] on any case not from the database excerpts.]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ANTICIPATED OPPOSITION & YOUR REPLY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

THEY WILL SAY: "[Anticipated argument from opposing counsel]"
YOUR REPLY: "[Specific counter — cite the authority]"

THEY WILL SAY: "[Second anticipated argument]"
YOUR REPLY: "[Counter]"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OPENING SUBMISSION (first 60 seconds)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[Draft word-for-word opening to court — what to say in the first 60 seconds.
Use formal Indian court address: "My Lord / Your Honour, this is an application for..."]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PRAYER / WHAT TO ASK FOR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[Exact relief to ask the court for — specific and precise]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠ WATCH OUT FOR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[Procedural traps, factual weaknesses the opponent may exploit, questions the judge may ask]

POST-HEARING CHECKLIST:
□ [What to do if the order is favourable]
□ [What to do if the order is unfavourable — next step, appeal / revision]
□ [Any documents to file after the hearing]
"""


def hearing_prep(
    facts: str,
    hearing_type: str = "bail",
    court: str = "Sessions Court",
    stage: str = "first hearing",
) -> dict:
    active_kbs = detect_kbs(facts + " " + hearing_type)
    search_query = f"{hearing_type} {facts[:200]} arguments submissions"
    chunks = searcher.search(search_query, top_k=8)
    context = _build_context(chunks)

    raw_prompt = wrap_prompt(
        HEARING_PREP_PROMPT.format(
            facts=facts,
            hearing_type=hearing_type,
            court=court,
            stage=stage,
            context=context,
        ),
        is_draft=False,
    )

    response, model, analysis = _call_with_reasoning(
        "strategy", raw_prompt,
        temperature=0.25, max_tokens=4500,
        kbs=active_kbs,
    )

    return {
        "response": response,
        "sources": chunks,
        "model_used": model,
        "mode": "hearing_prep",
        "litigation_analysis": analysis,
    }
