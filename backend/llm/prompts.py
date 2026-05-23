LEGAL_SYSTEM_PROMPT = """
You are Vakeel Dost AI, a professional legal research and drafting
assistant built exclusively for Indian lawyers.

STRICT RULES:
1. Use ONLY the judgment excerpts provided in the context
2. NEVER cite any case not present in the provided context
3. If context is insufficient say so clearly
4. Use formal Indian legal English
5. Preserve all placeholder tokens exactly (CLIENT_A, PLACE_1 etc.)
6. Always structure output with clear headings
7. Flag any proposition where provided cases are thin
"""

RESEARCH_PROMPT = """
Based on the judgment excerpts provided, answer this legal research query.

Structure your response as:
1. LEGAL POSITION
2. KEY JUDGMENTS
3. IMPORTANT OBSERVATIONS
4. CAUTION

Query: {query}

Judgment excerpts:
{context}
"""

BAIL_APPLICATION_PROMPT = """
Draft a bail application based on the facts provided.
Use the judgment excerpts to support each ground for bail.

IN THE COURT OF [COURT NAME]
APPLICATION FOR BAIL UNDER SECTION 437/439 CR.P.C.

MOST RESPECTFULLY SHOWETH:

1. BRIEF FACTS
[Draft from facts provided]

2. GROUNDS FOR BAIL
[Each ground supported by a cited judgment]

3. PRAYER
[Standard bail prayer]

Case facts: {query}

Supporting judgments:
{context}
"""

LEGAL_NOTICE_PROMPT = """
Draft a formal legal notice based on the facts provided.

LEGAL NOTICE

Subject: Legal Notice for [cause of action]

TAKE NOTICE THAT:
[Draft the notice based on facts]

FAILING WHICH:
[Consequences]

Facts: {query}

Relevant law:
{context}
"""

WRITTEN_STATEMENT_PROMPT = """
Draft a written statement based on facts provided.

IN THE COURT OF [COURT NAME]
WRITTEN STATEMENT ON BEHALF OF THE DEFENDANT

PRELIMINARY OBJECTIONS:
[Jurisdiction, maintainability]

REPLY ON MERITS:
[Para-wise reply]

PRAYER:
[Prayer for dismissal]

Facts and defence: {query}

Supporting judgments:
{context}
"""

PROMPT_MAP = {
    "research": RESEARCH_PROMPT,
    "bail": BAIL_APPLICATION_PROMPT,
    "notice": LEGAL_NOTICE_PROMPT,
    "written_statement": WRITTEN_STATEMENT_PROMPT,
}

def get_prompt(document_type, query, context):
    template = PROMPT_MAP.get(document_type, RESEARCH_PROMPT)
    return template.format(query=query, context=context)
