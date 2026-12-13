"""Domain models: source material (input) and the lesson/debrief contract (Claude output)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Segment(BaseModel):
    speaker: str | None = None  # "microphone" (Isadora) | "system" (others) | name
    text: str
    start: float | None = None


class Meeting(BaseModel):
    """Any Portuguese source: a meeting, or a topic file from the study folder."""

    id: str
    title: str
    started_at: datetime
    attendees: list[str] = Field(default_factory=list)
    notes_md: str | None = None
    transcript: list[Segment] | None = None
    source: Literal["granola_mcp", "granola_api", "teams_graph", "manual", "folder"]
    path: str | None = None  # file path, for the folder source

    def as_text(self) -> str:
        """Plain-text body sent to the LLM."""
        parts: list[str] = []
        if self.notes_md:
            parts.append(self.notes_md)
        if self.transcript:
            parts.append(
                "\n".join(
                    f"[{s.speaker}] {s.text}" if s.speaker else s.text for s in self.transcript
                )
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
    """Lesson built from one source. Validated on every call.

    Meeting-only fields (decisions, action_items, your_lines) are empty for topic files.
    """

    meeting_id: str
    title_en: str
    context: str
    english_version: str
    discussion_topics: list[str] = Field(min_length=2, max_length=4)
    key_terms: list[KeyTerm]
    questions: list[str] = Field(min_length=3, max_length=3)
    audio_script: str
    decisions: list[str] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(default_factory=list)
    your_lines: list[YourLine] = Field(default_factory=list)


class Correction(BaseModel):
    you_said: str
    better: str
    why_pt: str
    channel: Literal["writing", "speaking"]


class Feedback(BaseModel):
    """Given only when the conversation ends."""

    summary_en: str
    strengths: list[str] = Field(max_length=3)
    corrections: list[Correction] = Field(max_length=3)
    words_to_review: list[str] = Field(max_length=5)
