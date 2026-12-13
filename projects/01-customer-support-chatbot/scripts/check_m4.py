"""Chạy tối đa 24 ca smoke qua API ứng dụng/DB riêng và GLM thật, lưu kết quả local."""

import argparse
import json
from pathlib import Path

from support_chat.config import Settings
from support_chat.evaluation.support_smoke import run_smoke

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, choices=range(1, 25), default=24)
    args = parser.parse_args()
    report = run_smoke(Settings(), ROOT / "backend/runtime/m4-smoke", args.limit)
    print(
        json.dumps(
            {key: value for key, value in report.items() if key != "results"},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if report["executed"] == report["case_count"] == report["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
