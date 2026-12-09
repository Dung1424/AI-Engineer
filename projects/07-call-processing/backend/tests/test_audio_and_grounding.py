import copy
import io
import math
import struct
import wave

import pytest
from pydantic import ValidationError

from call_notes.config import Settings
from call_notes.domain.errors import AppError
from call_notes.domain.validation import validate_report, validate_segments
from call_notes.providers.audio import MAX_BYTES, normalize_audio


def wav_bytes(seconds=0.4, rate=8000, channels=2):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(channels)
        audio.setsampwidth(2)
        audio.setframerate(rate)
        audio.writeframes(
            b"".join(
                struct.pack("<h", int(2000 * math.sin(i / 10))) * channels
                for i in range(int(seconds * rate))
            )
        )
    return buffer.getvalue()


def test_real_ffmpeg_resamples_stereo_and_rejects_invalid_audio():
    canonical, duration = normalize_audio(wav_bytes(), Settings())
    with wave.open(io.BytesIO(canonical), "rb") as audio:
        assert (audio.getnchannels(), audio.getframerate(), audio.getsampwidth()) == (1, 16000, 2)
    assert duration == 0.4
    for payload in [b"not audio", b"", b"x" * (MAX_BYTES + 1), wav_bytes(seconds=0.1)]:
        with pytest.raises(AppError):
            normalize_audio(payload, Settings())


def test_no_silent_truncation_above_duration_limit():
    # PCM im lặng 181 giây, không cần tạo sample lời nói dài.
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(bytes(181 * 8000 * 2))
    with pytest.raises(AppError) as caught:
        normalize_audio(buffer.getvalue(), Settings())
    assert caught.value.code == "audio_too_long"


def test_upload_audio_ranges_and_safe_headers(setup):
    client, _, _ = setup
    result = client.post(
        "/api/calls/upload",
        data={"title": "Bản âm thanh kiểm thử"},
        files={"file": ("test.wav", wav_bytes(), "audio/wav")},
    )
    assert result.status_code == 201, result.text
    call_id = result.json()["call"]["id"]
    assert client.get(f"/api/calls/{call_id}").json()["transcript"] is None
    url = f"/api/calls/{call_id}/audio"
    full = client.get(url)
    partial = client.get(url, headers={"Range": "bytes=0-15"})
    assert partial.status_code == 206 and partial.content == full.content[:16]
    assert partial.headers["content-range"] == f"bytes 0-15/{len(full.content)}"
    suffix = client.get(url, headers={"Range": "bytes=-16"})
    assert suffix.status_code == 206 and suffix.content == full.content[-16:]
    for value in ["bytes=9999999-", "bytes=0-1,3-5", "bytes=-0", "bytes=" + "9" * 5000 + "-"]:
        assert client.get(url, headers={"Range": value}).status_code == 416
    assert full.headers["cache-control"] == "no-store"


@pytest.fixture
def source():
    return [
        {"id": 0, "start": 0.0, "end": 2.0, "text": "Lan sẽ gửi email vào chiều mai.", "flags": []}
    ]


@pytest.fixture
def content():
    return {
        "key_points": [],
        "decisions": [],
        "warnings": [],
        "actions": [
            {
                "text": "Lan sẽ gửi email.",
                "citations": [{"segment_id": 0, "quote": "Lan sẽ gửi email vào chiều mai."}],
                "assignee": "Lan",
                "due": "chiều mai",
            }
        ],
    }


def test_citations_require_source_id_exact_quote_and_literal_details(source, content):
    assert validate_report(content, source)["actions"][0]["assignee"] == "Lan"
    for field, value, code in [
        ("assignee", "Mai", "unsupported_detail"),
        ("due", "2026-12-10", "unsupported_detail"),
    ]:
        invalid = copy.deepcopy(content)
        invalid["actions"][0][field] = value
        with pytest.raises(AppError) as caught:
            validate_report(invalid, source)
        assert caught.value.code == code
    for field, value in [("segment_id", 9), ("quote", "Lan đã gửi email.")]:
        invalid = copy.deepcopy(content)
        invalid["actions"][0]["citations"][0][field] = value
        with pytest.raises(AppError) as caught:
            validate_report(invalid, source)
        assert caught.value.code == "invalid_citation"
    content["extra"] = "không chấp nhận"
    with pytest.raises(ValidationError):
        validate_report(content, source)


@pytest.mark.parametrize(
    "field,value", [("start", float("nan")), ("end", float("inf")), ("end", 5), ("text", " ")]
)
def test_invalid_segment_timestamps_or_empty_text_rejected(source, field, value):
    source[0][field] = value
    with pytest.raises(AppError):
        validate_segments(source, 2)


def test_only_local_ollama_urls_allowed():
    for url in [
        "https://example.com",
        "http://example.com",
        "http://user:pass@localhost",
        "http://127.0.0.1/api",
        "http://127.0.0.1?key=x",
    ]:
        with pytest.raises(ValidationError):
            Settings(ollama_url=url)
