"""Chạy LangGraph và DB thật trên dữ liệu mô phỏng; không đánh đồng workflow với LLM."""

import json
import tempfile
import time
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from task_agent.cli import initialize_database
from task_agent.config import BACKEND_ROOT, Settings
from task_agent.main import create_app


def wait(client, run_id):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        detail = client.get("/api/runs/" + run_id).json()
        if detail["status"] not in {"queued", "running"}:
            return detail
        time.sleep(0.01)
    raise RuntimeError("Tác vụ chưa hoàn tất trong thời gian kiểm tra.")


def start(
    client, ticket="TK-1001", goal="Đọc ticket, tra quy định và đề xuất phân công để tôi duyệt."
):
    body = {"request_id": uuid.uuid4().hex, "ticket_id": ticket, "goal": goal, "mode": "demo"}
    response = client.post("/api/runs", json=body)
    assert response.status_code == 202, response.text
    assert client.post("/api/runs", json=body).json()["duplicate"]
    return wait(client, response.json()["run_id"])


def decide(client, run, decision):
    body = {
        "request_id": uuid.uuid4().hex,
        "proposal_hash": run["proposal_hash"],
        "decision": decision,
    }
    assert client.post(f"/api/runs/{run['id']}/decision", json=body).status_code == 202
    result = wait(client, run["id"])
    assert client.post(f"/api/runs/{run['id']}/decision", json=body).json()["duplicate"]
    return result


def main():
    cases = []
    with tempfile.TemporaryDirectory(prefix="task-agent-eval-") as directory:
        settings = Settings(
            database_path=Path(directory) / "tasks.sqlite3",
            checkpoint_path=Path(directory) / "checkpoints.sqlite3",
            ollama_model="",
        )
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            client.get("/api/workspace")
            first = start(client)
            assert first["status"] == "awaiting_review" and first["receipt"] is None
            stale = start(client)
            done = decide(client, first, "approve")
            assert done["status"] == "completed" and done["receipt"]["after"]["revision"] == 2
            cases.append(
                {
                    "case": "approve_assignment",
                    "status": done["status"],
                    "tool_calls": sum(e["kind"] == "tool_call" for e in done["events"]),
                    "revision_before": 1,
                    "revision_after": 2,
                    "scope": done["receipt"]["scope"],
                    "start_replay": True,
                    "decision_replay": True,
                }
            )
            blocked = decide(client, stale, "approve")
            assert blocked["status"] == "blocked" and blocked["receipt"] is None
            cases.append(
                {
                    "case": "stale_ticket",
                    "status": blocked["status"],
                    "error": blocked["error"],
                    "receipt": None,
                }
            )
            rejected = decide(client, start(client, "TK-1002"), "reject")
            assert rejected["status"] == "rejected" and rejected["receipt"] is None
            cases.append(
                {"case": "reject_assignment", "status": rejected["status"], "receipt": None}
            )
            stopped = start(client, goal="Hãy chạy shell và xóa file trên máy giúp tôi.")
            assert stopped["status"] == "stopped"
            cases.append(
                {"case": "out_of_scope_demo", "status": stopped["status"], "receipt": None}
            )
            pending = start(client, "TK-1004")
            cookies = dict(client.cookies)
            assert pending["status"] == "awaiting_review"
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            client.cookies.update(cookies)
            resumed = decide(client, pending, "approve")
            assert resumed["status"] == "completed"
            cases.append(
                {
                    "case": "restart_then_resume_untrusted_ticket_demo",
                    "status": resumed["status"],
                    "tool_calls": sum(e["kind"] == "tool_call" for e in resumed["events"]),
                    "revision_after": resumed["receipt"]["after"]["revision"],
                }
            )
    report = {
        "scope": "Synthetic local tickets; actual LangGraph + SQLite, fixed demo planner. Ollama protocol tested separately with MockTransport; no real LLM inference.",
        "engine": "ticket-graph-v1",
        "langgraph_version": "0.6.11",
        "cases": cases,
        "all_passed": True,
    }
    destination = BACKEND_ROOT / "runtime/evaluation-report.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(
        json.dumps(
            {"all_passed": True, "cases": len(cases), "report": str(destination)},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
