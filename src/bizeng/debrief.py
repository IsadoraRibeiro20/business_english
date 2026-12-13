"""Build the English lesson for one source (structured output validated by pydantic).

Idempotent: if the source already has a lesson in the store, it is returned
without calling the LLM (US-03, cost zero).
"""

from dataclasses import dataclass
from importlib import resources

from bizeng.grounding import ungrounded_facts
from bizeng.llm import LLMBackend, LLMError
from bizeng.models import Debrief, Meeting
from bizeng.store import Store


class DebriefError(RuntimeError):
    pass


@dataclass
class DebriefResult:
    debrief: Debrief
    cached: bool
    warnings: list[str]


def load_prompt(name: str) -> str:
    return resources.files("bizeng.prompts").joinpath(f"{name}.md").read_text("utf-8")


def build_system_prompt(meeting: Meeting, english_level: str) -> str:
    return load_prompt("debrief").format(english_level=english_level, meeting_id=meeting.id)


def generate_debrief(
    meeting: Meeting,
    *,
    store: Store,
    backend: LLMBackend,
    model: str,
    english_level: str = "A2",
) -> DebriefResult:
    existing = store.get_debrief(meeting.id)
    if existing is not None:
        return DebriefResult(existing, cached=True, warnings=[])

    source_text = meeting.as_text()
    if not source_text.strip():
        raise DebriefError("Source has no text")

    try:
        debrief, usage = backend.structured(
            system=build_system_prompt(meeting, english_level),
            prompt=f"Title: {meeting.title}\n\n{source_text}",
            schema=Debrief,
            model=model,
        )
    except LLMError as e:
        raise DebriefError(str(e)) from e
    debrief = debrief.model_copy(update={"meeting_id": meeting.id})

    store.save_meeting(meeting)
    store.save_debrief(debrief)
    store.add_cost(meeting_id=meeting.id, provider=usage.provider, model=usage.model,
                   units_in=usage.input_tokens, units_out=usage.output_tokens, usd=usage.usd)
    return DebriefResult(debrief, cached=False, warnings=ungrounded_facts(debrief, source_text))
