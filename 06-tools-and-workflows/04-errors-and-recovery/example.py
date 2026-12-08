"""Lỗi tạm thời hết attempts thì blocked;resume không xóa step_count."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from report_flow.engine import WorkflowEngine
from report_flow.repository import Repository
from report_flow.schemas import StartRequest
from report_flow.tools import REGISTRY
from report_flow.executor import ToolExecutor
from report_flow.errors import TransientToolError


def main():
    calls = []

    def flaky(context, args):
        calls.append(1)
        if len(calls) <= 2:
            raise TransientToolError("Mô phỏng chưa sẵn sàng.")
        return REGISTRY["validate_sales"].handler(context, args)

    registry = {
        **REGISTRY,
        "validate_sales": replace(REGISTRY["validate_sales"], handler=flaky),
    }
    with TemporaryDirectory() as folder:
        engine = WorkflowEngine(
            Repository(Path(folder) / "state.sqlite3"), ToolExecutor(registry)
        )
        state = engine.start(StartRequest(request_key="lab-retry-001"))
        state = engine.advance(state["run_id"], state["version"])
        print(
            "Sau hai attempts:",
            state["status"],
            "; calls:",
            len(calls),
            "steps:",
            state["step_count"],
        )
        state = engine.resume(state["run_id"], state["version"])
        state = engine.advance(state["run_id"], state["version"])
        print(
            "Sau resume:",
            state["status"],
            "; calls:",
            len(calls),
            "steps:",
            state["step_count"],
        )
    print("Không sleep/không gọi dịch vụ mạng để tạo lỗi tạm thời.")


if __name__ == "__main__":
    main()
