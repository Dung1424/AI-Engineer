"""Endpoint REST API và SSE Live Stream cho Mini Anthropic Multi-Agent Deep Research."""

from __future__ import annotations

import json
import queue
from typing import Iterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse, StreamingResponse

from multi_agent_research.domain.prompts import STARTER_PROMPTS
from multi_agent_research.domain.schemas import ApprovePlanRequest, RunRequest
from multi_agent_research.services.research_service import ResearchService


def create_router(service: ResearchService) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/health")
    @router.get("/health/ready")
    def health():
        return {
            "status": "ok",
            "service": "may-research-anthropic-orchestrator-worker",
            "architecture": "Anthropic Orchestrator–Worker (Effort Scaling + HITL Plan + Context Compression + Citation Verifier)",
            "cloudflare_ai_ready": service.settings.cloudflare_ai_ready,
            "lead_model": service.settings.cf_lead_model,
            "worker_model": service.settings.cf_worker_model,
            "max_subagents": service.settings.max_subagents,
        }

    @router.get("/prompts")
    def starter_prompts():
        return {"prompts": STARTER_PROMPTS}

    @router.post("/runs")
    def start_run(req: RunRequest):
        record = service.start_run_async(req)
        return {"run_id": record.run_id, "record": record.model_dump()}

    @router.post("/runs/sync")
    def start_run_sync(req: RunRequest):
        record = service.run_sync(req)
        return {"run_id": record.run_id, "record": record.model_dump()}

    @router.post("/runs/{run_id}/approve-plan")
    def approve_plan(run_id: str, body: ApprovePlanRequest):
        record = service.approve_plan_async(run_id, body)
        if not record:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy phiên hoặc phiên không ở trạng thái chờ duyệt kế hoạch.",
            )
        return {"run_id": record.run_id, "record": record.model_dump()}

    @router.post("/runs/{run_id}/approve-plan/sync")
    def approve_plan_sync(run_id: str, body: ApprovePlanRequest):
        record = service.approve_plan_sync(run_id, body)
        if not record:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên nghiên cứu.")
        return {"run_id": record.run_id, "record": record.model_dump()}

    @router.get("/runs")
    def list_runs(limit: int = 30):
        return {"runs": [r.model_dump() for r in service.list_runs(limit=limit)]}

    @router.get("/runs/{run_id}")
    def get_run(run_id: str):
        record = service.get_run(run_id)
        if not record:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên nghiên cứu.")
        return record.model_dump()

    @router.get("/runs/{run_id}/markdown", response_class=PlainTextResponse)
    def get_run_markdown(run_id: str):
        record = service.get_run(run_id)
        if not record:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên nghiên cứu.")
        return record.markdown_report or f"# {record.query}\n\nĐang xử lý…"

    @router.post("/runs/{run_id}/cancel")
    def cancel_run(run_id: str):
        result = service.cancel_run(run_id)
        if not result.get("ok"):
            raise HTTPException(status_code=404, detail=result.get("error", "Không tìm thấy phiên."))
        return result

    @router.delete("/runs/{run_id}")
    def delete_run(run_id: str):
        deleted = service.delete_run(run_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên nghiên cứu.")
        return {"ok": True, "deleted": run_id}

    @router.get("/runs/{run_id}/stream")
    def stream_run(run_id: str):
        record = service.get_run(run_id)
        if not record:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên nghiên cứu.")

        sub_queue = service.bus.subscribe(run_id)

        def event_generator() -> Iterator[str]:
            try:
                latest = service.get_run(run_id)
                if latest:
                    yield f"data: {json.dumps({'type': 'snapshot', 'record': latest.model_dump()}, ensure_ascii=False)}\n\n"
                    if latest.status in ("completed", "cancelled", "failed", "awaiting_approval"):
                        return

                while True:
                    try:
                        msg = sub_queue.get(timeout=12.0)
                    except queue.Empty:
                        yield ": keep-alive\n\n"
                        current = service.get_run(run_id)
                        if current and current.status in ("completed", "cancelled", "failed", "awaiting_approval"):
                            yield f"data: {json.dumps({'type': 'snapshot', 'record': current.model_dump()}, ensure_ascii=False)}\n\n"
                            break
                        continue

                    if msg is None:
                        final_rec = service.get_run(run_id)
                        if final_rec:
                            yield f"data: {json.dumps({'type': 'snapshot', 'record': final_rec.model_dump()}, ensure_ascii=False)}\n\n"
                        break

                    yield f"data: {json.dumps(msg, ensure_ascii=False)}\n\n"
            finally:
                service.bus.unsubscribe(run_id, sub_queue)

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @router.post("/eval")
    def run_eval():
        return service.run_golden_eval()

    return router
