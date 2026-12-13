"""CLI called by Hermes / OpenBot.

Every command prints the message to send to the user on stdout. `--format`:
- text   : message only (default)
- hermes : message + audio path + [[audio_as_voice]] (Hermes sends it as a voice note)
- json   : {"text", "audio_path", ...} for agents that send files themselves
Diagnostics go to stderr, never meeting content (spec §10).
"""

import json
import logging
import sys
from enum import StrEnum
from pathlib import Path

import typer

from bizeng.config import Settings
from bizeng.store import Store

app = typer.Typer(help="Business English: Portuguese topics -> English practice.",
                  no_args_is_help=True)
log = logging.getLogger("bizeng")


class Fmt(StrEnum):
    text = "text"
    hermes = "hermes"
    json = "json"


def _emit(fmt: Fmt, text: str, audio: Path | None = None, **extra) -> None:
    if fmt is Fmt.json:
        typer.echo(json.dumps({"text": text, "audio_path": str(audio) if audio else None,
                               **extra}, ensure_ascii=False, indent=2))
    elif fmt is Fmt.hermes and audio:
        typer.echo(f"{text}\n\n{audio}\n[[audio_as_voice]]")
    else:
        typer.echo(text)


def _fail(fmt: Fmt, msg: str) -> None:
    log.error(msg)
    _emit(fmt, f"⚠️ {msg}", error=True)
    raise typer.Exit(1)


def _ctx() -> tuple[Settings, Store]:
    s = Settings()
    return s, Store(s.db_path)


def _backend(s: Settings):
    from bizeng.llm import make_backend

    return make_backend(s.llm_backend)


def _tts(s: Settings):
    from bizeng.elevenlabs import ElevenLabs, ElevenLabsError

    if not s.tts_enabled:
        return None
    try:
        return ElevenLabs(s.elevenlabs_api_key)
    except ElevenLabsError as e:
        log.warning("audio disabled: %s", e)
        return None


@app.callback()
def _main() -> None:
    logging.basicConfig(level=logging.INFO, stream=sys.stderr,
                        format="%(levelname)s %(message)s")


@app.command("next")
def next_lesson(
    fmt: Fmt = typer.Option(Fmt.text, "--format"),
    quiet_if_none: bool = typer.Option(False, "--quiet-if-none",
                                       help="Print nothing when there is no new file (cron)"),
) -> None:
    """Take the oldest unprocessed file in the topics folder and start a lesson."""
    from bizeng.sources.folder import FolderSource

    s, store = _ctx()
    try:
        pending = FolderSource(s.topics_dir).pending(store.debriefed_ids())
    except FileNotFoundError as e:
        _fail(fmt, str(e))
    if not pending:
        if not quiet_if_none:
            _emit(fmt, "No new topic files. Drop a .md or .vtt file in the topics folder.")
        return
    _deliver(pending[0], s, store, fmt)


@app.command("debrief")
def debrief(
    stdin: bool = typer.Option(False, "--stdin", help="Read Portuguese text from stdin"),
    text: str | None = typer.Option(None, "--text"),
    file: Path | None = typer.Option(None, "--file", help="A .md/.txt/.vtt file"),
    title: str | None = typer.Option(None, "--title"),
    fmt: Fmt = typer.Option(Fmt.text, "--format"),
) -> None:
    """Lesson from pasted text or a specific file (re-sends if already processed)."""
    from bizeng.sources.folder import load_file
    from bizeng.sources.manual import ManualSource

    if sum([stdin, text is not None, file is not None]) != 1:
        raise typer.BadParameter("Use exactly one of --stdin, --text or --file")
    s, store = _ctx()
    try:
        meeting = load_file(file) if file else ManualSource(
            sys.stdin.read() if stdin else (text or ""), title=title).latest()
    except (ValueError, OSError) as e:
        _fail(fmt, str(e))
    _deliver(meeting, s, store, fmt)


def _deliver(meeting, s: Settings, store: Store, fmt: Fmt) -> None:
    from bizeng.audio import AudioError
    from bizeng.debrief import DebriefError
    from bizeng.elevenlabs import ElevenLabsError
    from bizeng.lesson import deliver

    try:
        d = deliver(meeting, settings=s, store=store, backend=_backend(s), tts=_tts(s))
    except DebriefError as e:
        _fail(fmt, f"Could not build the lesson: {e}")
    except (ElevenLabsError, AudioError) as e:
        _fail(fmt, f"Lesson ready but audio failed: {e}")
    _emit(fmt, d.text, d.audio_path, meeting_id=d.meeting_id, cached=d.cached,
          warnings=d.warnings)


@app.command()
def reply(
    message: str = typer.Argument(..., help="What she said (transcribed) or wrote"),
    voice: bool = typer.Option(False, "--voice", help="Message came from a voice note"),
    fmt: Fmt = typer.Option(Fmt.text, "--format"),
) -> None:
    """Partner's next message in the active conversation (recast + one question)."""
    from bizeng import conversation
    from bizeng.llm import LLMError

    s, store = _ctx()
    try:
        text = conversation.reply(store, _backend(s), message=message,
                                  modality="voice" if voice else "text",
                                  model=s.model_chat, english_level=s.english_level)
    except conversation.NoActiveConversation:
        _fail(fmt, "No conversation in progress. Send /next to start a new topic.")
    except LLMError as e:
        _fail(fmt, str(e))
    _emit(fmt, text)


@app.command()
def done(fmt: Fmt = typer.Option(Fmt.text, "--format")) -> None:
    """End the conversation and give feedback (writing and/or speaking)."""
    from bizeng import conversation
    from bizeng.llm import LLMError

    s, store = _ctx()
    try:
        fb = conversation.end(store, _backend(s), model=s.model_lesson,
                              english_level=s.english_level)
    except conversation.NoActiveConversation:
        _fail(fmt, "No conversation in progress.")
    except LLMError as e:
        _fail(fmt, str(e))
    _emit(fmt, conversation.format_feedback(fb) if fb else
          "Conversation closed. No answers yet, so no feedback this time.")


@app.command()
def transcribe(audio: Path, fmt: Fmt = typer.Option(Fmt.text, "--format")) -> None:
    """Transcribe a voice note with ElevenLabs (for channels that deliver raw audio files)."""
    from bizeng.elevenlabs import ElevenLabs, ElevenLabsError

    s = Settings()
    try:
        text = ElevenLabs(s.elevenlabs_api_key).transcribe(audio)
    except (ElevenLabsError, OSError) as e:
        _fail(fmt, str(e))
    _emit(fmt, text)


@app.command()
def cost(month: str | None = typer.Option(None, help="YYYY-MM (default: current month)")) -> None:
    """Month usage by provider. claude_code = API-equivalent value, covered by your plan."""
    s, store = _ctx()
    totals = store.month_costs(month)
    billed = sum(v for k, v in totals.items() if k == "anthropic")
    out: dict[str, object] = {"by_provider_usd": totals, "billed_usd": round(billed, 4)}
    if s.monthly_budget_usd:
        out["budget_pct"] = round(100 * billed / s.monthly_budget_usd, 1)
    typer.echo(json.dumps(out, indent=2))


if __name__ == "__main__":
    app()
