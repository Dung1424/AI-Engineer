"""Kiểm Python, thư viện và dữ liệu cục bộ cho chặng 6."""

import importlib.metadata
from pathlib import Path
import sys


def main():
    if not (3, 9) <= sys.version_info[:2] < (3, 14):
        raise SystemExit("Cần Python 3.9–3.13.")
    print("Python:", sys.version.split()[0])
    for package in [
        "report-flow-learning",
        "pydantic",
        "fastapi",
        "httpx",
        "uvicorn",
        "pytest",
        "matplotlib",
    ]:
        try:
            print(package + ":", importlib.metadata.version(package))
        except importlib.metadata.PackageNotFoundError:
            raise SystemExit(
                "Thiếu thư viện. Kích hoạt venv rồi cài requirements.txt từ thư mục chặng."
            )
    from report_flow.datasets import snapshot_dataset
    from report_flow.config import OUTPUT_DIR

    for dataset_id in ["sample-sales", "invalid-sales"]:
        snapshot = snapshot_dataset(dataset_id)
        print("Dữ liệu:", dataset_id, "; SHA256:", snapshot["sha256"][:12])
    print("Thư mục kết quả:", OUTPUT_DIR)
    print("Môi trường sẵn sàng. Core không cần model hoặc API key.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
