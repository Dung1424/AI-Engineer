import base64
import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from semantic_search.domain.errors import AppError
from semantic_search.providers.bundles import RECIPES, verify_bundle


class LocalEncoder:
    def __init__(self, settings):
        self.settings = settings
        self.lock = threading.BoundedSemaphore(1)

    def status(self):
        return {
            kind: {
                "ready": verify_bundle(self.settings.model_directory, kind),
                "fingerprint": recipe["fingerprint"],
                "dimension": recipe["dimension"],
            }
            for kind, recipe in RECIPES.items()
        }

    def run(self, payload):
        if not self.lock.acquire(blocking=False):
            raise AppError("worker_busy", "Model đang xử lý yêu cầu khác. Thử lại sau.", 429)
        try:
            with tempfile.TemporaryDirectory(prefix="semantic-search-") as temporary:
                input_path, output_path = (
                    Path(temporary) / "input.json",
                    Path(temporary) / "output.json",
                )
                input_path.write_text(json.dumps(payload))
                environment = dict(
                    os.environ,
                    HF_HUB_OFFLINE="1",
                    TRANSFORMERS_OFFLINE="1",
                    TOKENIZERS_PARALLELISM="false",
                    OMP_NUM_THREADS="2",
                )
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
                        env=environment,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=self.settings.worker_timeout_seconds,
                        check=True,
                    )
                    result = json.loads(output_path.read_text())
                except subprocess.TimeoutExpired as error:
                    raise AppError(
                        "worker_timeout", "Xử lý quá thời gian. Thử thư viện nhỏ hơn.", 504
                    ) from error
                except (OSError, ValueError, subprocess.CalledProcessError) as error:
                    raise AppError(
                        "worker_failed", "Process xử lý chưa hoàn tất. Kiểm tra môi trường.", 503
                    ) from error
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
            entry = {key: asset[key] for key in ("id", "title", "body")}
            if kind == "image":
                entry["image"] = base64.b64encode(asset["image"]).decode()
            payload.append(entry)
        return self.run({"action": "index", "kind": kind, "assets": payload})["entries"]

    def query(self, kind, query):
        return self.run({"action": "query", "kind": kind, "query": query})["vector"]
