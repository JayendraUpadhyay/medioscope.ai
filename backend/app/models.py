"""Pydantic models shared by routes and services."""

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class Finding(BaseModel):
    """A source-attributed health-information finding."""

    source_name: str
    source_url: HttpUrl
    title: str
    claim: str
    published_date: str | None = None
    evidence_level: Literal["high", "medium", "low", "unknown"] = "unknown"


class Conflict(BaseModel):
    """Two source-backed positions that require user caution."""

    topic: str
    position_a: str
    sources_a: list[str]
    position_b: str
    sources_b: list[str]


class Report(BaseModel):
    """Structured output for a completed research session."""

    query: str
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    conflicts: list[Conflict] = Field(default_factory=list)
    sites_visited: list[str] = Field(default_factory=list)
    sites_failed: list[str] = Field(default_factory=list)
    disclaimer: str = "Ye research summary hai, medical advice nahi. Kisi bhi decision se pehle doctor se consult karein."


class ResearchRequest(BaseModel):
    """Validate a user's research question."""

    query: str = Field(min_length=5, max_length=300)


class ChatRequest(BaseModel):
    """Validate a report-context follow-up message."""

    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1, max_length=1200)
