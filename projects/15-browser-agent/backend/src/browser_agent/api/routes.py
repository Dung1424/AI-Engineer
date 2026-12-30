"""Định tuyến FastAPI cho Mây Pilot: Web Sandbox (/sandbox/*), REST API phiên chạy, HITL Approve và SSE Stream."""

from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, StreamingResponse

from browser_agent.config import Settings, detect_installed_browsers
from browser_agent.domain.schemas import ApprovalDecisionRequest, RemoteInteractRequest, RunRequest
from browser_agent.sandbox.pages import PORTAL_HTML, SHOP_HTML
from browser_agent.services.event_bus import RunEventBus
from browser_agent.services.pilot_service import PilotService, export_playwright_script, get_starter_tasks


def build_router(settings: Settings, service: PilotService, bus: RunEventBus) -> APIRouter:
    router = APIRouter()

    # ── Web Sandbox tích hợp ngay trên :8025 ───────────────────────────────────
    @router.get("/sandbox", response_class=HTMLResponse)
    @router.get("/sandbox/", response_class=HTMLResponse)
    def sandbox_shop() -> HTMLResponse:
        return HTMLResponse(content=SHOP_HTML)

    @router.get("/sandbox/portal", response_class=HTMLResponse)
    @router.get("/sandbox/portal/", response_class=HTMLResponse)
    def sandbox_portal() -> HTMLResponse:
        return HTMLResponse(content=PORTAL_HTML)

    # ── Health & Danh mục tác vụ mẫu ──────────────────────────────────────────
    @router.get("/api/health")
    def health() -> dict[str, object]:
        browsers = detect_installed_browsers()
        return {
            "status": "ok",
            "service": "may-pilot",
            "api_port": settings.api_port,
            "sandbox_base_url": settings.sandbox_base_url,
            "browsers": browsers,
            "providers": settings.available_providers,
            "vision_models": settings.vision_models,
            "vision_ready": bool(settings.vision_models),
            "default_browser": "chrome" if "chrome" in browsers else next(iter(browsers.keys()), "auto"),
        }

    @router.get("/api/tasks")
    def list_starter_tasks() -> dict[str, object]:
        return {"tasks": get_starter_tasks(settings.sandbox_base_url)}

    # ── Quản lý phiên chạy Browser Agent ──────────────────────────────────────
    @router.get("/api/runs")
    def list_runs() -> dict[str, object]:
        return {"runs": [r.model_dump() for r in service.list_runs(limit=30)]}

    @router.post("/api/runs")
    def create_run(req: RunRequest) -> dict[str, object]:
        record = service.start_run_async(req)
        return record.model_dump()

    @router.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, object]:
        record = service.get_run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên chạy Mây Pilot.")
        return record.model_dump()

    @router.post("/api/runs/{run_id}/approve")
    def approve_run(run_id: str, body: ApprovalDecisionRequest) -> dict[str, object]:
        ok, message = service.submit_approval(run_id, approved=body.approved, note=body.note)
        if not ok:
            raise HTTPException(status_code=409, detail=message)
        return {"ok": True, "message": message}

    @router.post("/api/runs/{run_id}/cancel")
    def cancel_run(run_id: str) -> dict[str, object]:
        ok, message = service.cancel_run(run_id)
        if not ok:
            raise HTTPException(status_code=404, detail=message)
        return {"ok": True, "message": message}

    @router.post("/api/runs/{run_id}/close-browser")
    def close_browser(run_id: str) -> dict[str, object]:
        ok, message = service.close_browser(run_id)
        if not ok:
            raise HTTPException(status_code=404, detail=message)
        return {"ok": True, "message": message}

    @router.post("/api/runs/{run_id}/interact")
    def interact_run(run_id: str, body: RemoteInteractRequest) -> dict[str, object]:
        ok, message = service.remote_interact(run_id, body.model_dump())
        if not ok:
            raise HTTPException(status_code=409, detail=message)
        return {"ok": True, "message": message}

    @router.get("/api/runs/{run_id}/export-script", response_class=PlainTextResponse)
    def export_script(run_id: str) -> PlainTextResponse:
        record = service.get_run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên chạy để xuất kịch bản.")
        code = export_playwright_script(record)
        return PlainTextResponse(
            content=code,
            headers={"Content-Disposition": f'attachment; filename="may_pilot_{run_id}.py"'},
        )

    @router.delete("/api/runs")
    def clear_all_runs() -> dict[str, object]:
        return {"ok": True, **service.clear_all_runs()}

    @router.post("/api/profile/reset")
    def reset_profile() -> dict[str, object]:
        return service.reset_persistent_profile()

    @router.delete("/api/runs/{run_id}")
    def delete_run(run_id: str) -> dict[str, object]:
        deleted = service.delete_run(run_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên chạy để xóa.")
        return {"ok": True}

    # ── Luồng sự kiện SSE thời gian thực ──────────────────────────────────────
    @router.get("/api/runs/{run_id}/stream")
    async def stream_run(run_id: str, request: Request) -> StreamingResponse:
        record = service.get_run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên chạy.")

        loop = asyncio.get_running_loop()
        queue = bus.subscribe(run_id, loop)

        async def _event_gen() -> AsyncGenerator[str, None]:
            try:
                # Gửi snapshot trạng thái ban đầu để UI đồng bộ ngay khi kết nối
                init_payload = {
                    "snapshot": record.model_dump(),
                }
                yield f"event: snapshot\ndata: {json.dumps(init_payload, ensure_ascii=False)}\n\n"

                if (
                    record.status in ("cancelled", "failed")
                    or (record.status == "completed" and not record.browser_open)
                    or (record.status == "blocked_captcha" and record.pending_approval is None)
                ):
                    yield "event: done\ndata: {}\n\n"
                    return

                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        item = await asyncio.wait_for(queue.get(), timeout=15.0)
                    except asyncio.TimeoutError:
                        yield ": keep-alive\n\n"
                        continue
                    if item is None:
                        yield "event: done\ndata: {}\n\n"
                        break
                    yield f"event: pilot\ndata: {json.dumps(item, ensure_ascii=False)}\n\n"
            finally:
                bus.unsubscribe(run_id, queue)

        return StreamingResponse(
            _event_gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # ── Ảnh chụp màn hình Set-of-Mark & HITL ─────────────────────────────────
    @router.get("/api/screenshots/{filename}")
    def get_screenshot(filename: str) -> FileResponse:
        # Chống path traversal tuyệt đối
        if "/" in filename or "\\" in filename or ".." in filename or not filename.endswith(".png"):
            raise HTTPException(status_code=400, detail="Tên tệp ảnh không hợp lệ.")
        target = (settings.screenshots_dir / filename).resolve()
        if target.parent != settings.screenshots_dir.resolve() or not target.exists():
            raise HTTPException(status_code=404, detail="Không tìm thấy ảnh chụp bước này.")
        return FileResponse(target, media_type="image/png")

    # ── Golden Eval 4/4 ──────────────────────────────────────────────────────
    @router.post("/api/eval")
    def run_eval() -> dict[str, object]:
        return service.run_golden_eval()

    return router
