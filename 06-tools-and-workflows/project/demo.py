"""Tạo run mẫu trong DB demo riêng,duyệt dữ liệu giả lập để kiểm đường happy path."""

import json
from report_flow.config import OUTPUT_DIR
from report_flow.engine import WorkflowEngine
from report_flow.repository import Repository
from report_flow.schemas import StartRequest


def main():
    repository = Repository(OUTPUT_DIR / "demo.sqlite3")
    engine = WorkflowEngine(repository)
    state = engine.start(StartRequest(request_key="fixture-demo-001"))
    while state["status"] in {"created", "validated", "aggregated"}:
        state = engine.advance(state["run_id"], state["version"])
    if state["status"] == "awaiting_review":
        state = engine.review(
            state["run_id"],
            state["version"],
            "approve",
            state["draft"]["report_sha256"],
        )
    if state["status"] == "approved":
        state = engine.advance(state["run_id"], state["version"])
    assert state["status"] == "completed" and state["aggregate"]["total"] == "91.45"
    publication = repository.publication(state["publication_id"])
    (OUTPUT_DIR / "final-report.md").write_text(
        publication["markdown"], encoding="utf-8"
    )
    (OUTPUT_DIR / "sample-run.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "sample-events.json").write_text(
        json.dumps(repository.events(state["run_id"]), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        "Run mẫu:",
        state["run_id"],
        "; status:",
        state["status"],
        "; total:",
        state["aggregate"]["total"],
        "USD",
    )
    print("Báo cáo và trace:", OUTPUT_DIR)
    print("Demo chỉ công bố vào SQLite cục bộ,không gửi ra dịch vụ/người khác.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
