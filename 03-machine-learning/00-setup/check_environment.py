"""Kiểm tra môi trường, package học tập và dữ liệu; không train hoặc mở server."""

import importlib
import os
import platform
import sys
from pathlib import Path


def main():
    stage_root = Path(__file__).resolve().parents[1]
    os.environ.setdefault("MPLCONFIGDIR", str(stage_root / ".matplotlib-cache"))
    failures = []
    print("Python đang dùng:", sys.executable)
    print("Phiên bản:", platform.python_version())
    if not (3, 9) <= sys.version_info[:2] <= (3, 13):
        failures.append("Dùng Python 3.9–3.13 cho bộ bài này.")
    if sys.prefix == sys.base_prefix:
        print("Lưu ý: Python hiện không nằm trong venv; nên kích hoạt .venv trước.")
    for name in ["numpy", "pandas", "sklearn", "joblib", "matplotlib", "fastapi", "pydantic", "uvicorn", "httpx", "pytest", "ticket_ml"]:
        try:
            module = importlib.import_module(name)
        except ImportError as exc:
            failures.append(f"Thiếu/không nạp được {name}: {exc}")
        else:
            print(f"ĐẠT | {name}: {getattr(module, '__version__', 'package học tập')}")
            if name == "sklearn" and module.__version__ != "1.6.1":
                failures.append("Bài học và artifact đang dùng scikit-learn 1.6.1.")
    for filename in ["meals.csv", "tickets.csv"]:
        path = stage_root / "data" / filename
        if not path.is_file():
            failures.append(f"Thiếu dữ liệu: {path}")
        else:
            print(f"ĐẠT | CSV: {filename}")
    for failure in failures:
        print("CẦN SỬA |", failure)
    if failures:
        print("Xem 00-setup/README.md rồi kiểm tra lại trong đúng môi trường.")
        return 1
    print("Môi trường sẵn sàng. Bắt đầu bài 01.01; chưa cần chạy project cuối chặng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
