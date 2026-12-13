"""End-to-end: next topic file -> English lesson -> voice note -> conversation opened."""

import logging
from dataclasses import dataclass
from pathlib import Path

from bizeng import conversation
from bizeng.audio import to_ogg_opus
from bizeng.config import Settings
from bizeng.debrief import generate_debrief
from bizeng.elevenlabs import ElevenLabs
from bizeng.llm import LLMBackend
from bizeng.models import Debrief, Meeting
from bizeng.store import Store

log = logging.getLogger("bizeng")


@dataclass
class Delivery:
    meeting_id: str
    text: str
    audio_path: Path | None
    cached: bool
    warnings: list[str]


def render_message(d: Debrief, opening: str) -> str:
    terms = "\n".join(f"• *{k.en}* — {k.pt}" for k in d.key_terms)
    topics = "\n".join(f"• {t}" for t in d.discussion_topics)
    return (
        f"🎧 *{d.title_en}*\n{d.context}\n\n"
        f"📄 *In English*\n{d.english_version}\n\n"
        f"📚 *Key terms*\n{terms}\n\n"
        f"💬 *Let's talk about*\n{topics}\n\n"
        f"❓ {opening}\n\n"
        "_Reply by voice or text. Send /done when you want to finish and get feedback._"
    )


def make_audio(d: Debrief, settings: Settings, store: Store, tts: ElevenLabs | None) -> Path | None:
    """Idempotent: an existing .ogg for this lesson is reused (no credits spent)."""
    if not settings.tts_enabled or tts is None:
        return None
    ogg = (settings.audio_dir / f"{d.meeting_id}.ogg").resolve()
    if ogg.exists():
        return ogg
    mp3 = ogg.with_suffix(".mp3")
    chars = tts.tts_mp3(d.audio_script, settings.elevenlabs_voice_id,
                        settings.elevenlabs_model_id, mp3)
    to_ogg_opus(mp3, ogg)
    mp3.unlink(missing_ok=True)
    store.add_cost(meeting_id=d.meeting_id, provider="elevenlabs",
                   model=settings.elevenlabs_model_id, units_in=chars, units_out=0, usd=0.0)
    return ogg


def deliver(meeting: Meeting, *, settings: Settings, store: Store, backend: LLMBackend,
            tts: ElevenLabs | None) -> Delivery:
    res = generate_debrief(meeting, store=store, backend=backend, model=settings.model_lesson,
                           english_level=settings.english_level)
    audio = make_audio(res.debrief, settings, store, tts)
    _, opening = conversation.start(store, res.debrief)
    log.info("lesson meeting_id=%s cached=%s audio=%s", meeting.id, res.cached, bool(audio))
    return Delivery(meeting.id, render_message(res.debrief, opening), audio, res.cached,
                    res.warnings)
