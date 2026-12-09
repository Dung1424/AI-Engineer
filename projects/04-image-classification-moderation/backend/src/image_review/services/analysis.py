import json
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import BoundedSemaphore

from image_review.domain.errors import AppError
from image_review.domain.schemas import Analysis

MAX_UPLOAD = 5 * 1024 * 1024


class AnalysisService:
    def __init__(self, settings):
        self.settings = settings
        self.slot = BoundedSemaphore(1)

    def run(self, data, canonical=False):
        if not data or len(data) > (12 * 1024 * 1024 if canonical else MAX_UPLOAD):
            raise AppError("file_size", "Ảnh cần có nội dung, tối đa 5 MiB.", 413)
        if not self.slot.acquire(blocking=False):
            raise AppError(
                "analyzer_busy", "Đang phân tích một ảnh khác. Vui lòng thử lại sau.", 429
            )
        try:
            with tempfile.TemporaryDirectory(prefix="image-review-") as directory:
                source, destination = Path(directory) / "input", Path(directory) / "canonical.jpg"
                source.write_bytes(data)
                try:
                    result = subprocess.run(
                        [
                            sys.executable,
                            "-m",
                            "image_review.providers.image_worker",
                            str(source),
                            str(destination),
                            str(self.settings.model_directory),
                            "1" if self.settings.safety_enabled else "0",
                            str(self.settings.safety_directory),
                            "1" if canonical else "0",
                        ],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                        check=False,
                        timeout=self.settings.analysis_timeout_seconds,
                    )
                except subprocess.TimeoutExpired as error:
                    raise AppError(
                        "analysis_timeout", "Phân tích quá thời gian. Ảnh chưa được lưu.", 422
                    ) from error
                try:
                    payload = json.loads(result.stdout)
                    if "error" in payload:
                        error = payload["error"]
                        raise AppError(error["code"], error["message"], error["status"])
                    return destination.read_bytes(), Analysis.model_validate(payload["analysis"])
                except (ValueError, KeyError, OSError) as error:
                    raise AppError(
                        "analysis_failed", "Bộ phân tích chưa trả kết quả hợp lệ.", 422
                    ) from error
        finally:
            self.slot.release()
