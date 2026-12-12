"""Source-constrained report generation with resilient local fallback."""

import json
import re

from ..models import Finding, Report
from .llm import chat_completion

SYSTEM_PROMPT = """You are MediScope AI's medical research analyst.
Rules:
1. Sirf diye gaye sources ke data se jawab do. Kuch invent mat karo.
2. Har finding ke saath source_url mandatory hai.
3. Jahan do sources ek-dusre se contradict karein, unhe conflicts mein daalo.
4. Summary 4-5 lines ki, simple Hindi-English mix mein.
5. Output sirf valid JSON: {summary, findings[], conflicts[]}.
Each finding must have source_name, source_url, title, claim, published_date, evidence_level.
Each conflict must have topic, position_a, sources_a, position_b, sources_b."""


def _strip_code_fence(content: str) -> str:
    """Remove an optional Markdown JSON code fence from model output."""
    match = re.fullmatch(r"\s*```(?:json)?\s*(.*?)\s*```\s*", content, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1) if match else content.strip()


def _fallback_report(query: str, raw_findings: list[dict], visited: list[str], failed: list[str]) -> Report:
    """Build a transparent source-preserving report without LLM analysis."""
    findings: list[Finding] = []
    for item in raw_findings:
        try:
            findings.append(Finding.model_validate(item))
        except ValueError:
            continue
    return Report(
        query=query,
        summary="Auto-analysis unavailable. Neeche live trusted-source findings diye gaye hain; inhe doctor ke context ke saath samjhein.",
        findings=findings,
        sites_visited=visited,
        sites_failed=failed,
    )


async def build_report(query: str, findings_raw: list[dict], visited: list[str], failed: list[str]) -> Report:
    """Create a validated report, retrying one malformed or unavailable LLM response."""
    if findings_raw and all(item.get("fallback") for item in findings_raw):
        return Report(
            query=query,
            summary=(
                "Fast fallback mode active: TinyFish live browser se verified extraction abhi available nahi thi. "
                "Neeche trusted medical-source search links diye gaye hain—open karke current information directly verify karein."
            ),
            findings=[Finding.model_validate(item) for item in findings_raw],
            sites_visited=visited,
            sites_failed=failed,
        )
    user_payload = json.dumps({"query": query, "findings": findings_raw}, ensure_ascii=False)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_payload}]
    for _attempt in range(2):
        try:
            content = await chat_completion(messages, json_mode=True)
            parsed = json.loads(_strip_code_fence(content))
            report = Report.model_validate(
                {
                    "query": query,
                    "summary": parsed["summary"],
                    "findings": parsed.get("findings", []),
                    "conflicts": parsed.get("conflicts", []),
                    "sites_visited": visited,
                    "sites_failed": failed,
                }
            )
            return report
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, RuntimeError):
            continue
    return _fallback_report(query, findings_raw, visited, failed)
