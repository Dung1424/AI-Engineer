"""Khởi chạy trọn bộ Mây Crew local: FastAPI API (8024) + Vue 3 Web Studio (5189)."""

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
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit("API Mây Crew đã dừng trước khi khởi động xong.")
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
    raise SystemExit("API Mây Crew chưa sẵn sàng sau 30 giây.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8024)
    parser.add_argument("--web-port", type=int, default=5189)
    args = parser.parse_args()

    python = ROOT / "backend" / ".venv" / "bin" / "python"
    if not python.is_file() or not (ROOT / "frontend" / "node_modules").is_dir():
        raise SystemExit("Cần cài backend/.venv và frontend/node_modules theo README trước.")
    for port in (args.api_port, args.web_port):
        if not port_is_free(port):
            raise SystemExit(f"Cổng {port} đã được sử dụng.")

    env = dict(os.environ)
    env["PYTHONPYCACHEPREFIX"] = str(ROOT / "backend" / "runtime" / "pycache")
    env["MAY_CREW_ALLOWED_ORIGINS"] = json.dumps(
        [
            f"http://{host}:{port}"
            for host in ("127.0.0.1", "localhost")
            for port in (args.api_port, args.web_port)
        ]
    )
    env["VITE_API_URL"] = f"http://127.0.0.1:{args.api_port}"

    subprocess.run(
        [str(python), "-m", "multi_agent_research.cli", "init-db"],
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
                "multi_agent_research.main:app",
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
        print(f"Mây Crew Web Studio: http://127.0.0.1:{args.web_port}/")
        print(f"Mây Crew FastAPI   : http://127.0.0.1:{args.api_port}/api/health/ready")
        while all(proc.poll() is None for proc in processes):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for proc in processes:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except OSError:
                    proc.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
