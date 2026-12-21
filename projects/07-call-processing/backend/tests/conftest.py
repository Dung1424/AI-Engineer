import copy
import threading
import time
import uuid

import pytest
from fastapi.testclient import TestClient

from call_notes.cli import initialize_database
from call_notes.config import Settings
from call_notes.domain.call_rules import build_heuristic_qa_and_sentiment, infer_speakers
from call_notes.domain.errors import AppError
from call_notes.main import create_app


def fake_point(segment, action=False):
    quote = segment["text"][:450].strip()
    data = {"text": quote, "citations": [{"segment_id": segment["id"], "quote": quote}]}
    if action:
        data.update(assignee=None, due=None)
    return data


def fake_report(segments):
    """Nội dung báo cáo xác định cho test; model thật nằm ngoài phạm vi test giao thức/DB."""
    speakers = infer_speakers(segments)
    scorecard, sentiment = build_heuristic_qa_and_sentiment(segments, speakers)
    return {
        "summary": " ".join(s["text"] for s in segments[:2])[:300],
        "key_points": [fake_point(segments[0])],
        "decisions": [],
        "actions": [fake_point(s, True) for s in segments if "sẽ" in s["text"]][:2],
        "warnings": [],
        "agent_scorecard": scorecard,
        "customer_sentiment": sentiment,
        "speaker_labels": speakers,
    }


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
            "cloudflare": {
                "ready": True,
                "asr_ready": True,
                "llm_ready": True,
                "asr_model": "@cf/openai/whisper-large-v3-turbo",
                "llm_model": "@cf/meta/llama-3.1-8b-instruct-fast",
            },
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
                "content": fake_report(job["transcript"]["segments"]),
                "engine": f"test-{job['provider']}",
                "fingerprint": "test-only",
            }
        return {
            "segments": [
                {"id": 0, "start": 0.0, "end": 1.0, "text": "Tôi sẽ gửi email.", "flags": []}
            ],
            "language": "vi",
            "engine": f"fake-{job['provider']}",
            "fingerprint": "test-only",
            "warnings": [],
        }


def attach_csrf(client: TestClient) -> str:
    me = client.get("/api/auth/me")
    assert me.status_code == 200, me.text
    token = me.json()["csrf_token"]
    client.headers["X-CSRF-Token"] = token
    return token


def authenticate(
    client: TestClient,
    email: str = "admin@may.vn",
    name: str = "Quản trị viên",
    password: str = "MayNotes1234!",
    register: bool = True,
) -> dict:
    attach_csrf(client)
    if register:
        res = client.post(
            "/api/auth/register",
            json={"email": email, "name": name, "password": password},
        )
    else:
        res = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
    assert res.status_code in {200, 201}, res.text
    payload = res.json()
    client.headers["X-CSRF-Token"] = payload["csrf_token"]
    return payload["user"]


@pytest.fixture
def setup(tmp_path):
    settings = Settings(
        database_path=tmp_path / "calls.sqlite3",
        cloudflare_account_id="",
        cloudflare_api_token="",
        auto_process_uploads=False,
    )
    initialize_database(settings)
    pipeline = FakePipeline()
    app = create_app(settings, pipeline)
    with TestClient(app, base_url="http://localhost") as client:
        authenticate(client)
        yield client, app, pipeline
        pipeline.gate.set()


@pytest.fixture
def auto_setup(tmp_path):
    settings = Settings(
        database_path=tmp_path / "calls.sqlite3",
        cloudflare_account_id="",
        cloudflare_api_token="",
        auto_process_uploads=True,
    )
    initialize_database(settings)
    pipeline = FakePipeline()
    app = create_app(settings, pipeline)
    with TestClient(app, base_url="http://localhost") as client:
        authenticate(client)
        yield client, app, pipeline
        pipeline.gate.set()


def sample(client, name="vietnamese"):
    result = client.post(f"/api/samples/{name}")
    assert result.status_code == 201, result.text
    return client.get(f"/api/calls/{result.json()['call']['id']}").json()


def job_input(detail, kind="summarize", provider="cloudflare_llm"):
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


def run_job(client, detail, kind="summarize", provider="cloudflare_llm"):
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
