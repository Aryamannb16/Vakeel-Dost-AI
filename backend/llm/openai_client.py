"""
openai_client.py — LLM caller with GPT-4o primary and Groq fallback.

Imports the master system prompt from lawyer_grade.py so the system
prompt is defined in exactly one place and shared across all modes.
"""
from config import get_settings
from groq import Groq
from llm.lawyer_grade import build_system_prompt

settings = get_settings()


def call_llm(
    user_prompt: str,
    temperature: float = 0.3,
    max_tokens: int = 4000,
    model_hint: str = "draft",
    include_138_kb: bool = False,
    kbs: list = None,
) -> tuple[str, str]:
    """
    Groq llama-3.3-70b-versatile is primary (free, fast).
    GPT-4o is fallback only — used when Groq fails or is rate-limited.
    Returns (response_text, model_used).
    """
    system_prompt = build_system_prompt(include_138_kb=include_138_kb, kbs=kbs or [])

    result = _call_groq(user_prompt, system_prompt, temperature, max_tokens)
    if result:
        return result, "groq/llama-3.3-70b-versatile"

    if settings.OPENAI_API_KEY:
        result = _call_openai(user_prompt, system_prompt, temperature, max_tokens)
        if result:
            return result, "gpt-4o"

    raise RuntimeError("All LLM providers failed. Check API keys and rate limits.")


def _call_openai(
    user_prompt: str,
    system_prompt: str,
    temperature: float,
    max_tokens: int,
) -> str | None:
    try:
        from openai import OpenAI
        oa = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = oa.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"   OpenAI failed ({e}), falling back to Groq...")
        return None


def _call_groq(
    user_prompt: str,
    system_prompt: str,
    temperature: float,
    max_tokens: int,
) -> str | None:
    try:
        groq_client = Groq(api_key=settings.GROQ_API_KEY)
        response = groq_client.chat.completions.create(
            model=settings.GROQ_DRAFT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"   Groq failed ({e}), falling back to OpenAI...")
        return None
