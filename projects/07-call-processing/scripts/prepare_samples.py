"""Tạo audio tổng hợp từ câu tự viết qua gTTS/Google (cần mạng khi tái tạo mẫu); không phải cuộc gọi thật."""

import io
import json
import subprocess
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = [
    {
        "id": "vietnamese",
        "title": "Hỏi trạng thái đơn hàng · giọng máy tiếng Việt",
        "language": "vi",
        "lines": [
            "Xin chào, tôi muốn kiểm tra đơn hàng đã đặt hôm qua.",
            "Vâng, tôi sẽ kiểm tra mã vận đơn và gửi thông tin qua email.",
            "Chúng ta thống nhất gọi lại vào chiều mai. Cảm ơn bạn.",
        ],
    },
    {
        "id": "english",
        "title": "Theo dõi giao hàng · giọng máy tiếng Anh",
        "language": "en",
        "lines": [
            "Hello, I would like to check the delivery status of my order.",
            "I will check the tracking number and send you an email.",
            "We agreed to call again tomorrow afternoon. Thank you.",
        ],
    },
]


def main():
    import numpy as np
    from gtts import gTTS

    directory = ROOT / "backend/data/samples"
    directory.mkdir(parents=True, exist_ok=True)
    for sample in SAMPLES:
        pcm, segments = bytearray(), []
        with tempfile.TemporaryDirectory(prefix="call-sample-") as temporary:
            for index, text in enumerate(sample["lines"]):
                mp3, wav = (
                    Path(temporary) / f"line-{index}.mp3",
                    Path(temporary) / f"line-{index}.wav",
                )
                gTTS(text, lang=sample["language"], timeout=(10, 30)).save(str(mp3))
                subprocess.run(
                    [
                        "ffmpeg",
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-nostdin",
                        "-i",
                        str(mp3),
                        "-ac",
                        "1",
                        "-ar",
                        "16000",
                        "-c:a",
                        "pcm_s16le",
                        str(wav),
                    ],
                    check=True,
                )
                with wave.open(str(wav), "rb") as source:
                    frames = source.readframes(source.getnframes())
                if (
                    len(frames) < 16000
                    or np.abs(np.frombuffer(frames, dtype="<i2").astype(float)).mean() < 10
                ):
                    raise ValueError("TTS chưa sinh được giọng nói; không xuất fixture im lặng.")
                start = len(pcm) / 32000
                pcm.extend(frames)
                end = len(pcm) / 32000
                segments.append(
                    {
                        "id": index,
                        "start": round(start, 4),
                        "end": round(end, 4),
                        "text": text,
                        "flags": [],
                    }
                )
                pcm.extend(b"\0" * 9600)
        output = io.BytesIO()
        with wave.open(output, "wb") as target:
            target.setnchannels(1)
            target.setsampwidth(2)
            target.setframerate(16000)
            target.writeframes(bytes(pcm))
        (directory / (sample["id"] + ".wav")).write_bytes(output.getvalue())
        reference = {
            "segments": segments,
            "language": sample["language"],
            "engine": "reference-gtts",
            "fingerprint": "self-authored-gtts-v1",
            "warnings": [
                "Bản chép tham chiếu của audio tổng hợp qua gTTS/Google, chưa phải kết quả Whisper."
            ],
        }
        (directory / (sample["id"] + ".json")).write_text(
            json.dumps(
                {"id": sample["id"], "title": sample["title"], "reference": reference},
                ensure_ascii=False,
                indent=2,
            )
        )
        print("Đã tạo mẫu", sample["id"], round(len(pcm) / 32000, 2), "giây", flush=True)


if __name__ == "__main__":
    main()
