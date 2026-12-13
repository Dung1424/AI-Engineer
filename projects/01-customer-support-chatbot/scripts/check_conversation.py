"""Kiểm hội thoại qua API/DB riêng và model thật; lưu bằng chứng, không chạm DB đang dùng."""

import argparse
import json
from pathlib import Path

from support_chat.config import Settings
from support_chat.evaluation.conversation_cases import TEMPLATE_EXPECTATIONS, cases_for
from support_chat.evaluation.support_smoke import run_smoke

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit",
        type=int,
        choices=range(1, len(TEMPLATE_EXPECTATIONS) + 1),
        default=None,
    )
    parser.add_argument(
        "--case",
        dest="case_ids",
        action="append",
        choices=sorted(TEMPLATE_EXPECTATIONS),
        help="Chỉ chạy ca chỉ định; có thể lặp để chọn nhiều ca.",
    )
    args = parser.parse_args()

    def selected_cases(code, inaccessible):
        cases = cases_for(code, inaccessible)
        return [case for case in cases if not args.case_ids or case[0] in args.case_ids]

    selected_count = len(selected_cases("MAY-1001", "MAY-1002"))
    limit = min(args.limit or selected_count, selected_count)
    report = run_smoke(
        Settings(),
        ROOT / "backend/runtime/conversation-smoke",
        limit,
        case_factory=selected_cases,
        template_expectations=TEMPLATE_EXPECTATIONS,
        report_name="conversation-smoke-latest.json",
    )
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
