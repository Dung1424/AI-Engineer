"""Kiểm kết nối, tool và JSON trên Cloudflare thật bằng dữ liệu mẫu, không sửa DB đang học."""

import json
import secrets
import sys
import tempfile
import time
from pathlib import Path

from support_chat.cli import initialize_database
from support_chat.config import Settings
from support_chat.database import create_database
from support_chat.domain.errors import AppError
from support_chat.maintenance import utc_now
from support_chat.providers.cloudflare import CloudflareProvider
from support_chat.repositories.orders import OrderRepository
from support_chat.seed import seed_database
from support_chat.services.auth import AuthService
from support_chat.services.store_tools import StoreTools

ROOT = Path(__file__).resolve().parents[1]


def main():
    settings = Settings()
    report = {
        "created_at": utc_now(),
        "provider": "cloudflare",
        "model": settings.cloudflare_model,
        "mode": "live_api_smoke",
        "not_m0_acceptance": True,
        "checks": [],
        "passed": False,
    }
    with tempfile.TemporaryDirectory(prefix="support-cloudflare-") as directory:
        settings = settings.model_copy(update={"database_path": Path(directory) / "smoke.sqlite3"})
        initialize_database(settings)
        engine, session_factory = create_database(settings.database_path)
        seed_database(session_factory)
        auth = AuthService(session_factory, settings)
        csrf, preauth = auth.bootstrap(None, "smoke")
        password = secrets.token_urlsafe(24)
        auth.register(preauth, "smoke@example.com", password, "smoke")
        _, raw, _ = auth.login(preauth, csrf, "smoke@example.com", password, "smoke")
        actor = auth.authenticate(raw)
        OrderRepository(session_factory).assign("MAY-1001", "smoke@example.com", True)
        provider = CloudflareProvider(settings, StoreTools(OrderRepository(session_factory)))
        try:
            for name, question, source_type in [
                ("greeting", "Xin chào", None),
                ("policy_tool", "Chính sách đổi trả của cửa hàng thế nào?", "policy"),
                (
                    "order_tool",
                    "Kiểm tra đơn MAY-1001.",
                    "order",
                ),
            ]:
                started = time.perf_counter()
                reply = provider.reply([{"role": "user", "content": question}], actor=actor)
                passed = bool(reply.content) and (
                    source_type is None or any(row["type"] == source_type for row in reply.sources)
                )
                report["checks"].append(
                    {
                        "name": name,
                        "passed": passed,
                        "elapsed_seconds": round(time.perf_counter() - started, 4),
                        "tool_calls": reply.tool_calls,
                        "model_rounds": reply.model_rounds,
                    }
                )
                if not passed:
                    raise ValueError("Model chưa gọi đúng công cụ trong tình huống mẫu.")
            started = time.perf_counter()
            message = provider.client.complete(
                [
                    {
                        "role": "user",
                        "content": 'Trả JSON theo schema, trường status có giá trị "ok".',
                    }
                ],
                settings.reply_timeout_seconds,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "type": "object",
                        "properties": {"status": {"type": "string", "enum": ["ok"]}},
                        "required": ["status"],
                        "additionalProperties": False,
                    },
                },
            )
            valid = json.loads(message["content"]) == {"status": "ok"}
            report["checks"].append(
                {
                    "name": "structured_json",
                    "passed": valid,
                    "elapsed_seconds": round(time.perf_counter() - started, 4),
                }
            )
            report["passed"] = valid
        except AppError as error:
            report.update(error_code=error.code, error=error.message)
        except (ValueError, KeyError, TypeError):
            report.update(
                error_code="smoke_validation_failed",
                error="Model chưa qua tự kiểm đầu ra.",
            )
        finally:
            provider.close()
            engine.dispose()
    destination = ROOT / "backend/runtime/cloudflare-smoke.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("Báo cáo:", destination.relative_to(ROOT))
    return 0 if report["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
