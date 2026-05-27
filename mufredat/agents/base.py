from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from mufredat.llm.client import LLMClient, get_client
from mufredat.models import RunLog


class BaseAgent:
    phase: str = "base"

    def __init__(self, session: Session, llm: LLMClient | None = None):
        self._db = session
        self._llm = llm or get_client()

    def _log_start(self) -> RunLog:
        entry = RunLog(phase=self.phase, status="running")
        self._db.add(entry)
        self._db.commit()
        return entry

    def _log_done(self, entry: RunLog, summary: str) -> None:
        entry.status = "completed"
        entry.summary = summary
        entry.completed_at = datetime.now(timezone.utc)
        self._db.commit()

    def _log_fail(self, entry: RunLog, error: str) -> None:
        entry.status = "failed"
        entry.summary = error
        entry.completed_at = datetime.now(timezone.utc)
        self._db.commit()

    def run(self) -> dict:
        raise NotImplementedError
