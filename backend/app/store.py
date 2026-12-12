"""Small in-memory store for active research sessions."""

from uuid import uuid4

from .models import Report


class SessionStore:
    """Keep reports and their raw source data in process memory."""

    def __init__(self) -> None:
        """Initialize an empty session mapping."""
        self._sessions: dict[str, dict] = {}

    def save(self, report: Report, raw_findings: list[dict]) -> str:
        """Save a report and return a collision-resistant session identifier."""
        session_id = uuid4().hex
        self._sessions[session_id] = {"report": report, "raw_findings": raw_findings}
        return session_id

    def get(self, session_id: str) -> dict | None:
        """Return a stored session when available."""
        return self._sessions.get(session_id)


store = SessionStore()
