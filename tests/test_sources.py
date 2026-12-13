import os
import time

import pytest

from bizeng.sources.folder import FolderSource, load_file
from bizeng.sources.vtt import parse_vtt

VTT = """WEBVTT

NOTE fictitious

1
00:00:01.000 --> 00:00:04.000
<v Isadora Exemplo>Bom dia, vamos falar do escopo.</v>

2
00:00:04.500 --> 00:00:06.000
<v Isadora Exemplo>Precisamos reduzir a regressão.</v>

3
00:01:02.250 --> 00:01:05.000
<v Bruno>Concordo, mas o risco aumenta.</v>
"""


def test_vtt_keeps_speakers_merges_cues_and_drops_timestamps():
    segs = parse_vtt(VTT)
    assert [s.speaker for s in segs] == ["Isadora Exemplo", "Bruno"]
    assert segs[0].text == "Bom dia, vamos falar do escopo. Precisamos reduzir a regressão."
    assert segs[1].start == pytest.approx(62.25)
    assert "-->" not in segs[0].text


def test_vtt_without_voice_tags_uses_name_colon():
    segs = parse_vtt("WEBVTT\n\n00:00.000 --> 00:02.000\nCarla: Tudo certo.\n")
    assert segs[0].speaker == "Carla" and segs[0].text == "Tudo certo."


def test_vtt_plain_text_cue():
    segs = parse_vtt("WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nTexto simples aqui\n")
    assert segs[0].speaker is None and segs[0].text == "Texto simples aqui"


def _write(folder, name, content, mtime):
    p = folder / name
    p.write_text(content, encoding="utf-8")
    os.utime(p, (mtime, mtime))
    return p


def test_folder_lists_md_and_vtt_oldest_first_and_skips_others(tmp_path):
    now = time.time()
    _write(tmp_path, "b_tema.md", "# Liderança\nComo dar feedback.", now - 10)
    _write(tmp_path, "a_reuniao.vtt", VTT, now - 100)
    _write(tmp_path, "ignore.pdf", "x", now)
    _write(tmp_path, "vazio.md", "   ", now)
    items = FolderSource(tmp_path).all()
    assert [m.title for m in items] == ["a reuniao", "b tema"]
    assert items[0].transcript and items[0].attendees == ["Bruno", "Isadora Exemplo"]
    assert items[1].notes_md.startswith("# Liderança")


def test_folder_pending_excludes_processed(tmp_path):
    _write(tmp_path, "x.md", "um", time.time() - 5)
    _write(tmp_path, "y.md", "dois", time.time())
    src = FolderSource(tmp_path)
    first = src.all()[0]
    assert [m.title for m in src.pending({first.id})] == ["y"]


def test_same_content_renamed_keeps_id(tmp_path):
    a = load_file(_write(tmp_path, "a.md", "mesmo texto", time.time()))
    b = load_file(_write(tmp_path, "b.md", "mesmo  texto\n", time.time()))
    assert a.id == b.id


def test_missing_folder_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        FolderSource(tmp_path / "nope").all()
