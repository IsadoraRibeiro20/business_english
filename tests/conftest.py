from pathlib import Path
from types import SimpleNamespace

import pytest

from bizeng.llm import Usage
from bizeng.models import ActionItem, Correction, Debrief, Feedback, KeyTerm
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
        english_version="Carla asked to reduce the regression scope for sprint 14.",
        discussion_topics=["Negotiating scope with clients", "Smoke vs full regression"],
        key_terms=[KeyTerm(en="regression scope", pt="escopo de regressão",
                           example="Reduce the regression scope.")],
        questions=["Why did the client ask that?", "How would you test it?", "What is the risk?"],
        audio_script="Hello. " * 30,
        decisions=["Full regression only on payment modules."],
        action_items=[
            ActionItem(owner="Bruno", task="Update the test plan", due="sexta-feira"),
            ActionItem(owner="Isadora", task="Send the PoC proposal", due=None),
        ],
    )
    data.update(overrides)
    return Debrief(**data)


def make_feedback() -> Feedback:
    return Feedback(
        summary_en="Good conversation.",
        strengths=["Clear ideas"],
        corrections=[Correction(you_said="I have 30 years", better="I am 30 years old",
                                why_pt="Idade usa 'to be'.", channel="speaking")],
        words_to_review=["regression scope"],
    )


class FakeBackend:
    """Stands in for any LLMBackend; records calls."""

    def __init__(self, structured_outputs=None, text_outputs=None):
        self.structured_outputs = list(structured_outputs or [make_debrief()])
        self.text_outputs = list(text_outputs or ["Nice! Why do you think so?"])
        self.calls: list[dict] = []

    def _usage(self, model):
        return Usage("claude_code", model, 2_000, 1_000, 0.014)

    def structured(self, *, system, prompt, schema, model):
        self.calls.append(dict(kind="structured", system=system, prompt=prompt,
                               schema=schema, model=model))
        out = self.structured_outputs.pop(0)
        if isinstance(out, Exception):
            raise out
        return out, self._usage(model)

    def text(self, *, system, prompt, model):
        self.calls.append(dict(kind="text", system=system, prompt=prompt, model=model))
        return self.text_outputs.pop(0), self._usage(model)


class FakeTTS:
    def __init__(self):
        self.calls = 0

    def tts_mp3(self, text, voice_id, model_id, out: Path) -> int:
        import subprocess

        self.calls += 1
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=1", str(out)], check=True)
        return len(text)


@pytest.fixture
def settings(tmp_path):
    from bizeng.config import Settings

    topics = tmp_path / "temas"
    topics.mkdir()
    return Settings(_env_file=None, topics_dir=str(topics), data_dir=str(tmp_path / "data"),
                    elevenlabs_api_key="x")


def ns(**kw):
    return SimpleNamespace(**kw)
