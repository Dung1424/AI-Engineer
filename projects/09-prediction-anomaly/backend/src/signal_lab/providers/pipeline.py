"""Process riêng cho fit model, có deadline và dọn thư mục tạm."""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from signal_lab.domain.errors import AppError
from signal_lab.domain.schemas import FEATURES


class TrainingPipeline:
    def __init__(self, settings):
        self.settings = settings

    def run(self, job, stop):
        with tempfile.TemporaryDirectory(prefix="signal-fit-") as directory:
            root = Path(directory)
            (root / "input.json").write_text(json.dumps(job, allow_nan=False))
            environment = dict(
                os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1"
            )
            deadline = time.monotonic() + self.settings.training_timeout_seconds
            with subprocess.Popen(
                [sys.executable, "-m", "signal_lab.providers.worker", str(root)],
                env=environment,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ) as process:
                while process.poll() is None:
                    if stop.wait(0.1) or time.monotonic() > deadline:
                        process.kill()
                        process.wait()
                        raise AppError(
                            "training_interrupted" if stop.is_set() else "training_timeout",
                            "Huấn luyện đã dừng hoặc vượt thời gian; dữ liệu nguồn vẫn giữ.",
                            503,
                        )
                output = root / "output.json"
                artifact_path = root / "model.joblib"
                if process.returncode or not output.is_file() or not artifact_path.is_file():
                    raise AppError(
                        "training_failed", "Process huấn luyện chưa tạo model hợp lệ.", 503
                    )
            if (
                artifact_path.stat().st_size > 15 * 1024 * 1024
                or output.stat().st_size > 4 * 1024 * 1024
            ):
                raise AppError("output_limit", "Kết quả model vượt giới hạn local.", 413)
            result = json.loads(output.read_text())
            if result["report"]["feature_order"] != FEATURES:
                raise AppError("schema_mismatch", "Thứ tự đặc trưng không khớp contract.", 409)
            return result, artifact_path.read_bytes()
