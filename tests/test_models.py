import pytest
from conftest import make_debrief
from pydantic import ValidationError

from bizeng.models import ActionItem, Debrief


def test_debrief_requires_exactly_three_questions():
    with pytest.raises(ValidationError):
        make_debrief(questions=["only one"])
    with pytest.raises(ValidationError):
        make_debrief(questions=["1", "2", "3", "4"])


def test_debrief_requires_discussion_topics():
    with pytest.raises(ValidationError):
        make_debrief(discussion_topics=["just one"])


def test_meeting_fields_default_empty_for_topic_files():
    d = make_debrief()
    data = d.model_dump(exclude={"decisions", "action_items", "your_lines"})
    lean = Debrief(**data)
    assert lean.decisions == [] and lean.action_items == [] and lean.your_lines == []


def test_debrief_roundtrips_json():
    d = make_debrief()
    assert Debrief.model_validate_json(d.model_dump_json()) == d


def test_action_item_owner_and_due_may_be_null():
    assert ActionItem(task="x").owner is None
