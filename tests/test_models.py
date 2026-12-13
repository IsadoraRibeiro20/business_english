import pytest
from conftest import make_debrief
from pydantic import ValidationError


def test_debrief_requires_exactly_three_questions():
    with pytest.raises(ValidationError):
        make_debrief(questions=["only one"])
    with pytest.raises(ValidationError):
        make_debrief(questions=["1", "2", "3", "4"])


def test_debrief_roundtrips_json():
    d = make_debrief()
    from bizeng.models import Debrief
    assert Debrief.model_validate_json(d.model_dump_json()) == d


def test_action_item_owner_and_due_may_be_null():
    from bizeng.models import ActionItem
    assert ActionItem(task="x").owner is None
