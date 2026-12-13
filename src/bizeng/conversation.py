"""Practice conversation (F3): short recast replies; feedback only when it ends."""

from bizeng.debrief import load_prompt
from bizeng.llm import LLMBackend
from bizeng.models import Debrief, Feedback
from bizeng.store import Store


class NoActiveConversation(RuntimeError):
    pass


def lesson_context(d: Debrief) -> str:
    lines = [f"Title: {d.title_en}", f"Context: {d.context}", "Questions:"]
    lines += [f"- {q}" for q in d.questions]
    lines += ["Discussion topics:"] + [f"- {t}" for t in d.discussion_topics]
    lines += ["Key terms: " + ", ".join(k.en for k in d.key_terms)]
    return "\n".join(lines)


def _transcript(store: Store, session_id: int) -> str:
    out = []
    for t in store.turns(session_id):
        who = "Isadora" if t["role"] == "user" else "Partner"
        tag = f" [{t['modality']}]" if t["role"] == "user" else ""
        out.append(f"{who}{tag}: {t['text']}")
    return "\n".join(out)


def _active(store: Store) -> tuple[int, Debrief]:
    active = store.active_session()
    if active is None:
        raise NoActiveConversation("No conversation in progress")
    session_id, meeting_id = active
    lesson = store.get_debrief(meeting_id)
    if lesson is None:
        raise NoActiveConversation("Conversation has no lesson")
    return session_id, lesson


def start(store: Store, lesson: Debrief) -> tuple[int, str]:
    """Open a conversation; the opening message is the lesson's first question."""
    session_id = store.start_session(lesson.meeting_id)
    opening = lesson.questions[0]
    store.add_turn(session_id, "partner", opening)
    return session_id, opening


def reply(store: Store, backend: LLMBackend, *, message: str, modality: str, model: str,
          english_level: str) -> str:
    session_id, lesson = _active(store)
    store.add_turn(session_id, "user", message.strip(), modality)
    system = load_prompt("partner").format(english_level=english_level,
                                           lesson=lesson_context(lesson))
    text, usage = backend.text(
        system=system,
        prompt="Conversation so far:\n" + _transcript(store, session_id)
               + "\n\nWrite the partner's next message.",
        model=model,
    )
    store.add_turn(session_id, "partner", text)
    store.add_cost(meeting_id=lesson.meeting_id, provider=usage.provider, model=usage.model,
                   units_in=usage.input_tokens, units_out=usage.output_tokens, usd=usage.usd)
    return text


def end(store: Store, backend: LLMBackend, *, model: str, english_level: str) -> Feedback | None:
    """Close the conversation. Returns None when she never answered (nothing to assess)."""
    session_id, lesson = _active(store)
    if not any(t["role"] == "user" for t in store.turns(session_id)):
        store.end_session(session_id, lesson.meeting_id, None)
        return None
    system = load_prompt("feedback").format(english_level=english_level,
                                            lesson=lesson_context(lesson))
    fb, usage = backend.structured(
        system=system, prompt="Conversation:\n" + _transcript(store, session_id),
        schema=Feedback, model=model,
    )
    store.end_session(session_id, lesson.meeting_id, fb)
    store.add_cost(meeting_id=lesson.meeting_id, provider=usage.provider, model=usage.model,
                   units_in=usage.input_tokens, units_out=usage.output_tokens, usd=usage.usd)
    return fb


def format_feedback(fb: Feedback) -> str:
    parts = [f"📝 *Feedback*\n{fb.summary_en}"]
    if fb.strengths:
        parts.append("✅ " + "\n✅ ".join(fb.strengths))
    for c in fb.corrections:
        icon = "🗣️" if c.channel == "speaking" else "✍️"
        parts.append(f"{icon} You said: \"{c.you_said}\"\n→ Better: \"{c.better}\"\n({c.why_pt})")
    if fb.words_to_review:
        parts.append("📚 Review: " + ", ".join(fb.words_to_review))
    return "\n\n".join(parts)
