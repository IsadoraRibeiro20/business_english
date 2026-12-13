import pytest

from bizeng.sources.manual import ManualSource, meeting_id_for


def test_same_text_same_id_ignoring_whitespace():
    assert meeting_id_for("a  b\nc") == meeting_id_for(" a b c ")


def test_different_text_different_id():
    assert meeting_id_for("a") != meeting_id_for("b")


def test_latest_builds_manual_meeting(meeting_text):
    m = ManualSource(meeting_text).latest()
    assert m.source == "manual"
    assert m.title.startswith("Alinhamento semanal")
    assert m.notes_md and "Bruno" in m.notes_md


def test_empty_text_rejected():
    with pytest.raises(ValueError):
        ManualSource("   ")
