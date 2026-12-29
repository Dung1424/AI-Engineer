"""MCP Server (JSON-RPC 2.0 qua stdio) mở 2 tool `review_git_diff` và `audit_security` cho IDE/Agent."""

from __future__ import annotations

import json
import sys

from code_reviewer.config import load_settings
from code_reviewer.domain.models import ReviewRequest
from code_reviewer.repositories.store import ReviewStore
from code_reviewer.services.reviewer import CodeReviewerService

TOOLS = [
    {
        "name": "review_git_diff",
        "description": "Chạy pipeline 4 tầng (Diff/AST -> Quét tĩnh -> LLM -> Grounding Verifier) trên unified git diff.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "diff_text": {"type": "string", "description": "Chuỗi unified git diff"},
                "title": {"type": "string", "description": "Tiêu đề PR/commit"},
                "use_ai": {"type": "boolean", "default": True},
            },
            "required": ["diff_text"],
        },
    },
    {
        "name": "audit_security",
        "description": "Kiểm tra nhanh lỗ hổng bảo mật trên git repo local (working/staged/last_commit) và trả báo cáo Markdown.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_path": {"type": "string", "description": "Đường dẫn tuyệt đối tới git repo"},
                "git_scope": {
                    "type": "string",
                    "enum": ["working", "staged", "last_commit"],
                    "default": "staged",
                },
            },
            "required": ["repo_path"],
        },
    },
]


def handle_rpc_request(request: dict, service: CodeReviewerService) -> dict | None:
    req_id = request.get("id")
    method = request.get("method", "")
    params = request.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "may-guard-code-reviewer", "version": "0.1.0"},
                "capabilities": {"tools": {}},
            },
        }

    if method == "notifications/initialized":
        return None

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            if name == "review_git_diff":
                report = service.run_review(
                    ReviewRequest(
                        title=arguments.get("title", "MCP Diff Review"),
                        diff_text=arguments.get("diff_text", ""),
                        use_ai=bool(arguments.get("use_ai", True)),
                    ),
                    persist=False,
                )
            elif name == "audit_security":
                report = service.run_review(
                    ReviewRequest(
                        repo_path=arguments.get("repo_path", "."),
                        git_scope=arguments.get("git_scope", "staged"),
                        use_ai=False,
                    ),
                    persist=False,
                )
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Không hỗ trợ tool: {name}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": report.markdown_comment}],
                    "isError": report.decision == "BLOCK",
                },
            }
        except ValueError as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Lỗi đầu vào: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method không hỗ trợ: {method}"},
    }


def main() -> int:
    settings = load_settings()
    store = ReviewStore(settings.db_path)
    service = CodeReviewerService(settings, store)

    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        reply = handle_rpc_request(req, service)
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
