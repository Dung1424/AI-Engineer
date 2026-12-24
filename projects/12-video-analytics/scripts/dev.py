"""Khởi chạy trọn bộ Mây Vision local: FastAPI API (8022) + Vue 3 Web (5186)."""

import argparse
import http.client
import json
import os
import signal
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def port_is_free(port: int) -> bool:
    with socket.socket() as conn:
        return conn.connect_ex(("127.0.0.1", port)) != 0


def wait_for_api(process, port: int) -> None:
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit("API Mây Vision đã dừng trước khi khởi động xong.")
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
        try:
            conn.request("GET", "/api/health/ready")
            if conn.getresponse().status == 200:
                return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(0.25)
    raise SystemExit("API Mây Vision chưa sẵn sàng sau 40 giây.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8022)
    parser.add_argument("--web-port", type=int, default=5186)
    args = parser.parse_args()
    if not all(1024 <= p <= 65535 for p in (args.api_port, args.web_port)):
        parser.error("Cổng phải nằm trong khoảng 1024–65535.")
    if args.api_port == args.web_port:
        parser.error("Cổng API và giao diện phải khác nhau.")

    python = ROOT / "backend" / ".venv" / "bin" / "python"
    if not python.is_file() or not (ROOT / "frontend" / "node_modules").is_dir():
        raise SystemExit("Cần cài backend/.venv và frontend/node_modules theo README trước.")
    for port in (args.api_port, args.web_port):
        if not port_is_free(port):
            raise SystemExit(f"Cổng {port} đã được sử dụng. Script không tự tắt process khác.")

    env = dict(os.environ)
    env["PYTHONPYCACHEPREFIX"] = str(ROOT / "backend" / "runtime" / "pycache")
    env["VISION_ALLOWED_ORIGINS"] = json.dumps(
        [
            f"http://{host}:{port}"
            for host in ("127.0.0.1", "localhost")
            for port in (args.api_port, args.web_port)
        ]
    )
    env["VISION_API_URL"] = f"http://127.0.0.1:{args.api_port}"

    subprocess.run(
        [str(python.parent / "video-analytics"), "init-db"],
        cwd=ROOT / "backend",
        env=env,
        check=True,
    )

    processes = []
    try:
        api_proc = subprocess.Popen(
            [
                str(python),
                "-m",
                "uvicorn",
                "video_analytics.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(args.api_port),
                "--no-access-log",
            ],
            cwd=ROOT / "backend",
            env=env,
            start_new_session=True,
        )
        processes.append(api_proc)
        wait_for_api(api_proc, args.api_port)

        web_proc = subprocess.Popen(
            ["npm", "run", "dev", "--", "--port", str(args.web_port)],
            cwd=ROOT / "frontend",
            env=env,
            start_new_session=True,
        )
        processes.append(web_proc)
        print(
            f"Giao diện: http://127.0.0.1:{args.web_port}/\n"
            f"API: http://127.0.0.1:{args.api_port}/api/docs\n"
            "Ctrl+C để dừng.",
            flush=True,
        )
        while all(p.poll() is None for p in processes):
            time.sleep(0.3)
        raise SystemExit("Một server đã dừng; đang đóng toàn bộ tiến trình.")
    except KeyboardInterrupt:
        print("\nĐang dừng Mây Vision…", flush=True)
    finally:
        for proc in processes:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
        for proc in processes:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
