"""Checkpoint sau validate được đọc lại bởi engine mới trong DB tạm."""

from tempfile import TemporaryDirectory
from pathlib import Path
from report_flow.engine import WorkflowEngine
from report_flow.repository import Repository
from report_flow.schemas import StartRequest


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "state.sqlite3"
        engine = WorkflowEngine(Repository(path))
        state = engine.start(StartRequest(request_key="lab-state-001"))
        print("Ban đầu:", state["status"], state["version"])
        state = engine.advance(state["run_id"], state["version"])
        print("Sau validate:", state["status"], state["version"])
        restarted = WorkflowEngine(Repository(path))
        state = restarted.advance(state["run_id"], state["version"])
        print(
            "Engine mới tiếp:", state["status"], "; tổng:", state["aggregate"]["total"]
        )
    print("DB tạm chỉ dùng trong lab,không đụng run học viên khác.")


if __name__ == "__main__":
    main()
