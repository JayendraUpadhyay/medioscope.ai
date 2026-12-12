"""Parallel TinyFish source extraction and minimal response validation."""

import asyncio
import json
import logging
import re
from typing import Any
from urllib.parse import urlparse

from ..config import settings
from .planner import build_targets
from .tinyfish import browse

logger = logging.getLogger(__name__)

EXTRACTION_GOAL = (
    "Is page par search results dhoondo. Top 3 relevant results ke liye JSON array return karo, "
    "har item mein keys: title, key_finding (1-2 line, page par jo likha hai wahi), "
    "published_date (ya null), url (direct link). Kuch invent mat karo. "
    "Sirf valid JSON return karo: {\"items\": [{\"title\": \"...\", \"key_finding\": \"...\", \"published_date\": null, \"url\": \"https://...\"}]}. "
    "Markdown code fence mat use karo."
)


def _decode_json_text(value: Any) -> Any:
    """Parse a JSON string returned by an agent while preserving non-JSON values."""
    if not isinstance(value, str):
        return value
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", value, flags=re.IGNORECASE)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return value


def _candidate_items(response: dict[str, Any]) -> list[dict[str, Any]]:
    """Find extracted items across TinyFish result objects, arrays, or JSON text."""
    def walk(value: Any, depth: int = 0) -> list[dict[str, Any]]:
        """Traverse a bounded result payload until a list of source items is found."""
        if depth > 6:
            return []
        value = _decode_json_text(value)
        if isinstance(value, list):
            direct_items = [item for item in value if isinstance(item, dict)]
            if direct_items:
                return direct_items
            for item in value:
                found = walk(item, depth + 1)
                if found:
                    return found
        if isinstance(value, dict):
            if value.get("title") and any(value.get(key) for key in ("url", "link", "source_url")):
                return [value]
            for key in ("result", "results", "data", "output", "items", "content", "message"):
                if key in value:
                    found = walk(value[key], depth + 1)
                    if found:
                        return found
            for nested in value.values():
                found = walk(nested, depth + 1)
                if found:
                    return found
        return []

    candidates = walk(response)
    if candidates:
        return candidates
    return []


def _normalise_item(item: dict[str, Any], source_name: str) -> dict | None:
    """Convert a returned candidate into the app's raw-finding contract."""
    title = str(item.get("title", "")).strip()
    url = str(item.get("url") or item.get("link") or item.get("source_url") or "").strip()
    claim = str(
        item.get("key_finding") or item.get("keyFinding") or item.get("claim") or item.get("snippet")
        or item.get("description") or item.get("summary") or ""
    ).strip()
    if not title or not url or not claim or urlparse(url).scheme not in {"http", "https"}:
        return None
    return {
        "source_name": source_name,
        "source_url": url,
        "title": title,
        "claim": claim,
        "published_date": item.get("published_date"),
        "evidence_level": "unknown",
    }


def _fast_fallback_findings(query: str, targets: list[dict[str, str]]) -> list[dict]:
    """Create clearly labelled direct trusted-search links when live browsing is unavailable."""
    return [
        {
            "source_name": target["name"],
            "source_url": target["url"],
            "title": f"{target['name']} trusted search: {query}",
            "claim": "Live browser extraction is temporarily unavailable. Open this trusted search page to review current material for this query.",
            "published_date": None,
            "evidence_level": "low",
            "fallback": True,
        }
        for target in targets
    ]


async def extract_all(query: str) -> tuple[list[dict], list[str], list[str]]:
    """Visit trusted-source searches concurrently and retain successful findings."""
    targets = build_targets(query, settings.max_sites)
    results = await asyncio.gather(
        *(browse(target["url"], EXTRACTION_GOAL) for target in targets), return_exceptions=True
    )
    raw_findings: list[dict] = []
    visited: list[str] = []
    failed: list[str] = []
    for target, result in zip(targets, results):
        if isinstance(result, Exception):
            logger.warning("TinyFish browse failed for %s: %s", target["name"], result)
            failed.append(target["name"])
            continue
        visited.append(target["name"])
        raw_findings.extend(
            finding
            for item in _candidate_items(result)
            if (finding := _normalise_item(item, target["name"])) is not None
        )
    if not raw_findings:
        logger.warning("No live TinyFish findings returned; serving trusted-source fallback links.")
        raw_findings = _fast_fallback_findings(query, targets)
    return raw_findings, visited, failed
