"""Chạy trọn bộ 3 dịch vụ local: LiveKit Server (7880) + FastAPI API (8020) + Vue 3 Web (5185)."""

import argparse
import http.client
import json
import os
import shutil
import signal
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def port_is_free(port):
    with socket.socket() as connection:
        return connection.connect_ex(("127.0.0.1", port)) != 0


def wait_for_tcp(process, port, name):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit(f"{name} đã dừng trước khi khởi động xong.")
        if not port_is_free(port):
            return
        time.sleep(0.2)
    raise SystemExit(f"{name} chưa mở cổng {port} sau 25 giây.")


def wait_for_api(process, port):
    """Đợi API sẵn sàng trước khi frontend bắt đầu gọi dữ liệu."""
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit("API đã dừng trước khi khởi động xong. Kiểm tra lỗi phía trên.")
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8020)
    parser.add_argument("--web-port", type=int, default=5185)
    parser.add_argument("--livekit-port", type=int, default=7880)
    args = parser.parse_args()
    if not all(1024 <= port <= 65535 for port in [args.api_port, args.web_port, args.livekit_port]):
        parser.error("Cổng phải nằm trong khoảng 1024–65535.")
    if len({args.api_port, args.web_port, args.livekit_port}) != 3:
        parser.error("Các cổng LiveKit, API và giao diện phải khác nhau.")
    python = ROOT / "backend" / ".venv" / "bin" / "python"
    if not python.is_file() or not (ROOT / "frontend" / "node_modules").is_dir():
        raise SystemExit("Cần cài backend/.venv và frontend/node_modules theo README trước.")
    for port in [args.api_port, args.web_port]:
        if not port_is_free(port):
            raise SystemExit(f"Cổng {port} đã được sử dụng. Script không tự tắt process khác.")
    environment = dict(os.environ)
    environment["PYTHONPYCACHEPREFIX"] = str(ROOT / "backend" / "runtime" / "pycache")
    environment["VOICE_ALLOWED_ORIGINS"] = json.dumps(
        [
            f"http://{host}:{port}"
            for host in ["127.0.0.1", "localhost"]
            for port in [args.api_port, args.web_port]
        ]
    )
    environment["VOICE_API_URL"] = f"http://127.0.0.1:{args.api_port}"
    environment["VOICE_LIVEKIT_URL"] = f"ws://127.0.0.1:{args.livekit_port}"
    environment["VOICE_LIVEKIT_API_KEY"] = "devkey"
    environment["VOICE_LIVEKIT_API_SECRET"] = "secret"

    subprocess.run(
        [str(python.parent / "voice-agent"), "init-db"],
        cwd=ROOT / "backend",
        env=environment,
        check=True,
    )
    processes = []
    try:
        lk_bin = shutil.which("livekit-server") or (
            "/opt/homebrew/bin/livekit-server"
            if Path("/opt/homebrew/bin/livekit-server").is_file()
            else None
        )
        if lk_bin and port_is_free(args.livekit_port):
            lk_proc = subprocess.Popen(
                [
                    lk_bin,
                    "--dev",
                    "--bind",
                    "127.0.0.1",
                    "--port",
                    str(args.livekit_port),
                ],
                cwd=ROOT,
                env=environment,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            processes.append(lk_proc)
            wait_for_tcp(lk_proc, args.livekit_port, "LiveKit Server")
            print(f"LiveKit WebRTC: ws://127.0.0.1:{args.livekit_port}", flush=True)
        elif not lk_bin:
            print("Chưa cài livekit-server; chạy dự phòng bằng WebSocket.", flush=True)

        api_proc = subprocess.Popen(
            [
                str(python),
                "-m",
                "uvicorn",
                "voice_agent.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(args.api_port),
                "--no-access-log",
            ],
            cwd=ROOT / "backend",
            env=environment,
            start_new_session=True,
        )
        processes.append(api_proc)
        wait_for_api(api_proc, args.api_port)

        web_proc = subprocess.Popen(
            ["npm", "run", "dev", "--", "--port", str(args.web_port)],
            cwd=ROOT / "frontend",
            env=environment,
            start_new_session=True,
        )
        processes.append(web_proc)
        print(
            f"Giao diện: http://127.0.0.1:{args.web_port}/\nAPI: http://127.0.0.1:{args.api_port}/api/docs\nCtrl+C để dừng.",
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
