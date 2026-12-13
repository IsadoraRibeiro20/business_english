import pytest
from conftest import FakeBackend, make_debrief, make_feedback

from bizeng import conversation


@pytest.fixture
def lesson(store):
    d = make_debrief(meeting_id="m1")
    from datetime import UTC, datetime

    from bizeng.models import Meeting
    store.save_meeting(Meeting(id="m1", title="t", started_at=datetime.now(UTC),
                               notes_md="x", source="folder"))
    store.save_debrief(d)
    return d


def test_start_opens_with_first_question(store, lesson):
    _, opening = conversation.start(store, lesson)
    assert opening == lesson.questions[0]
    assert store.active_session() is not None


def test_reply_records_turns_with_modality_and_sends_history(store, lesson):
    conversation.start(store, lesson)
    backend = FakeBackend(text_outputs=["Yes, the client wanted a smaller scope. Why?"])
    out = conversation.reply(store, backend, message="client want less tests",
                             modality="voice", model="haiku", english_level="A2")
    assert out.startswith("Yes")
    call = backend.calls[0]
    assert call["model"] == "haiku" and "Isadora [voice]: client want less tests" in call["prompt"]
    assert "regression scope" in call["system"]  # lesson context reaches the partner
    session_id, _ = store.active_session()
    assert [t["role"] for t in store.turns(session_id)] == ["partner", "user", "partner"]


def test_reply_without_conversation_raises(store):
    with pytest.raises(conversation.NoActiveConversation):
        conversation.reply(store, FakeBackend(), message="hi", modality="text",
                           model="m", english_level="A2")


def test_feedback_only_at_end_and_corrections_saved(store, lesson):
    conversation.start(store, lesson)
    backend = FakeBackend(structured_outputs=[make_feedback()])
    conversation.reply(store, backend, message="I have 30 years", modality="voice",
                       model="m", english_level="A2")
    assert all(c["kind"] == "text" for c in backend.calls)  # no feedback during the chat
    fb = conversation.end(store, backend, model="sonnet", english_level="A2")
    assert fb.corrections[0].channel == "speaking"
    assert store.active_session() is None
    rows = store.conn.execute("SELECT you_said, meeting_id FROM corrections").fetchall()
    assert [tuple(r) for r in rows] == [("I have 30 years", "m1")]
    text = conversation.format_feedback(fb)
    assert "I am 30 years old" in text and "🗣️" in text


def test_end_without_answers_gives_no_feedback_and_no_llm_call(store, lesson):
    conversation.start(store, lesson)
    backend = FakeBackend()
    assert conversation.end(store, backend, model="m", english_level="A2") is None
    assert backend.calls == [] and store.active_session() is None


def test_new_conversation_closes_previous(store, lesson):
    first, _ = conversation.start(store, lesson)
    second, _ = conversation.start(store, lesson)
    assert store.active_session()[0] == second != first
