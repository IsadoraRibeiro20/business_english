"""Generate a debrief with Claude (structured output validated by pydantic).

Idempotent: if the meeting already has a debrief in the store, it is
returned without calling Claude (US-03, cost zero).
"""

from dataclasses import dataclass
from importlib import resources

import anthropic

from bizeng.costs import CLAUDE_PRICES_PER_MTOK, claude_cost_usd
from bizeng.grounding import ungrounded_facts
from bizeng.models import Debrief, Meeting
from bizeng.store import Store

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class DebriefError(RuntimeError):
    pass


@dataclass
class DebriefResult:
    debrief: Debrief
    cached: bool
    warnings: list[str]


def build_system_prompt(meeting: Meeting, english_level: str) -> str:
    template = resources.files("bizeng.prompts").joinpath("debrief.md").read_text("utf-8")
    return template.format(english_level=english_level, meeting_id=meeting.id)


def generate_debrief(
    meeting: Meeting,
    *,
    store: Store,
    client: anthropic.Anthropic,
    model: str,
    english_level: str = "A2",
) -> DebriefResult:
    existing = store.get_debrief(meeting.id)
    if existing is not None:
        return DebriefResult(existing, cached=True, warnings=[])

    source_text = meeting.as_text()
    if not source_text.strip():
        raise DebriefError("Meeting has no notes or transcript")

    response = client.beta.messages.parse(
        model=model,
        max_tokens=16000,
        system=build_system_prompt(meeting, english_level),
        messages=[{"role": "user", "content": f"Meeting title: {meeting.title}\n\n{source_text}"}],
        output_format=Debrief,
        # Server-side refusal fallback: if the model declines, the API reroutes.
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )

    if response.stop_reason == "refusal":
        raise DebriefError("Model declined to produce a debrief")
    if response.stop_reason == "max_tokens":
        raise DebriefError("Debrief was truncated (max_tokens)")
    debrief = response.parsed_output
    if debrief is None:
        raise DebriefError("Model returned no parsable debrief")
    debrief = debrief.model_copy(update={"meeting_id": meeting.id})

    store.save_meeting(meeting)
    store.save_debrief(debrief)
    usage = response.usage
    # With a fallback the response may come from another model; bill that one when priced.
    served = getattr(response, "model", None)
    used_model = served if served in CLAUDE_PRICES_PER_MTOK else model
    store.add_cost(
        meeting_id=meeting.id,
        provider="anthropic",
        model=used_model,
        units_in=usage.input_tokens,
        units_out=usage.output_tokens,
        usd=claude_cost_usd(used_model, usage.input_tokens, usage.output_tokens),
    )
    return DebriefResult(debrief, cached=False, warnings=ungrounded_facts(debrief, source_text))

