"""Khởi động đồng thời Backend FastAPI (:8025) và Frontend Vue Studio (:5190) cho Mây Pilot."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def _python_bin() -> str:
    venv_py = BACKEND_DIR / ".venv" / "bin" / "python"
    return str(venv_py) if venv_py.exists() else sys.executable


def main() -> int:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(BACKEND_DIR / "src")

    backend_cmd = [
        _python_bin(),
        "-m",
        "uvicorn",
        "browser_agent.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8025",
    ]
    frontend_cmd = ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5190", "--strictPort"]

    print("[Mây Pilot] Khởi động Backend API + Sandbox tại http://127.0.0.1:8025 ...")
    backend_proc = subprocess.Popen(backend_cmd, cwd=str(BACKEND_DIR), env=env)
    print("[Mây Pilot] Khởi động Frontend Web Studio tại http://127.0.0.1:5190 ...")
    frontend_proc = subprocess.Popen(frontend_cmd, cwd=str(FRONTEND_DIR), env=env)

    procs = [backend_proc, frontend_proc]

    def _shutdown(_signum: int, _frame: object) -> None:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    try:
        while True:
            for p in procs:
                code = p.poll()
                if code is not None:
                    for other in procs:
                        if other.poll() is None:
                            other.terminate()
                    return code
            time.sleep(0.5)
    except KeyboardInterrupt:
        _shutdown(signal.SIGINT, None)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
