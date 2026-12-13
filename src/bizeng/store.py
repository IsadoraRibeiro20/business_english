"""SQLite state: processed meetings, debriefs and costs.

Meeting content (raw notes) lives only in `meetings.raw_text` so retention
(US-08) can purge it without touching terms/errors/costs.
"""

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from bizeng.models import Debrief, Meeting

SCHEMA = """
CREATE TABLE IF NOT EXISTS meetings (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source TEXT NOT NULL,
    started_at TEXT NOT NULL,
    raw_text TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS debriefs (
    meeting_id TEXT PRIMARY KEY REFERENCES meetings(id),
    json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS costs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id TEXT,
    provider TEXT NOT NULL,          -- 'anthropic' | 'elevenlabs'
    model TEXT NOT NULL,
    units_in INTEGER NOT NULL,       -- input tokens | characters
    units_out INTEGER NOT NULL,      -- output tokens | 0
    usd REAL NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(UTC).isoformat()


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def save_meeting(self, m: Meeting) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO meetings VALUES (?,?,?,?,?,?)",
            (m.id, m.title, m.source, m.started_at.isoformat(), m.as_text(), _now()),
        )
        self.conn.commit()

    def get_debrief(self, meeting_id: str) -> Debrief | None:
        row = self.conn.execute(
            "SELECT json FROM debriefs WHERE meeting_id = ?", (meeting_id,)
        ).fetchone()
        return Debrief.model_validate_json(row["json"]) if row else None

    def save_debrief(self, d: Debrief) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO debriefs VALUES (?,?,?)",
            (d.meeting_id, d.model_dump_json(), _now()),
        )
        self.conn.commit()

    def add_cost(
        self, *, meeting_id: str | None, provider: str, model: str,
        units_in: int, units_out: int, usd: float,
    ) -> None:
        self.conn.execute(
            "INSERT INTO costs (meeting_id, provider, model, units_in, units_out, usd, created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (meeting_id, provider, model, units_in, units_out, usd, _now()),
        )
        self.conn.commit()

    def month_costs(self, year_month: str | None = None) -> dict[str, float]:
        """Total USD per provider for a month ('YYYY-MM', default current UTC month)."""
        ym = year_month or datetime.now(UTC).strftime("%Y-%m")
        rows = self.conn.execute(
            "SELECT provider, SUM(usd) AS usd FROM costs"
            " WHERE substr(created_at, 1, 7) = ? GROUP BY provider",
            (ym,),
        ).fetchall()
        return {r["provider"]: r["usd"] for r in rows}

    def cost_count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM costs").fetchone()[0]

    def dump(self, d: Debrief) -> str:  # convenience for CLI output
        return json.dumps(d.model_dump(), ensure_ascii=False, indent=2)
