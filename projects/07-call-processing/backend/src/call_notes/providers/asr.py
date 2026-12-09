import wave

import numpy as np

from call_notes.domain.errors import AppError
from call_notes.domain.validation import validate_segments
from call_notes.providers.weights import WEIGHT_SHA, weight_ready


def transcribe(path, directory, language):
    if not weight_ready(directory, full=True):
        raise AppError("whisper_unavailable", "Trọng số Whisper thiếu hoặc sai hash.", 503)
    with wave.open(str(path), "rb") as source:
        duration = source.getnframes() / source.getframerate()
        audio = (
            np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").astype(np.float32)
            / 32768.0
        )
    rms = float(np.sqrt(np.mean(audio**2)))
    if rms < 0.0001:
        return {
            "segments": [],
            "language": language,
            "engine": "whisper-base",
            "fingerprint": WEIGHT_SHA,
            "warnings": ["Âm lượng dưới ngưỡng RMS 0,0001; chưa chạy nhận dạng lời nói."],
        }
    import torch
    import whisper

    torch.set_num_threads(2)
    model = whisper.load_model(str(directory / "base.pt"), device="cpu")
    result = model.transcribe(
        audio,
        language=None if language == "auto" else language,
        task="transcribe",
        fp16=False,
        verbose=None,
        temperature=0.0,
        condition_on_previous_text=False,
        beam_size=3,
    )
    segments = []
    for raw in result["segments"]:
        text = raw["text"].strip()
        start, end = max(0, float(raw["start"])), min(duration, float(raw["end"]))
        if not text or end <= start:
            continue
        flags = []
        if raw.get("avg_logprob", 0) < -1:
            flags.append("low_logprob")
        if raw.get("no_speech_prob", 0) > 0.6:
            flags.append("possible_no_speech")
        segments.append(
            {"id": len(segments), "start": start, "end": end, "text": text, "flags": flags}
        )
    validate_segments(segments, duration)
    warnings = [
        "Mốc thời gian và câu chữ do ASR dự đoán, cần nghe lại; chưa có phân biệt người nói."
    ]
    if not segments:
        warnings.append("Whisper chưa trả được đoạn lời nói; không tự tạo bản chép thay thế.")
    return {
        "segments": segments,
        "language": result["language"],
        "engine": "whisper-base",
        "fingerprint": WEIGHT_SHA,
        "warnings": warnings,
    }
