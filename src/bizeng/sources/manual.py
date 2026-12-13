"""Manual source: text pasted/forwarded in Telegram (`/debrief <text>`).

The meeting id is a hash of the normalized text, so pasting the same
note twice is recognised as the same meeting (idempotency, US-03).
"""

import hashlib
from datetime import UTC, datetime

from bizeng.models import Meeting


def _normalize(text: str) -> str:
    return " ".join(text.split())


def meeting_id_for(text: str) -> str:
    return "manual-" + hashlib.sha256(_normalize(text).encode()).hexdigest()[:16]


class ManualSource:
    def __init__(self, text: str, title: str | None = None, now: datetime | None = None):
        if not text or not text.strip():
            raise ValueError("Meeting text is empty")
        self._text = text.strip()
        self._title = title or self._text.splitlines()[0][:80]
        self._now = now or datetime.now(UTC)

    def latest(self) -> Meeting:
        return Meeting(
            id=meeting_id_for(self._text),
            title=self._title,
            started_at=self._now,
            notes_md=self._text,
            source="manual",
        )

    def since(self, ts: datetime) -> list[Meeting]:
        m = self.latest()
        return [m] if m.started_at >= ts else []
