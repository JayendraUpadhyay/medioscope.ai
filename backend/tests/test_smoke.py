"""Minimal contract checks for planning, mock research, and health."""

import asyncio
import os

os.environ["MOCK_MODE"] = "true"

from fastapi.testclient import TestClient

from app.main import app
from app.services import extractor
from app.services.planner import build_targets


def test_planner_builds_encoded_trusted_urls() -> None:
    """Planner should encode query spaces and create the requested targets."""
    targets = build_targets("heart health & diet", 2)
    assert len(targets) == 2
    assert targets[0]["name"] == "PubMed"
    assert "heart+health+%26+diet" in targets[0]["url"]


def test_mock_research_pipeline_returns_report_schema() -> None:
    """Mock mode should complete the API pipeline without external credentials."""
    with TestClient(app) as client:
        response = client.post("/api/research", json={"query": "Does intermittent fasting improve heart health?"})
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"]
    assert data["report"]["query"].startswith("Does intermittent")
    assert len(data["report"]["findings"]) >= 2
    assert data["report"]["sites_visited"]


def test_health_returns_ok() -> None:
    """Health endpoint should identify a running app and mock mode."""
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mock_mode": True}


def test_live_failure_returns_fast_trusted_source_fallback(monkeypatch) -> None:
    """An unavailable live browser should still return clearly labelled source links."""
    async def failed_browse(url: str, goal: str) -> dict:
        """Simulate an upstream TinyFish failure."""
        raise RuntimeError("upstream unavailable")

    monkeypatch.setattr(extractor, "browse", failed_browse)
    findings, visited, failed = asyncio.run(extractor.extract_all("heart health prevention"))
    assert not visited
    assert failed
    assert findings
    assert all(item["fallback"] for item in findings)


def test_json_text_agent_result_is_extracted() -> None:
    """A TinyFish result encoded as JSON text should produce usable source items."""
    response = {
        "status": "COMPLETED",
        "result": '{"items":[{"title":"Heart health guidance","key_finding":"Regular activity supports heart health.","published_date":null,"url":"https://example.org/heart"}]}'
    }
    items = extractor._candidate_items(response)
    finding = extractor._normalise_item(items[0], "Example Source")
    assert finding is not None
    assert finding["title"] == "Heart health guidance"
    assert finding["source_url"] == "https://example.org/heart"
