"""Follow-up chat constrained to an already-created report."""

import json

from fastapi import HTTPException

from ..store import store
from .llm import chat_completion


async def answer(session_id: str, message: str) -> str:
    """Answer only from the session report and include source links for claims."""
    session = store.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Research session not found. Please run research again.")
    context = json.dumps(
        {"report": session["report"].model_dump(mode="json"), "raw_findings": session["raw_findings"]},
        ensure_ascii=False,
    )
    prompt = (
        "Sirf is report ke context se jawab do. Agar info nahi hai to clearly bolo ki report mein ye nahi hai. "
        "Har factual claim ke saath source URL do. Hindi-English mix mein concise aur professional answer do: "
        "ek short heading, maximum 5 bullets, aur maximum 2 distinct source URLs. Markdown tables, pipe characters (|), "
        "ya long repeated URLs kabhi mat use karo.\n\n"
        f"REPORT CONTEXT:\n{context}\n\nUSER QUESTION:\n{message}"
    )
    try:
        return await chat_completion(
            [{"role": "system", "content": "You are a cautious source-linked health research assistant."}, {"role": "user", "content": prompt}]
        )
    except RuntimeError:
        return "Report context se is follow-up ka reliable answer abhi generate nahi ho paaya. Findings ke source links dekhein."
