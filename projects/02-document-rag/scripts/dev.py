"""Chạy hai server local; chỉ quản lý process do script tạo."""

import http.client
import os
import signal
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def port_is_free(port):
    with socket.socket() as connection:
        return connection.connect_ex(("127.0.0.1", port)) != 0


def wait_for_api(process):
    """Đợi API sẵn sàng trước khi frontend bắt đầu gọi dữ liệu."""
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit(
                "API đã dừng trước khi khởi động xong. Kiểm tra lỗi phía trên."
            )
        connection = http.client.HTTPConnection("127.0.0.1", 8011, timeout=1)
        try:
            connection.request("GET", "/api/health/ready")
            if connection.getresponse().status == 200:
                return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            connection.close()
        time.sleep(0.2)
    raise SystemExit("API chưa sẵn sàng sau 30 giây. Kiểm tra cấu hình và database.")


def main():
    python = ROOT / "backend" / ".venv" / "bin" / "python"
    if not python.is_file() or not (ROOT / "frontend" / "node_modules").is_dir():
        raise SystemExit(
            "Cần cài backend/.venv và frontend/node_modules theo README trước."
        )
    for port in [8011, 5175]:
        if not port_is_free(port):
            raise SystemExit(
                f"Cổng {port} đã được sử dụng. Script không tự tắt process khác."
            )
    environment = dict(os.environ)
    environment["PYTHONPYCACHEPREFIX"] = str(ROOT / "backend" / "runtime" / "pycache")
    subprocess.run(
        [str(python.parent / "rag-workspace"), "init-db"],
        cwd=ROOT / "backend",
        env=environment,
        check=True,
    )
    processes = []
    try:
        processes.append(
            subprocess.Popen(
                [
                    str(python),
                    "-m",
                    "uvicorn",
                    "document_rag.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8011",
                    "--no-access-log",
                ],
                cwd=ROOT / "backend",
                env=environment,
                start_new_session=True,
            )
        )
        wait_for_api(processes[0])
        processes.append(
            subprocess.Popen(
                ["npm", "run", "dev"], cwd=ROOT / "frontend", start_new_session=True
            )
        )
        print(
            "Giao diện: http://127.0.0.1:5175/\nAPI: http://127.0.0.1:8011/api/docs\nCtrl+C để dừng.",
            flush=True,
        )
        while all(process.poll() is None for process in processes):
            time.sleep(0.3)
        raise SystemExit("Một server đã dừng; đang đóng các process của phiên này.")
    except KeyboardInterrupt:
        print("\nĐang dừng ứng dụng local…", flush=True)
    finally:
        for process in processes:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
