"""ElevenLabs REST: text-to-speech (lesson audio) and speech-to-text (her voice notes).

Uses the plan's API key (Starter includes API access; usage spends plan credits).
VALIDAR: credit cost per character for each model (Flash models may cost less per char);
speech-to-text model id `scribe_v1` and its credit cost on the Starter plan.
"""

from pathlib import Path

import httpx

API = "https://api.elevenlabs.io/v1"


class ElevenLabsError(RuntimeError):
    pass


class ElevenLabs:
    def __init__(self, api_key: str, client: httpx.Client | None = None):
        if not api_key:
            raise ElevenLabsError("ELEVENLABS_API_KEY is not set")
        self.client = client or httpx.Client(timeout=120)
        self.headers = {"xi-api-key": api_key}

    def tts_mp3(self, text: str, voice_id: str, model_id: str, out: Path) -> int:
        """Write mp3 to `out`; returns the number of characters sent (billing unit)."""
        r = self.client.post(
            f"{API}/text-to-speech/{voice_id}",
            params={"output_format": "mp3_44100_128"},
            headers=self.headers,
            json={"text": text, "model_id": model_id},
        )
        if r.status_code != 200:
            raise ElevenLabsError(f"TTS failed: HTTP {r.status_code} {r.text[:200]}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(r.content)
        return len(text)

    def transcribe(self, audio: Path, model_id: str = "scribe_v1",
                   language_code: str | None = None) -> str:
        data = {"model_id": model_id}
        if language_code:
            data["language_code"] = language_code
        with audio.open("rb") as f:
            r = self.client.post(f"{API}/speech-to-text", headers=self.headers, data=data,
                                 files={"file": (audio.name, f)})
        if r.status_code != 200:
            raise ElevenLabsError(f"STT failed: HTTP {r.status_code} {r.text[:200]}")
        return str(r.json().get("text", "")).strip()
