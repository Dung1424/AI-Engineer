import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from call_notes.domain.errors import AppError
from call_notes.providers.ollama import status as ollama_status
from call_notes.providers.weights import weight_ready


class LocalPipeline:
    def __init__(self, settings):
        self.settings = settings

    def status(self):
        return {
            "ffmpeg": bool(
                shutil.which(self.settings.ffmpeg_path) and shutil.which(self.settings.ffprobe_path)
            ),
            "whisper": {
                "ready": weight_ready(self.settings.whisper_directory),
                "model": "base",
                "device": "cpu",
            },
            "ollama": ollama_status(self.settings),
            "extractive": {"ready": True},
        }

    def run(self, job, stop):
        with tempfile.TemporaryDirectory(prefix="call-job-") as temporary:
            input_path, output_path = (
                Path(temporary) / "input.json",
                Path(temporary) / "output.json",
            )
            audio_path = Path(temporary) / "audio.wav"
            audio_path.write_bytes(job["audio"])
            payload = {
                "settings": self.settings.model_dump(mode="json"),
                "kind": job["kind"],
                "provider": job["provider"],
                "language": job["language"],
                "audio_path": str(audio_path),
                "segments": job["transcript"]["segments"] if job["transcript"] else [],
            }
            input_path.write_text(json.dumps(payload))
            timeout = (
                self.settings.asr_timeout_seconds
                if job["kind"] == "transcribe"
                else self.settings.ollama_timeout_seconds + 15
            )
            deadline = time.monotonic() + timeout
            environment = dict(
                os.environ,
                HF_HUB_OFFLINE="1",
                TRANSFORMERS_OFFLINE="1",
                OMP_NUM_THREADS="2",
                NUMBA_CACHE_DIR=str(self.settings.database_path.parent / "numba-cache"),
            )
            with subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "call_notes.providers.worker",
                    str(input_path),
                    str(output_path),
                ],
                env=environment,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ) as process:
                while process.poll() is None:
                    if stop.wait(0.2) or time.monotonic() > deadline:
                        process.kill()
                        process.wait()
                        if stop.is_set():
                            raise AppError(
                                "job_interrupted", "Server đang dừng; có thể chạy lại tác vụ.", 503
                            )
                        raise AppError(
                            "processing_timeout", "Tác vụ vượt thời gian xử lý cho phép.", 504
                        )
                if process.returncode or not output_path.is_file():
                    raise AppError(
                        "worker_failed", "Process xử lý đã dừng trước khi có kết quả.", 503
                    )
            result = json.loads(output_path.read_text())
            if "error" in result:
                logging.getLogger("call_notes.worker").warning(
                    "worker_error code=%s type=%s",
                    result["error"]["code"],
                    result.get("error_type", "AppError"),
                )
                raise AppError(**result["error"])
            return result["result"]
