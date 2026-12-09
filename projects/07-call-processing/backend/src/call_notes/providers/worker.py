import json
import sys
import time
from pathlib import Path

from call_notes.config import Settings
from call_notes.domain.errors import AppError


def main():
    started = time.perf_counter()
    try:
        payload = json.loads(Path(sys.argv[1]).read_text())
        settings = Settings(**payload["settings"])
        if payload["kind"] == "transcribe":
            from call_notes.providers.asr import transcribe

            result = transcribe(
                Path(payload["audio_path"]), settings.whisper_directory, payload["language"]
            )
        elif payload["provider"] == "extractive":
            from call_notes.domain.extractive import summarize

            result = {
                "content": summarize(payload["segments"]),
                "engine": "extractive-tfidf-v1",
                "fingerprint": "extractive-tfidf-v1",
            }
        else:
            from call_notes.providers.ollama import summarize

            result = summarize(payload["segments"], settings)
        output = {"result": result, "duration_ms": round((time.perf_counter() - started) * 1000)}
    except AppError as error:
        output = {"error": {"code": error.code, "message": error.message, "status": error.status}}
    except Exception as error:
        output = {
            "error": {
                "code": "processing_failed",
                "message": "Chưa xử lý được dữ liệu. Kiểm tra môi trường/model rồi chạy lại.",
                "status": 503,
            },
            "error_type": type(error).__name__,
        }
    Path(sys.argv[2]).write_text(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
