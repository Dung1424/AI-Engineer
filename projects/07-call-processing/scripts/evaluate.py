"""Kiểm toàn luồng bằng model thật và audio giọng máy; không phải benchmark cuộc gọi thật."""

import json
import re
import tempfile
import time
import unicodedata
import uuid
from pathlib import Path

from call_notes.cli import initialize_database
from call_notes.config import BACKEND_ROOT, Settings
from call_notes.main import create_app
from fastapi.testclient import TestClient


def tokens(text):
    return re.sub(r"[^\w\s]", " ", unicodedata.normalize("NFKC", text).lower()).split()


def word_error_rate(reference, prediction):
    expected, actual = tokens(reference), tokens(prediction)
    previous = list(range(len(actual) + 1))
    for i, word in enumerate(expected, 1):
        current = [i]
        for j, other in enumerate(actual, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (word != other)))
        previous = current
    return previous[-1] / max(1, len(expected))


def require(response):
    if not response.is_success:
        raise RuntimeError(f"API {response.status_code}: {response.text}")
    return response.json()


def run_job(client, call_id, kind, provider, language):
    detail = require(client.get(f"/api/calls/{call_id}"))
    result = require(
        client.post(
            f"/api/calls/{call_id}/jobs",
            json={
                "revision": detail["revision"],
                "request_id": uuid.uuid4().hex,
                "kind": kind,
                "provider": provider,
                "language": language,
            },
        )
    )
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        detail = require(client.get(f"/api/calls/{call_id}"))
        job = next(job for job in detail["jobs"] if job["id"] == result["job_id"])
        if job["status"] == "succeeded":
            return detail, job
        if job["status"] not in {"queued", "running"}:
            raise RuntimeError(job["error_code"] + ": " + job["error_message"])
        time.sleep(0.1)
    raise RuntimeError("Tác vụ chưa hoàn tất trong giới hạn đánh giá.")


def main():
    rows = []
    with tempfile.TemporaryDirectory(prefix="call-evaluate-") as temporary:
        settings = Settings(database_path=Path(temporary) / "evaluation.sqlite3")
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            capabilities = require(client.get("/api/workspace"))["capabilities"]
            for name, language in [("vietnamese", "vi"), ("english", "en")]:
                reference = json.loads(
                    (BACKEND_ROOT / "data/samples" / f"{name}.json").read_text()
                )["reference"]
                call = require(client.post(f"/api/samples/{name}", json={}))["call"]
                initial, _ = run_job(client, call["id"], "summarize", "extractive", language)
                old_report = initial["report"]["id"]
                transcribed, asr_job = run_job(
                    client, call["id"], "transcribe", "whisper", language
                )
                assert transcribed["report"] is None
                predicted = " ".join(
                    segment["text"] for segment in transcribed["transcript"]["segments"]
                )
                expected = " ".join(segment["text"] for segment in reference["segments"])
                final, summary_job = run_job(
                    client, call["id"], "summarize", "extractive", language
                )
                historical = require(client.get(f"/api/calls/{call['id']}/reports/{old_report}"))
                assert historical["transcript"]["source"] == "reference"
                assert final["report"]["transcript_version"] == final["current_version"]
                row = {
                    "sample": name,
                    "duration_ms": call["duration_ms"],
                    "reference": expected,
                    "prediction": predicted,
                    "wer": word_error_rate(expected, predicted),
                    "asr_duration_ms": asr_job["duration_ms"],
                    "summary_duration_ms": summary_job["duration_ms"],
                    "asr_segments": len(transcribed["transcript"]["segments"]),
                    "key_points": len(final["report"]["content"]["key_points"]),
                    "actions": len(final["report"]["content"]["actions"]),
                    "historical_source_preserved": True,
                }
                rows.append(row)
                print(name, "WER:", round(row["wer"], 4), "→", predicted, flush=True)
    report = {
        "scope": "Synthetic TTS smoke set; not real phone-call benchmark",
        "capabilities": capabilities,
        "ollama_real_inference_verified": False,
        "samples": rows,
    }
    target = BACKEND_ROOT / "runtime/evaluation_report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print("Đã lưu:", target, flush=True)


if __name__ == "__main__":
    main()
