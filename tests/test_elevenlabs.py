import httpx
import pytest

from bizeng.elevenlabs import ElevenLabs, ElevenLabsError


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_tts_posts_text_and_model_and_writes_mp3(tmp_path):
    seen = {}

    def handler(req: httpx.Request):
        seen.update(url=str(req.url), key=req.headers["xi-api-key"], body=req.content)
        return httpx.Response(200, content=b"MP3DATA")

    out = tmp_path / "a" / "x.mp3"
    el = ElevenLabs("k", _client(handler))
    chars = el.tts_mp3("Hello there", "VOICE", "eleven_flash_v2_5", out)
    assert chars == 11 and out.read_bytes() == b"MP3DATA"
    assert "/text-to-speech/VOICE" in seen["url"] and "output_format=mp3_44100_128" in seen["url"]
    assert seen["key"] == "k" and b"eleven_flash_v2_5" in seen["body"]


def test_tts_http_error_raises(tmp_path):
    el = ElevenLabs("k", _client(lambda r: httpx.Response(401, text="bad key")))
    with pytest.raises(ElevenLabsError, match="401"):
        el.tts_mp3("x", "v", "m", tmp_path / "x.mp3")


def test_transcribe_returns_text(tmp_path):
    f = tmp_path / "v.ogg"
    f.write_bytes(b"OGG")

    def handler(req):
        assert req.url.path.endswith("/speech-to-text") and b"scribe_v1" in req.content
        return httpx.Response(200, json={"text": " I think the scope is too big. "})

    assert ElevenLabs("k", _client(handler)).transcribe(f) == "I think the scope is too big."


def test_missing_key_raises():
    with pytest.raises(ElevenLabsError):
        ElevenLabs("")
