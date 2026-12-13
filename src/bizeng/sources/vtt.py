"""Minimal WebVTT parser (Teams / Zoom / Granola exports).

Keeps speaker names from `<v Name>` voice tags; drops headers, NOTE/STYLE blocks,
cue ids, timestamps and inline tags.
"""

import re

from bizeng.models import Segment

_TS = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{3})\s*-->")
_VOICE = re.compile(r"<v(?:\.[^ >]*)?\s+([^>]+)>")
_TAG = re.compile(r"</?[^>]+>")


def _seconds(m: re.Match) -> float:
    h, mnt, s, ms = m.groups()
    return int(h or 0) * 3600 + int(mnt) * 60 + int(s) + int(ms) / 1000


def parse_vtt(text: str) -> list[Segment]:
    segments: list[Segment] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if not lines or lines[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        ts_idx = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if ts_idx is None:
            continue
        ts = _TS.search(lines[ts_idx])
        payload = " ".join(lines[ts_idx + 1 :])
        voice = _VOICE.search(payload)
        speaker = voice.group(1).strip() if voice else None
        clean = " ".join(_TAG.sub("", payload).split())
        if not clean:
            continue
        if speaker is None and ":" in clean[:40]:  # "Name: text" style
            name, rest = clean.split(":", 1)
            if 0 < len(name.split()) <= 4:
                speaker, clean = name.strip(), rest.strip()
        seg = Segment(speaker=speaker, text=clean, start=_seconds(ts) if ts else None)
        if segments and segments[-1].speaker == seg.speaker and seg.speaker is not None:
            segments[-1].text += " " + seg.text  # merge consecutive cues of one speaker
        else:
            segments.append(seg)
    return segments
