"""TinyFish live browser client; this is the only TinyFish HTTP integration."""

import logging
from typing import Any

import httpx

from ..config import settings

logger = logging.getLogger(__name__)
TINYFISH_RUN_PATH = "/v1/automation/run"


class TinyFishError(RuntimeError):
    """Represent a failed TinyFish browser request."""


def _mock_response(url: str) -> dict[str, Any]:
    """Return deterministic source-shaped data for development and smoke tests."""
    return {
        "result": [
            {
                "title": "Intermittent fasting and cardiometabolic health",
                "key_finding": "Research summaries describe potential improvements in weight and some cardiometabolic markers, while noting that outcomes vary by person.",
                "published_date": "2024-01-01",
                "url": url,
            },
            {
                "title": "Healthy eating and heart health",
                "key_finding": "Heart-health guidance emphasizes a sustainable dietary pattern and clinician guidance for people with medical conditions.",
                "published_date": None,
                "url": url,
            },
        ]
    }


async def browse(url: str, goal: str) -> dict[str, Any]:
    """Run a TinyFish live browser task and return its unparsed JSON response."""
    if settings.mock_mode:
        return _mock_response(url)
    if not settings.tinyfish_base_url or not settings.tinyfish_api_key:
        raise TinyFishError("TinyFish live mode requires TINYFISH_BASE_URL and TINYFISH_API_KEY.")

    endpoint = f"{settings.tinyfish_base_url.rstrip('/')}{TINYFISH_RUN_PATH}"
    payload = {"url": url, "goal": goal}
    # Bearer support follows this project's contract; X-API-Key matches current TinyFish REST docs.
    headers = {
        "Authorization": f"Bearer {settings.tinyfish_api_key}",
        "X-API-Key": settings.tinyfish_api_key,
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=settings.tinyfish_timeout) as client:
            response = await client.post(endpoint, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise TinyFishError(f"TinyFish request failed: {exc}") from exc
    if not response.is_success:
        logger.warning("TinyFish returned %s: %s", response.status_code, response.text[:300])
        raise TinyFishError(f"TinyFish returned HTTP {response.status_code}.")
    try:
        data = response.json()
    except ValueError as exc:
        raise TinyFishError("TinyFish returned invalid JSON.") from exc
    if not isinstance(data, dict):
        raise TinyFishError("TinyFish returned a non-object JSON response.")
    return data
