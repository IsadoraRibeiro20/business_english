import pytest
from conftest import make_debrief

from bizeng.debrief import FALLBACK_BETA, DebriefError, generate_debrief
from bizeng.grounding import ungrounded_facts
from bizeng.models import ActionItem
from bizeng.sources.manual import ManualSource


def _run(meeting_text, store, client):
    meeting = ManualSource(meeting_text).latest()
    return meeting, generate_debrief(meeting, store=store, client=client,
                                     model="claude-sonnet-5-5", english_level="A2")


def test_generates_validated_debrief_and_records_cost(meeting_text, store, fake_client_factory):
    client, msgs = fake_client_factory()
    meeting, res = _run(meeting_text, store, client)
    assert not res.cached
    assert res.debrief.meeting_id == meeting.id  # pipeline owns the id, not the LLM
    assert len(res.debrief.questions) == 3
    assert store.cost_count() == 1
    # 2k in * $2/M + 1k out * $10/M
    assert store.month_costs()["anthropic"] == pytest.approx(0.014)


def test_request_shape(meeting_text, store, fake_client_factory):
    client, msgs = fake_client_factory()
    _run(meeting_text, store, client)
    call = msgs.calls[0]
    assert call["model"] == "claude-sonnet-5-5"
    assert "CEFR level A2" in call["system"]
    assert FALLBACK_BETA in call["betas"] and call["fallbacks"] == "default"
    assert "Bruno" in call["messages"][0]["content"]


def test_us03_idempotent_second_call_costs_nothing(meeting_text, store, fake_client_factory):
    client, msgs = fake_client_factory()
    _run(meeting_text, store, client)
    _, res2 = _run(meeting_text, store, client)
    assert res2.cached
    assert len(msgs.calls) == 1
    assert store.cost_count() == 1


def test_refusal_raises_and_saves_nothing(meeting_text, store, fake_client_factory):
    client, _ = fake_client_factory(stop_reason="refusal")
    with pytest.raises(DebriefError):
        _run(meeting_text, store, client)
    assert store.cost_count() == 0


def test_truncation_raises(meeting_text, store, fake_client_factory):
    client, _ = fake_client_factory(stop_reason="max_tokens")
    with pytest.raises(DebriefError):
        _run(meeting_text, store, client)


def test_us01_grounded_debrief_has_no_warnings(meeting_text, store, fake_client_factory):
    client, _ = fake_client_factory()
    _, res = _run(meeting_text, store, client)
    assert res.warnings == []


def test_us01_invented_owner_and_date_are_flagged(meeting_text):
    d = make_debrief(action_items=[
        ActionItem(owner="Marcos", task="Review", due="2026-12-20"),
        ActionItem(owner="carla", task="Approve", due="Sexta-Feira"),  # case-insensitive ok
    ])
    problems = ungrounded_facts(d, meeting_text)
    assert problems == ["owner not in input: 'Marcos'", "due date not in input: '2026-12-20'"]


def test_grounding_ignores_accents():
    d = make_debrief(action_items=[ActionItem(owner="Joao", task="x")])
    assert ungrounded_facts(d, "João vai revisar") == []
