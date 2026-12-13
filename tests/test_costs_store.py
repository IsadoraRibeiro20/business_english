import pytest
from conftest import make_debrief

from bizeng.costs import claude_cost_usd


def test_claude_cost_sonnet():
    # 1M in * $2 + 1M out * $10
    assert claude_cost_usd("claude-sonnet-5-5", 1_000_000, 1_000_000) == pytest.approx(12.0)


def test_unknown_model_raises():
    with pytest.raises(ValueError):
        claude_cost_usd("gpt-whatever", 1, 1)


def test_store_debrief_roundtrip(store):
    d = make_debrief(meeting_id="m1")
    store.save_debrief(d)
    assert store.get_debrief("m1") == d
    assert store.get_debrief("nope") is None


def test_month_costs_grouped_by_provider(store):
    for provider, usd in [("anthropic", 0.5), ("anthropic", 0.25), ("elevenlabs", 1)]:
        store.add_cost(meeting_id="m1", provider=provider, model="x",
                       units_in=1, units_out=0, usd=usd)
    assert store.month_costs() == {"anthropic": 0.75, "elevenlabs": 1}
    assert store.month_costs("1999-01") == {}
