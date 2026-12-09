import threading
import time
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from signal_lab.cli import initialize_database
from signal_lab.config import BACKEND_ROOT, Settings
from signal_lab.domain.errors import AppError
from signal_lab.main import create_app
from signal_lab.providers.dataset import parse_dataset
from signal_lab.providers.model import train


@pytest.fixture(scope="session")
def source():
    return parse_dataset((BACKEND_ROOT / "data/support-load.csv").read_bytes(), "Kiểm thử")


class DirectPipeline:
    """Chạy model thật trong test; cho phép chặn/chủ động lỗi để kiểm transaction."""

    def __init__(self):
        self.gate = threading.Event()
        self.gate.set()
        self.started = threading.Event()
        self.failure = False
        self.calls = 0

    def run(self, job, stop):
        self.started.set()
        while not self.gate.wait(0.01):
            if stop.is_set():
                raise AppError("training_interrupted", "Đã dừng.", 503)
        self.calls += 1
        if self.failure:
            raise AppError("test_failure", "Lỗi được mô phỏng.", 502)
        return train(job["dataset"], job["tail_percent"])


@pytest.fixture
def setup(tmp_path):
    settings = Settings(database_path=Path(tmp_path) / "test.sqlite3")
    initialize_database(settings)
    pipeline = DirectPipeline()
    app = create_app(settings, pipeline)
    with TestClient(app, base_url="http://localhost") as client:
        yield client, app, pipeline
        pipeline.gate.set()


def sample(client):
    response = client.post("/api/samples/support-load")
    assert response.status_code == 201, response.text
    return response.json()["dataset"]


def command(tail=5):
    return {"request_id": uuid.uuid4().hex, "tail_percent": tail}


def wait_run(client, run_id):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        detail = client.get(f"/api/runs/{run_id}").json()
        if detail["status"] not in {"queued", "running"}:
            return detail
        time.sleep(0.01)
    raise AssertionError("Huấn luyện kiểm thử chưa hoàn tất.")


def ready_run(client, dataset_id):
    response = client.post(f"/api/datasets/{dataset_id}/runs", json=command())
    assert response.status_code == 202, response.text
    detail = wait_run(client, response.json()["run_id"])
    assert detail["status"] == "ready", detail
    return detail
