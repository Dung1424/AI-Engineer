"""LocalEncoder giữ nóng model trong persistent worker process (giảm độ trễ từ ~3s xuống <80ms)."""

import base64
import json
import logging
import os
import select
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from semantic_search.domain.errors import AppError
from semantic_search.providers.bundles import RECIPES, verify_bundle


class LocalEncoder:
    def __init__(self, settings):
        self.settings = settings
        self.lock = threading.BoundedSemaphore(1)
        self._proc = None

    def status(self):
        return {
            kind: {
                "ready": verify_bundle(self.settings.model_directory, kind),
                "fingerprint": recipe["fingerprint"],
                "dimension": recipe["dimension"],
            }
            for kind, recipe in RECIPES.items()
        }

    def _worker_env(self):
        return dict(
            os.environ,
            HF_HUB_OFFLINE="1",
            TRANSFORMERS_OFFLINE="1",
            TOKENIZERS_PARALLELISM="false",
            OMP_NUM_THREADS="2",
        )

    def _ensure_persistent_worker(self):
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        self._kill_worker()
        self._proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "semantic_search.providers.worker",
                "--serve",
                str(self.settings.model_directory),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
            env=self._worker_env(),
        )
        return self._proc

    def _kill_worker(self):
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=2.0)
        except Exception:
            pass

    def close(self):
        if self.lock.acquire(timeout=3.0):
            try:
                self._kill_worker()
            finally:
                self.lock.release()
        else:
            self._kill_worker()

    def _run_persistent(self, payload):
        proc = self._ensure_persistent_worker()
        assert proc.stdin is not None and proc.stdout is not None
        try:
            proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
            proc.stdin.flush()
        except OSError as error:
            self._kill_worker()
            raise AppError(
                "worker_failed", "Process xử lý chưa hoàn tất. Kiểm tra môi trường.", 503
            ) from error

        deadline = time.monotonic() + float(self.settings.worker_timeout_seconds)
        fd = proc.stdout.fileno()
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self._kill_worker()
                raise AppError("worker_timeout", "Xử lý quá thời gian. Thử thư viện nhỏ hơn.", 504)
            ready, _, _ = select.select([fd], [], [], min(remaining, 0.5))
            if ready:
                line = proc.stdout.readline()
                if not line:
                    self._kill_worker()
                    raise AppError(
                        "worker_failed", "Process xử lý chưa hoàn tất. Kiểm tra môi trường.", 503
                    )
                try:
                    return json.loads(line)
                except ValueError as error:
                    self._kill_worker()
                    raise AppError(
                        "worker_failed", "Process xử lý trả dữ liệu không hợp lệ.", 503
                    ) from error
            if proc.poll() is not None:
                self._kill_worker()
                raise AppError(
                    "worker_failed", "Process xử lý chưa hoàn tất. Kiểm tra môi trường.", 503
                )

    def _run_oneshot(self, payload):
        with tempfile.TemporaryDirectory(prefix="semantic-search-") as temporary:
            input_path, output_path = (
                Path(temporary) / "input.json",
                Path(temporary) / "output.json",
            )
            input_path.write_text(json.dumps(payload))
            try:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "semantic_search.providers.worker",
                        str(input_path),
                        str(output_path),
                        str(self.settings.model_directory),
                    ],
                    env=self._worker_env(),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=self.settings.worker_timeout_seconds,
                    check=True,
                )
                return json.loads(output_path.read_text())
            except subprocess.TimeoutExpired as error:
                raise AppError(
                    "worker_timeout", "Xử lý quá thời gian. Thử thư viện nhỏ hơn.", 504
                ) from error
            except (OSError, ValueError, subprocess.CalledProcessError) as error:
                raise AppError(
                    "worker_failed", "Process xử lý chưa hoàn tất. Kiểm tra môi trường.", 503
                ) from error

    def run(self, payload):
        if not self.lock.acquire(blocking=False):
            raise AppError("worker_busy", "Model đang xử lý yêu cầu khác. Thử lại sau.", 429)
        try:
            if getattr(self.settings, "persistent_worker_enabled", True):
                result = self._run_persistent(payload)
            else:
                result = self._run_oneshot(payload)
            if "error" in result:
                logging.getLogger("semantic_search.worker").warning(
                    "worker_error code=%s error_type=%s",
                    result["error"]["code"],
                    result.get("error_type", "AppError"),
                )
                raise AppError(**result["error"])
            return result
        finally:
            self.lock.release()

    def sanitize(self, data):
        result = self.run({"action": "sanitize", "image": base64.b64encode(data).decode()})
        return base64.b64decode(result["image"])

    def index(self, kind, assets):
        payload = []
        for asset in assets:
            entry = {
                "id": asset["id"],
                "title": asset["title"],
                "body": asset["body"],
                "tags": asset.get("tags") or [],
            }
            if kind == "image":
                entry["image"] = base64.b64encode(asset["image"]).decode()
            payload.append(entry)
        return self.run({"action": "index", "kind": kind, "assets": payload})["entries"]

    def query(self, kind, query):
        return self.run({"action": "query", "kind": kind, "query": query})["vector"]

    def query_image(self, data: bytes):
        return self.run({"action": "query_image", "image": base64.b64encode(data).decode()})[
            "vector"
        ]
