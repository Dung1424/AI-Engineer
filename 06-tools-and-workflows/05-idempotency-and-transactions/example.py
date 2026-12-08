"""Cùng key tìm lại run;version cũ bị chặn trước bước tiếp."""

from pathlib import Path
from tempfile import TemporaryDirectory
from report_flow.engine import WorkflowEngine
from report_flow.repository import Repository
from report_flow.schemas import StartRequest
from report_flow.errors import ConflictError


def main():
    with TemporaryDirectory() as folder:
        repository = Repository(Path(folder) / "state.sqlite3")
        engine = WorkflowEngine(repository)
        request = StartRequest(request_key="lab-key-001")
        first = engine.start(request)
        second = engine.start(request)
        print(
            "Cùng run:",
            first["run_id"] == second["run_id"],
            "; created events:",
            len(repository.events(first["run_id"])),
        )
        current = engine.advance(first["run_id"], 0)
        try:
            engine.advance(first["run_id"], 0)
        except ConflictError as exc:
            print("Version cũ:", str(exc))
        print("Version hiện tại:", current["version"])
    print("No duplicate start không tự là exactly-once cho mọi effect mạng.")


if __name__ == "__main__":
    main()
