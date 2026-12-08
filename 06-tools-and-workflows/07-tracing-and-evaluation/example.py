"""Đọc trace tới bản nháp trong DB tạm,đối chiếu golden facts."""

from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
from report_flow.engine import WorkflowEngine
from report_flow.repository import Repository
from report_flow.schemas import StartRequest


def main():
    with TemporaryDirectory() as folder:
        repository = Repository(Path(folder) / "state.sqlite3")
        engine = WorkflowEngine(repository)
        state = engine.start(StartRequest(request_key="lab-trace-001"))
        for _ in range(3):
            state = engine.advance(state["run_id"], state["version"])
        for event in repository.events(state["run_id"]):
            print(event["seq"], event["kind"], event["payload"])
        aggregate = state["aggregate"]
        print("Golden total đúng:", aggregate["total"] == "91.45")
        print(
            "Tổng nhóm khớp:",
            sum(Decimal(group["total"]) for group in aggregate["groups"])
            == Decimal(aggregate["total"]),
        )
    print(
        "Trace bền phản ánh event đã commit;không hứa mọi attempt trước crash đều tồn tại."
    )


if __name__ == "__main__":
    main()
