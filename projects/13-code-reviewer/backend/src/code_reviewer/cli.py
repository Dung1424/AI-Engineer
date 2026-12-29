"""CLI công cụ dòng lệnh cho Mây Guard: review --staged / --repo / --sample / --benchmark."""

from __future__ import annotations

import argparse
import sys

from code_reviewer.config import load_settings
from code_reviewer.domain.models import ReviewRequest
from code_reviewer.repositories.store import ReviewStore
from code_reviewer.services.reviewer import CodeReviewerService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="code-reviewer",
        description="Mây Guard CLI — AI Code Reviewer & PR Security Auditor",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Khởi tạo SQLite database cho lịch sử review")

    rev = sub.add_parser("review", help="Chạy review 4 tầng trên git diff hoặc PR mẫu")
    rev.add_argument("--repo", default=".", help="Đường dẫn thư mục git repo local")
    rev.add_argument(
        "--scope",
        choices=["working", "staged", "last_commit"],
        default="staged",
        help="Phạm vi git diff (mặc định: staged)",
    )
    rev.add_argument("--sample", default=None, help="ID của PR mẫu (VD: pr-01-sqli-secret)")
    rev.add_argument("--no-ai", action="store_true", help="Chỉ chạy quét tĩnh + AST + Heuristic (0 token)")

    bench = sub.add_parser("benchmark", help="Chạy Golden Benchmark đo Precision / Recall / F1")
    bench.add_argument("--use-ai", action="store_true", help="Bật gọi Cloudflare AI khi chạy benchmark")

    args = parser.parse_args(argv)
    settings = load_settings()
    store = ReviewStore(settings.db_path)
    service = CodeReviewerService(settings, store)

    if args.command == "init-db":
        store.init_db()
        print(f"Đã sẵn sàng DB tại {settings.db_path}")
        return 0

    if args.command == "benchmark":
        summary = service.run_golden_benchmark(use_ai=args.use_ai)
        print(
            f"Golden Benchmark: {summary.passed_cases}/{summary.total_cases} đạt | "
            f"Precision={summary.precision:.2f} Recall={summary.recall:.2f} F1={summary.f1:.2f}"
        )
        return 0 if summary.passed_cases == summary.total_cases else 1

    if args.command == "review":
        req = (
            ReviewRequest(sample_id=args.sample, use_ai=not args.no_ai)
            if args.sample
            else ReviewRequest(
                repo_path=args.repo,
                scan_mode="git_diff",
                git_scope=args.scope,
                use_ai=not args.no_ai,
            )
        )
        try:
            report = service.run_review(req, persist=True)
        except ValueError as exc:
            print(f"[LỖI] {exc}", file=sys.stderr)
            return 2
        print(report.markdown_comment)
        return 1 if report.decision == "BLOCK" else 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
