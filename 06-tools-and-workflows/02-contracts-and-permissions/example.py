"""Allowlist/schema được kiểm trước handler."""

from report_flow.executor import ToolExecutor
from report_flow.tools import ToolContext
from report_flow.errors import PermanentToolError


def main():
    executor = ToolExecutor()
    proposals = [("run_shell", {}), ("validate_sales", {"path": "/etc/passwd"})]
    for name, arguments in proposals:
        try:
            executor.execute(
                name, arguments, ToolContext(""), {"validate_sales"}, lambda *args: None
            )
        except PermanentToolError as exc:
            print("Bị chặn:", name, ";", str(exc))
    print(
        "Tên tool/arguments do caller gửi không tự tạo quyền đọc file hoặc chạy shell."
    )


if __name__ == "__main__":
    main()
