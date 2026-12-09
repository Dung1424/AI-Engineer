import copy
import threading
import time
import uuid

import pytest
from fastapi.testclient import TestClient

from call_notes.cli import initialize_database
from call_notes.config import Settings
from call_notes.domain.errors import AppError
from call_notes.domain.extractive import summarize
from call_notes.main import create_app


class FakePipeline:
    """Thay model nặng để kiểm transaction và giao thức; không kiểm độ chính xác ASR."""

    def __init__(self):
        self.gate = threading.Event()
        self.gate.set()
        self.started = threading.Event()
        self.failure = False
        self.calls = 0

    def status(self):
        return {
            "ffmpeg": True,
            "whisper": {"ready": True, "model": "fake", "device": "cpu"},
            "extractive": {"ready": True},
            "ollama": {"ready": False, "model": "missing", "digest": None},
        }

    def run(self, job, stop):
        self.calls += 1
        self.started.set()
        while not self.gate.wait(0.01):
            if stop.is_set():
                raise AppError("job_interrupted", "Đã dừng.", 503)
        if self.failure:
            raise AppError("test_failure", "Lỗi model được mô phỏng.", 502)
        if job["kind"] == "summarize":
            return {
                "content": summarize(job["transcript"]["segments"]),
                "engine": "test-extractive",
                "fingerprint": "test-only",
            }
        return {
            "segments": [
                {"id": 0, "start": 0.0, "end": 1.0, "text": "Tôi sẽ gửi email.", "flags": []}
            ],
            "language": "vi",
            "engine": "fake-asr",
            "fingerprint": "test-only",
            "warnings": [],
        }


@pytest.fixture
def setup(tmp_path):
    settings = Settings(database_path=tmp_path / "calls.sqlite3")
    initialize_database(settings)
    pipeline = FakePipeline()
    app = create_app(settings, pipeline)
    with TestClient(app, base_url="http://localhost") as client:
        yield client, app, pipeline
        pipeline.gate.set()


def sample(client, name="vietnamese"):
    result = client.post(f"/api/samples/{name}")
    assert result.status_code == 201, result.text
    return client.get(f"/api/calls/{result.json()['call']['id']}").json()


def job_input(detail, kind="summarize", provider="extractive"):
    return {
        "revision": detail["revision"],
        "request_id": uuid.uuid4().hex,
        "kind": kind,
        "provider": provider,
        "language": "vi",
    }


def wait_job(client, call_id, job_id):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        detail = client.get(f"/api/calls/{call_id}").json()
        job = next(row for row in detail["jobs"] if row["id"] == job_id)
        if job["status"] not in {"queued", "running"}:
            return detail, job
        time.sleep(0.01)
    raise AssertionError("Tác vụ kiểm thử chưa hoàn tất.")


def run_job(client, detail, kind="summarize", provider="extractive"):
    response = client.post(
        f"/api/calls/{detail['id']}/jobs", json=job_input(detail, kind, provider)
    )
    assert response.status_code == 202, response.text
    final, job = wait_job(client, detail["id"], response.json()["job_id"])
    assert job["status"] == "succeeded", job
    return final


def edit_input(detail):
    return {
        "revision": detail["revision"],
        "segments": [
            {"id": row["id"], "text": row["text"]}
            for row in copy.deepcopy(detail["transcript"]["segments"])
        ],
    }
