from conftest import FakeBackend, make_debrief

from bizeng.debrief import DebriefError, generate_debrief
from bizeng.grounding import ungrounded_facts
from bizeng.llm import LLMError
from bizeng.models import ActionItem
from bizeng.sources.manual import ManualSource


def _run(text, store, backend):
    meeting = ManualSource(text).latest()
    return meeting, generate_debrief(meeting, store=store, backend=backend,
                                     model="sonnet", english_level="A2")


def test_generates_lesson_and_records_usage(meeting_text, store):
    backend = FakeBackend()
    meeting, res = _run(meeting_text, store, backend)
    assert not res.cached
    assert res.debrief.meeting_id == meeting.id  # pipeline owns the id, not the LLM
    assert store.cost_count() == 1
    call = backend.calls[0]
    assert call["model"] == "sonnet" and "CEFR level A2" in call["system"]
    assert "Bruno" in call["prompt"]


def test_us03_idempotent_second_call_costs_nothing(meeting_text, store):
    backend = FakeBackend()
    _run(meeting_text, store, backend)
    _, res2 = _run(meeting_text, store, backend)
    assert res2.cached and len(backend.calls) == 1 and store.cost_count() == 1


def test_llm_error_becomes_debrief_error_and_saves_nothing(meeting_text, store):
    import pytest

    with pytest.raises(DebriefError):
        _run(meeting_text, store, FakeBackend(structured_outputs=[LLMError("refused")]))
    assert store.cost_count() == 0 and store.debriefed_ids() == set()


def test_us01_grounded_lesson_has_no_warnings(meeting_text, store):
    _, res = _run(meeting_text, store, FakeBackend())
    assert res.warnings == []


def test_us01_invented_owner_and_date_are_flagged(meeting_text):
    d = make_debrief(action_items=[
        ActionItem(owner="Marcos", task="Review", due="2026-12-20"),
        ActionItem(owner="carla", task="Approve", due="Sexta-Feira"),
    ])
    assert ungrounded_facts(d, meeting_text) == [
        "owner not in input: 'Marcos'", "due date not in input: '2026-12-20'"]


def test_grounding_ignores_accents():
    d = make_debrief(action_items=[ActionItem(owner="Joao", task="x")])
    assert ungrounded_facts(d, "João vai revisar") == []
