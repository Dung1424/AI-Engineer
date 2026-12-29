"""Giao diện dòng lệnh CLI cho Mini Anthropic Deep Research: init-db, run và eval."""

from __future__ import annotations

import argparse
import sys

from multi_agent_research.config import get_settings
from multi_agent_research.domain.prompts import STARTER_PROMPTS
from multi_agent_research.domain.schemas import RunRequest
from multi_agent_research.services.research_service import ResearchService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mây Research — CLI điều phối Orchestrator–Worker kiểu Anthropic")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init-db", help="Khởi tạo cơ sở dữ liệu SQLite.")
    sub.add_parser("eval", help="Chạy bộ 4 bài kiểm chuẩn Golden Eval.")

    p_run = sub.add_parser("run", help="Chạy 1 phiên Deep Research tự động (không chờ HITL).")
    p_run.add_argument("--query", default="", help="Câu hỏi nghiên cứu bất kỳ.")
    p_run.add_argument("--max-subagents", type=int, default=4, help="Số Subagent tối đa (2–5).")
    p_run.add_argument("--no-ai", action="store_true", help="Tắt Cloudflare AI (chạy Extractive Web).")
    p_run.add_argument("--no-web", action="store_true", help="Tắt tìm kiếm web DuckDuckGo.")
    p_run.add_argument("--demo-citation", action="store_true", help="Minh họa Citation Verifier bắt lỗi [S99] -> V2.")

    args = parser.parse_args(argv)
    service = ResearchService(get_settings())

    if args.cmd == "init-db":
        service.repo.init_db()
        print(f"Đã sẵn sàng SQLite: {service.settings.db_path}")
        return 0

    if args.cmd == "eval":
        res = service.run_golden_eval()
        for case in res["cases"]:
            mark = "PASS" if case["passed"] else "FAIL"
            print(f"[{mark}] {case['id']}: {case['title']} — {case['detail']}")
        print(f"Tổng kết Golden Eval: {res['passed']}/{res['total']} đạt (pass_rate={res['pass_rate']})")
        return 0 if res["passed"] == res["total"] else 1

    if args.cmd == "run":
        q = args.query.strip() or STARTER_PROMPTS[0]["query"]
        rec = service.run_sync(
            RunRequest(
                query=q,
                require_plan_approval=False,
                max_subagents=max(2, min(5, args.max_subagents)),
                use_ai=not args.no_ai,
                use_web_search=not args.no_web,
                simulate_citation_demo=args.demo_citation,
            )
        )
        cite = rec.citation_final or rec.citation_v1
        print(f"Run ID        : {rec.run_id}")
        print(f"Trạng thái    : {rec.status} ({rec.metrics.total_duration_ms / 1000:.2f}s)")
        print(f"Subagents     : {rec.metrics.subagents_spawned} (Follow-up: {rec.metrics.followup_spawned})")
        print(f"Nén ngữ cảnh  : {rec.metrics.raw_chars_total:,} -> {rec.metrics.compressed_chars_total:,} ký tự ({rec.metrics.compression_ratio_pct}%)")
        print(f"Grounding     : {cite.grounding_score if cite else 0}/100 ({cite.decision if cite else '—'})")
        return 0 if rec.status == "completed" else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
