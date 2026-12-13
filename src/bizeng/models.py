"""Domain models: meetings (input) and debriefs (Claude output contract, spec §6)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Segment(BaseModel):
    speaker: str | None = None  # "microphone" (Isadora) | "system" (others) | name
    text: str
    start: float | None = None


class Meeting(BaseModel):
    id: str
    title: str
    started_at: datetime
    attendees: list[str] = Field(default_factory=list)
    notes_md: str | None = None
    transcript: list[Segment] | None = None
    source: Literal["granola_mcp", "granola_api", "teams_graph", "manual"]

    def as_text(self) -> str:
        """Plain-text body sent to the LLM."""
        parts: list[str] = []
        if self.notes_md:
            parts.append(self.notes_md)
        if self.transcript:
            parts.append(
                "\n".join(f"[{s.speaker or 'unknown'}] {s.text}" for s in self.transcript)
            )
        return "\n\n".join(parts)


class ActionItem(BaseModel):
    owner: str | None = None
    task: str
    due: str | None = None


class KeyTerm(BaseModel):
    en: str
    pt: str
    example: str


class YourLine(BaseModel):
    pt_original: str
    en_natural: str


class Debrief(BaseModel):
    """Structured debrief returned by Claude. Validated on every call."""

    meeting_id: str
    title_en: str
    context: str
    decisions: list[str]
    action_items: list[ActionItem]
    key_terms: list[KeyTerm]
    your_lines: list[YourLine]
    questions: list[str] = Field(min_length=3, max_length=3)
    audio_script: str
