"""Benchmark M0 trên Ollama local thật; không tải model hoặc khởi động server ngầm."""

import argparse
import json
import platform
import subprocess
from pathlib import Path

import httpx
from support_chat.evaluation.benchmark import run_benchmark
from support_chat.maintenance import utc_now

ROOT = Path(__file__).resolve().parents[1]


def print_result(result):
    print(
        json.dumps(
            {
                key: result.get(key)
                for key in ("case_id", "sample", "repeat", "passed", "elapsed_seconds", "error")
            },
            ensure_ascii=False,
        ),
        flush=True,
    )


def resource_snapshot(base_url):
    """Số đo ở ranh giới lượt; không coi là RAM/swap đỉnh của cả benchmark."""
    snapshot = {"observed_at": utc_now()}
    try:
        with httpx.Client(base_url=base_url, timeout=5, trust_env=False) as client:
            response = client.get("/api/ps")
            response.raise_for_status()
            snapshot["ollama_allocations"] = response.json()
    except (httpx.HTTPError, ValueError) as error:
        snapshot["ollama_error"] = type(error).__name__
    if platform.system() == "Darwin":
        for key, command in {
            "host_swap": ["/usr/sbin/sysctl", "vm.swapusage"],
            "host_vm": ["/usr/bin/vm_stat"],
        }.items():
            try:
                process = subprocess.run(command, capture_output=True, text=True, timeout=5)
                snapshot[key] = process.stdout.strip() if process.returncode == 0 else "unavailable"
            except (OSError, subprocess.TimeoutExpired):
                snapshot[key] = "unavailable"
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--repeats", type=int, default=3, choices=range(1, 6))
    parser.add_argument("--max-p95", type=float, default=15)
    args = parser.parse_args()
    if not 0 < args.max_p95 <= 120:
        parser.error("Ngưỡng p95 phải trong khoảng 0–120 giây.")
    name = "m0-benchmark-" + utc_now().replace(":", "-") + ".json"
    destination = ROOT / "backend/runtime" / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    resources = []

    def observe_result(result):
        print_result(result)
        resources.append(resource_snapshot(args.ollama_url))

    try:
        report = run_benchmark(
            args.ollama_url, args.model, args.repeats, args.max_p95, on_result=observe_result
        )
    except (ValueError, httpx.HTTPError) as error:
        report = {
            "created_at": utc_now(),
            "phase": "M0",
            "mode": "blocked",
            "gate_passed": False,
            "error_type": type(error).__name__,
            "error": str(error)[:300],
        }
    report["resource_observations"] = {
        "sampling": "after_each_case_outside_case_latency",
        "peak_memory_measured": False,
        "host_swap_is_shared_with_other_apps": True,
        "samples": resources,
    }
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print("Báo cáo:", destination.relative_to(ROOT))
    print("Qua cổng khả thi:", report["gate_passed"])
    if "summary" in report:
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    elif "error" in report:
        print("Còn vướng:", report["error"])
    return 0 if report["gate_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
