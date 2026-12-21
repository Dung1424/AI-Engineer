"""Kiểm toàn luồng bằng model thật (Cloudflare Whisper + Cloudflare LLM) trên bộ mẫu."""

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


def authenticate(client):
    me = require(client.get("/api/auth/me"))
    client.headers["X-CSRF-Token"] = me["csrf_token"]
    reg = require(
        client.post(
            "/api/auth/register",
            json={
                "email": "eval@may.vn",
                "name": "Evaluation Runner",
                "password": "EvalPassword123!",
            },
        )
    )
    client.headers["X-CSRF-Token"] = reg["csrf_token"]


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
        settings = Settings(
            database_path=Path(temporary) / "evaluation.sqlite3", auto_process_uploads=False
        )
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            authenticate(client)
            capabilities = require(client.get("/api/workspace"))["capabilities"]
            if not capabilities.get("cloudflare", {}).get("ready"):
                raise SystemExit("Cần cấu hình CALL_CLOUDFLARE_* trong backend/.env để đánh giá.")
            for name, language in [
                ("vietnamese", "vi"),
                ("vietnamese_escalation", "vi"),
                ("english", "en"),
            ]:
                reference = json.loads(
                    (BACKEND_ROOT / "data/samples" / f"{name}.json").read_text()
                )["reference"]
                call = require(client.post(f"/api/samples/{name}", json={}))["call"]
                expected = " ".join(segment["text"] for segment in reference["segments"])

                asr, asr_job = run_job(
                    client, call["id"], "transcribe", "cloudflare_whisper", language
                )
                predicted = " ".join(segment["text"] for segment in asr["transcript"]["segments"])
                final, llm_job = run_job(
                    client, call["id"], "summarize", "cloudflare_llm", language
                )
                content = final["report"]["content"]
                row = {
                    "sample": name,
                    "duration_ms": call["duration_ms"],
                    "reference": expected,
                    "cloudflare_whisper_prediction": predicted,
                    "cloudflare_whisper_wer": round(word_error_rate(expected, predicted), 4),
                    "cloudflare_asr_duration_ms": asr_job["duration_ms"],
                    "cloudflare_llm_duration_ms": llm_job["duration_ms"],
                    "qa_score": final["report"]["qa_score"],
                    "sentiment_label": final["report"]["sentiment_label"],
                    "sentiment_score": final["report"]["sentiment_score"],
                    "escalation_risk": final["report"]["escalation_risk"],
                    "actions": len(content.get("actions", [])),
                    "summary": content.get("summary", ""),
                }
                rows.append(row)
                print(
                    f"[{name}] WER={row['cloudflare_whisper_wer']} ({row['cloudflare_asr_duration_ms']}ms)"
                    f" | QA={row['qa_score']}/100 | {row['sentiment_label']} ({row['sentiment_score']})",
                    flush=True,
                )
    report = {
        "scope": "Audio tổng hợp (TTS), không phải benchmark cuộc gọi thật có nhiễu",
        "capabilities": capabilities,
        "samples": rows,
    }
    target = BACKEND_ROOT / "runtime/evaluation_report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print("Đã lưu:", target, flush=True)


if __name__ == "__main__":
    main()
