from groq import Groq
from config import get_settings
from llm.prompts import LEGAL_SYSTEM_PROMPT, get_prompt

settings = get_settings()
groq_client = Groq(api_key=settings.GROQ_API_KEY)

class LegalDrafter:
    def draft(self, query, chunks, document_type="research"):
        context = self._build_context(chunks)
        user_prompt = get_prompt(document_type, query, context)
        print(f"   Generating {document_type} draft...")
        try:
            response = groq_client.chat.completions.create(
                model=settings.GROQ_DRAFT_MODEL,
                messages=[
                    {"role": "system", "content": LEGAL_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=4000,
            )
            return {
                "draft": response.choices[0].message.content,
                "document_type": document_type,
                "chunks_used": len(chunks),
                "success": True
            }
        except Exception as e:
            print(f"   Drafting failed: {e}")
            return {"draft": "", "document_type": document_type, "success": False, "error": str(e)}

    def _build_context(self, chunks):
        if not chunks:
            return "No relevant judgments found in database."
        context = ""
        for i, chunk in enumerate(chunks, 1):
            context += f"[{i}] {chunk.get('case_name', 'Unknown')}\nCourt: {chunk.get('court', 'Unknown')} | Year: {chunk.get('year', 'Unknown')}\n\n{chunk.get('content', '')}\n\n---\n"
        return context
