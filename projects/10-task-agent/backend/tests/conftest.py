import time
import uuid

import pytest
from fastapi.testclient import TestClient
from task_agent.cli import initialize_database
from task_agent.config import Settings
from task_agent.main import create_app


@pytest.fixture
def settings(tmp_path):
    value = Settings(
        database_path=tmp_path / "tasks.sqlite3",
        checkpoint_path=tmp_path / "checkpoints.sqlite3",
        cloudflare_account_id="",
        cloudflare_api_token="",
    )
    initialize_database(value)
    return value


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings), base_url="http://localhost") as connection:
        connection.get("/api/workspace")
        yield connection


def start(client, ticket="TK-1001", **changes):
    body = {
        "request_id": uuid.uuid4().hex,
        "ticket_id": ticket,
        "goal": "Đọc ticket và đề xuất phân công phù hợp để tôi phê duyệt.",
        "mode": "demo",
        **changes,
    }
    response = client.post("/api/runs", json=body)
    assert response.status_code == 202, response.text
    return response.json()["run_id"], body


def wait(client, run_id):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        response = client.get("/api/runs/" + run_id)
        assert response.status_code == 200, response.text
        detail = response.json()
        if detail["status"] not in {"queued", "running"}:
            return detail
        time.sleep(0.01)
    raise AssertionError("Tác vụ chưa hoàn tất trong 10 giây.")


def decision(client, run, choice="approve", **changes):
    return client.post(
        f"/api/runs/{run['id']}/decision",
        json={
            "request_id": uuid.uuid4().hex,
            "proposal_hash": run["proposal_hash"],
            "decision": choice,
            **changes,
        },
    )
