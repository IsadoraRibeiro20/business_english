import json

import pytest
from conftest import FakeBackend, FakeTTS
from typer.testing import CliRunner

from bizeng import cli, lesson
from bizeng.sources.folder import FolderSource
from bizeng.store import Store


def test_deliver_builds_message_audio_and_opens_conversation(settings, tmp_path):
    f = tmp_path / "temas" / "lideranca.md"
    f.write_text("# Liderança\nComo dar feedback difícil.", encoding="utf-8")
    store = Store(":memory:")
    tts = FakeTTS()
    meeting = FolderSource(settings.topics_dir).latest()
    d = lesson.deliver(meeting, settings=settings, store=store, backend=FakeBackend(), tts=tts)
    assert d.audio_path.suffix == ".ogg" and d.audio_path.exists() and d.audio_path.is_absolute()
    assert not d.audio_path.with_suffix(".mp3").exists()
    assert "Key terms" in d.text and "/done" in d.text and "Why did the client" in d.text
    assert store.active_session()[1] == meeting.id
    # second delivery: no new LLM call, no new TTS call
    backend2 = FakeBackend(structured_outputs=[])
    d2 = lesson.deliver(meeting, settings=settings, store=store, backend=backend2, tts=tts)
    assert d2.cached and tts.calls == 1 and backend2.calls == []


def test_no_audio_when_tts_disabled(settings, tmp_path):
    settings.tts_enabled = False
    (tmp_path / "temas" / "a.md").write_text("texto", encoding="utf-8")
    meeting = FolderSource(settings.topics_dir).latest()
    d = lesson.deliver(meeting, settings=settings, store=Store(":memory:"),
                       backend=FakeBackend(), tts=FakeTTS())
    assert d.audio_path is None


@pytest.fixture
def cli_env(settings, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TOPICS_DIR", settings.topics_dir)
    monkeypatch.setenv("DATA_DIR", settings.data_dir)
    monkeypatch.setenv("ELEVENLABS_API_KEY", "x")
    backend = FakeBackend()
    monkeypatch.setattr(cli, "_backend", lambda s: backend)
    monkeypatch.setattr(cli, "_tts", lambda s: FakeTTS())
    return backend


def test_cli_next_hermes_format_then_quiet_when_nothing_new(cli_env, settings, tmp_path):
    (tmp_path / "temas" / "t.md").write_text("tema", encoding="utf-8")
    r = CliRunner().invoke(cli.app, ["next", "--format", "hermes"])
    assert r.exit_code == 0, r.output
    lines = r.stdout.strip().splitlines()
    assert lines[-1] == "[[audio_as_voice]]" and lines[-2].endswith(".ogg")
    r2 = CliRunner().invoke(cli.app, ["next", "--quiet-if-none"])
    assert r2.exit_code == 0 and r2.stdout == ""


def test_cli_full_conversation_json(cli_env, settings, tmp_path, monkeypatch):
    from conftest import make_feedback

    (tmp_path / "temas" / "t.md").write_text("tema", encoding="utf-8")
    cli_env.structured_outputs.append(make_feedback())
    run = CliRunner()
    out = json.loads(run.invoke(cli.app, ["next", "--format", "json"]).stdout)
    assert out["audio_path"].endswith(".ogg") and out["cached"] is False
    r = run.invoke(cli.app, ["reply", "I think client want less test", "--voice"])
    assert r.exit_code == 0 and "Why do you think" in r.stdout
    r = run.invoke(cli.app, ["done"])
    assert r.exit_code == 0 and "Feedback" in r.stdout and "Better" in r.stdout
    r = run.invoke(cli.app, ["reply", "hello"])
    assert r.exit_code == 1 and "No conversation" in r.stdout


def test_cli_next_missing_folder_fails_cleanly(cli_env, monkeypatch, tmp_path):
    monkeypatch.setenv("TOPICS_DIR", str(tmp_path / "nope"))
    r = CliRunner().invoke(cli.app, ["next"])
    assert r.exit_code == 1 and "not found" in r.stdout


def test_cli_debrief_file(cli_env, tmp_path):
    p = tmp_path / "x.vtt"
    p.write_text("WEBVTT\n\n00:00.000 --> 00:01.000\n<v Ana>Olá</v>\n", encoding="utf-8")
    r = CliRunner().invoke(cli.app, ["debrief", "--file", str(p)])
    assert r.exit_code == 0, r.output
