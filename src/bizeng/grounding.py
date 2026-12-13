"""Deterministic guard against invented facts (US-01, last criterion).

The LLM is told not to invent owners/dates; this check verifies it. It is
deliberately conservative: an owner or due date that does not appear
(case/accents-insensitive) in the source text is reported as ungrounded.
"""

import unicodedata

from bizeng.models import Debrief


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


def ungrounded_facts(debrief: Debrief, source_text: str) -> list[str]:
    src = _fold(source_text)
    problems: list[str] = []
    for item in debrief.action_items:
        if item.owner and _fold(item.owner) not in src:
            problems.append(f"owner not in input: {item.owner!r}")
        if item.due and _fold(item.due) not in src:
            problems.append(f"due date not in input: {item.due!r}")
    return problems
