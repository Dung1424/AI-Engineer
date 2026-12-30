"""Giao diện dòng lệnh `may-pilot` cho Mây Pilot — Browser Automation Agent."""

from __future__ import annotations

import argparse
import json
import sys

import uvicorn

from browser_agent.config import detect_installed_browsers, get_settings
from browser_agent.domain.schemas import RunRequest
from browser_agent.services.event_bus import RunEventBus
from browser_agent.services.pilot_service import PilotService
from browser_agent.storage.repository import RunRepository


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="may-pilot", description="Mây Pilot — Web Browser Automation Agent CLI")
    sub = parser.add_subparsers(dest="command")

    p_serve = sub.add_parser("serve", help="Khởi động máy chủ API + Sandbox Web (:8025)")
    p_serve.add_argument("--host", default=None)
    p_serve.add_argument("--port", type=int, default=None)

    p_run = sub.add_parser("run", help="Chạy 1 nhiệm vụ tự động hóa trình duyệt trực tiếp từ dòng lệnh")
    p_run.add_argument("goal", help="Mục tiêu cần Agent thực hiện trên trình duyệt")
    p_run.add_argument("--url", default="http://127.0.0.1:8025/sandbox/", help="URL khởi đầu")
    p_run.add_argument("--browser", choices=["chrome", "coccoc", "auto"], default="chrome")
    p_run.add_argument("--headed", action="store_true", help="Mở cửa sổ trình duyệt thật trên màn hình")
    p_run.add_argument("--max-steps", type=int, default=10)
    p_run.add_argument("--no-ai", action="store_true", help="Chạy bộ điều hướng thông minh không gọi LLM")
    p_run.add_argument("--no-vision", action="store_true", help="Chỉ gửi DOM chữ, không gửi ảnh chụp PNG cho AI")
    p_run.add_argument("--auto-approve", action="store_true", help="Tự động duyệt bước HITL trong chế độ CLI")

    sub.add_parser("eval", help="Chạy bộ đánh giá chuẩn Golden Eval (4 kịch bản thực chiến)")
    sub.add_parser("browsers", help="Kiểm tra các trình duyệt Chromium đã cài sẵn trên máy")

    args = parser.parse_args(argv)
    settings = get_settings()

    if args.command == "browsers":
        print(json.dumps(detect_installed_browsers(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "serve":
        uvicorn.run(
            "browser_agent.main:app",
            host=args.host or settings.api_host,
            port=args.port or settings.api_port,
            reload=False,
        )
        return 0

    repo = RunRepository(settings.db_path)
    bus = RunEventBus()
    service = PilotService(settings, repo, bus)

    if args.command == "eval":
        result = service.run_golden_eval()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["all_passed"] else 1

    if args.command == "run":
        def _cli_approval(_rid: str, _timeout: float) -> tuple[bool, str]:
            if args.auto_approve:
                return True, "Auto-approved via CLI"
            ans = input("\n[HITL] Phát hiện hành động nhạy cảm! Nhập 'y' để duyệt, phím khác để từ chối: ").strip().lower()
            return ans in ("y", "yes"), "CLI user decision"

        rec = service.run_sync(
            RunRequest(
                goal=args.goal,
                start_url=args.url,
                browser=args.browser,
                headed=args.headed,
                max_steps=args.max_steps,
                use_ai=not args.no_ai,
                use_vision=not args.no_vision,
            ),
            approval_callback=_cli_approval,
        )
        print(
            json.dumps(
                {
                    "run_id": rec.run_id,
                    "status": rec.status,
                    "steps": len(rec.steps),
                    "final_answer": rec.final_answer,
                    "extracted_items": rec.extracted_items,
                    "error": rec.error,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if rec.status == "completed" else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
