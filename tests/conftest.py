from pathlib import Path
from types import SimpleNamespace

import pytest

from bizeng.models import ActionItem, Debrief, KeyTerm
from bizeng.store import Store

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def meeting_text() -> str:
    return (FIXTURES / "meeting_ficticia.md").read_text("utf-8")


@pytest.fixture
def store() -> Store:
    return Store(":memory:")


def make_debrief(**overrides) -> Debrief:
    data = dict(
        meeting_id="ignored-by-pipeline",
        title_en="Weekly sync - Project Atlas",
        context="The client asked to reduce the regression scope.",
        decisions=["Full regression only on payment modules."],
        action_items=[
            ActionItem(owner="Bruno", task="Update the test plan", due="sexta-feira"),
            ActionItem(owner="Isadora", task="Send the PoC proposal", due=None),
        ],
        key_terms=[KeyTerm(en="regression scope", pt="escopo de regressão",
                           example="Reduce the regression scope.")],
        your_lines=[],
        questions=["Why?", "How?", "What next?"],
        audio_script="Hello. " * 100,
    )
    data.update(overrides)
    return Debrief(**data)


class FakeMessages:
    """Stands in for client.beta.messages; records calls."""

    def __init__(self, debrief: Debrief | None, stop_reason: str = "end_turn",
                 model: str = "claude-sonnet-5-5"):
        self.calls: list[dict] = []
        self._debrief, self._stop, self._model = debrief, stop_reason, model

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            parsed_output=self._debrief,
            stop_reason=self._stop,
            model=self._model,
            usage=SimpleNamespace(input_tokens=2_000, output_tokens=1_000),
        )


class FakeClient:
    def __init__(self, messages: FakeMessages):
        self.beta = SimpleNamespace(messages=messages)


@pytest.fixture
def fake_client_factory():
    def _make(debrief=None, **kw):
        msgs = FakeMessages(debrief if debrief is not None else make_debrief(), **kw)
        return FakeClient(msgs), msgs
    return _make
