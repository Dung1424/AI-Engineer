"""Dịch vụ trung tâm quản lý phiên Anthropic Orchestrator–Worker Research, HITL Plan Approval, SSE và Golden Eval."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from multi_agent_research.config import Settings, get_settings
from multi_agent_research.crew.orchestrator import (
    DeepResearchOrchestrator,
    estimate_complexity_and_default_plan,
)
from multi_agent_research.domain.schemas import (
    AgentEvent,
    ApprovePlanRequest,
    InternalDocInput,
    RunRecord,
    RunRequest,
    RunSummary,
    SubagentSpec,
    TaskCard,
)
from multi_agent_research.services.event_bus import RunEventBus
from multi_agent_research.storage.repository import RunRepository
from multi_agent_research.tools.web_tools import is_safe_public_url


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ResearchService:
    """Điểm vào duy nhất cho FastAPI Web Studio, SSE Stream và CLI."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.repo = RunRepository(self.settings.db_path)
        self.bus = RunEventBus()

    def _create_initial_record(self, req: RunRequest) -> RunRecord:
        now = _now_iso()
        run_id = f"res-{uuid.uuid4().hex[:10]}"
        query_clean = req.query.strip()
        # Tạo sẵn Task PLAN ngay tại t=0 để giao diện lập tức hiển thị phản hồi tức thì
        init_plan_task = TaskCard(
            task_id="PLAN",
            title="Phân rã câu hỏi & Effort Scaling (Lead Orchestrator)",
            description="Đánh giá độ khó câu hỏi và đẻ động 2–5 Subagent có góc nhìn không trùng lặp.",
            owner_agent="lead_orchestrator",
            agent_label="Lead Orchestrator",
            stage="planning",
            status="in_progress",
            model_tier="lead",
            active_action="Lead Orchestrator đang phân tích câu hỏi…",
            started_at=now,
        )
        return RunRecord(
            run_id=run_id,
            query=query_clean,
            require_plan_approval=req.require_plan_approval,
            max_subagents=req.max_subagents,
            use_ai=req.use_ai,
            use_web_search=req.use_web_search,
            simulate_citation_demo=req.simulate_citation_demo,
            internal_docs=req.internal_docs,
            status="planning",
            tasks=[init_plan_task],
            created_at=now,
            updated_at=now,
        )

    def _make_updater(self):
        def on_update(snapshot: RunRecord, event: AgentEvent | None) -> None:
            self.repo.save(snapshot)
            if event is not None:
                self.bus.publish(
                    snapshot.run_id,
                    {
                        "type": event.event_type,
                        "event": event.model_dump(),
                        "status": snapshot.status,
                        "plan": snapshot.plan.model_dump() if snapshot.plan else None,
                        "tasks": [t.model_dump() for t in snapshot.tasks],
                        "metrics": snapshot.metrics.model_dump(),
                    },
                )

        return on_update

    def _run_plan_worker(self, record: RunRecord, req: RunRequest, cancel_event: threading.Event) -> RunRecord:
        orch = DeepResearchOrchestrator(
            settings=self.settings,
            on_update=self._make_updater(),
            cancel_event=cancel_event,
        )
        try:
            final_rec = orch.plan_research(record, req)
            self.repo.save(final_rec)
            return final_rec
        finally:
            self.bus.close_run(record.run_id)

    def start_run_async(self, req: RunRequest) -> RunRecord:
        """Tạo phiên tức thì và chạy Lead Planner (sau đó dừng chờ duyệt hoặc tự chạy luôn tùy cấu hình)."""

        record = self._create_initial_record(req)
        self.repo.save(record)
        cancel_event = self.bus.register_run(record.run_id)
        worker = threading.Thread(
            target=self._run_plan_worker,
            args=(record, req, cancel_event),
            daemon=True,
            name=f"deep-research-plan-{record.run_id}",
        )
        worker.start()
        return record

    def run_sync(self, req: RunRequest) -> RunRecord:
        """Chạy đồng bộ tới khi hoàn tất (hoặc dừng ở awaiting_approval nếu require_plan_approval=True)."""

        record = self._create_initial_record(req)
        self.repo.save(record)
        cancel_event = self.bus.register_run(record.run_id)
        return self._run_plan_worker(record, req, cancel_event)

    def _run_execute_worker(
        self,
        record: RunRecord,
        approved: ApprovePlanRequest,
        cancel_event: threading.Event,
    ) -> RunRecord:
        orch = DeepResearchOrchestrator(
            settings=self.settings,
            on_update=self._make_updater(),
            cancel_event=cancel_event,
        )
        try:
            final_rec = orch.execute_approved_plan(record, approved)
            self.repo.save(final_rec)
            return final_rec
        finally:
            self.bus.close_run(record.run_id)

    def approve_plan_async(self, run_id: str, approved: ApprovePlanRequest) -> RunRecord | None:
        """Nhận kế hoạch Subagent người dùng đã duyệt/chỉnh sửa và thả chạy song song trên luồng nền."""

        record = self.repo.get(run_id)
        if not record or record.status not in ("awaiting_approval", "completed", "cancelled"):
            return None
        record.status = "running"
        self.repo.save(record)
        cancel_event = self.bus.register_run(record.run_id)
        worker = threading.Thread(
            target=self._run_execute_worker,
            args=(record, approved, cancel_event),
            daemon=True,
            name=f"deep-research-exec-{record.run_id}",
        )
        worker.start()
        return record

    def approve_plan_sync(self, run_id: str, approved: ApprovePlanRequest) -> RunRecord | None:
        """Duyệt & chạy đồng bộ tới khi hoàn tất (dùng cho kiểm thử & CLI)."""

        record = self.repo.get(run_id)
        if not record:
            return None
        cancel_event = self.bus.register_run(record.run_id)
        return self._run_execute_worker(record, approved, cancel_event)

    def cancel_run(self, run_id: str) -> dict[str, Any]:
        record = self.repo.get(run_id)
        if not record:
            return {"ok": False, "error": "Không tìm thấy phiên nghiên cứu."}
        if record.status in ("completed", "cancelled", "failed"):
            return {"ok": True, "cancelled": False, "status": record.status}
        signaled = self.bus.request_cancel(run_id)
        return {"ok": True, "cancelled": signaled, "status": "cancelling"}

    def get_run(self, run_id: str) -> RunRecord | None:
        return self.repo.get(run_id)

    def list_runs(self, limit: int = 30) -> list[RunSummary]:
        return self.repo.list_summaries(limit=limit)

    def delete_run(self, run_id: str) -> bool:
        return self.repo.delete(run_id)

    def run_golden_eval(self) -> dict[str, Any]:
        """Bộ 4 bài kiểm chuẩn Golden Eval đo đúng 4 năng lực cốt lõi của Anthropic Research."""

        cases: list[dict[str, Any]] = []

        # Case 1: Effort Scaling (câu đơn giản -> 2 Subagent; câu phức tạp đa chiều -> 4–5 Subagent)
        p_simple = estimate_complexity_and_default_plan("vLLM là gì?", max_subagents=5)
        p_complex = estimate_complexity_and_default_plan(
            "So sánh kiến trúc, ưu nhược điểm, chi phí vận hành, benchmark hiệu năng và rủi ro pháp lý giữa LangGraph và CrewAI trong production 2026",
            max_subagents=5,
        )
        ok1 = (
            p_simple.complexity == "simple"
            and len(p_simple.subagents) == 2
            and p_complex.complexity == "complex"
            and len(p_complex.subagents) >= 4
        )
        cases.append(
            {
                "id": "eval-01-effort-scaling",
                "title": "Effort Scaling: tự chọn 2 Subagent cho câu ngắn & 4–5 Subagent cho câu đa chiều",
                "passed": ok1,
                "grounding_score": 100 if ok1 else 0,
                "detail": f"Simple={len(p_simple.subagents)} SA ({p_simple.complexity}) · Complex={len(p_complex.subagents)} SA ({p_complex.complexity})",
            }
        )

        # Case 2: HITL Plan Approval + Context Compression từ tài liệu đính kèm thật
        doc_body = (
            "Kiến trúc Orchestrator-Worker của Anthropic giúp mỗi Subagent chạy ở cửa sổ ngữ cảnh tách biệt và nén dữ liệu trước khi gửi về Lead Agent. "
            "Thử nghiệm nội bộ cho thấy kết hợp model lớn cho Lead và model nhanh cho Worker tăng độ chính xác vượt trội trên tác vụ nghiên cứu mở. "
            "Ngoài ra cần giới hạn số vòng lặp tối đa và tách riêng Citation Agent để đối chiếu từng nguồn trích dẫn. "
            * 6
        )
        planned = self.run_sync(
            RunRequest(
                query="Đánh giá kiến trúc Orchestrator–Worker của Anthropic",
                require_plan_approval=True,
                max_subagents=3,
                use_ai=False,
                use_web_search=False,
                internal_docs=[InternalDocInput(name="anthropic_notes.md", content=doc_body)],
            )
        )
        custom_subs = [
            SubagentSpec(
                subagent_id="SA-1",
                name="Cơ chế nén ngữ cảnh",
                focus="Phân tích cách Subagent nén ngữ cảnh cô lập",
                queries=["Anthropic context compression"],
            ),
            SubagentSpec(
                subagent_id="SA-2",
                name="Model Routing & Citation",
                focus="Phân tích phân tầng model và Citation Agent",
                queries=["Anthropic citation agent model routing"],
            ),
        ]
        completed = self.approve_plan_sync(
            planned.run_id,
            ApprovePlanRequest(research_goal="Kiểm chứng HITL & nén ngữ cảnh", subagents=custom_subs),
        )
        ok2 = bool(
            planned.status == "awaiting_approval"
            and completed is not None
            and completed.status == "completed"
            and len(completed.subagent_briefs) == 2
            and completed.metrics.raw_chars_total > completed.metrics.compressed_chars_total
            and completed.citation_final is not None
            and completed.citation_final.decision == "APPROVE"
        )
        cases.append(
            {
                "id": "eval-02-hitl-and-compression",
                "title": "Duyệt kế hoạch HITL (tùy chỉnh Subagent) & Nén ngữ cảnh (Context Compression)",
                "passed": ok2,
                "grounding_score": completed.citation_final.grounding_score if (completed and completed.citation_final) else 0,
                "detail": (
                    f"Paused={planned.status} → Approved={completed.status if completed else '?'}, "
                    f"Nén {completed.metrics.raw_chars_total}→{completed.metrics.compressed_chars_total} ký tự "
                    f"({completed.metrics.compression_ratio_pct}%)"
                    if completed
                    else "Lỗi thực thi"
                ),
            }
        )

        # Case 3: Citation Verifier bắt lỗi bịa mã [S99] -> tự tạo task T-FIX -> V2 đạt APPROVE
        r3 = self.run_sync(
            RunRequest(
                query="So sánh vLLM và Cloud API",
                require_plan_approval=False,
                max_subagents=2,
                use_ai=False,
                use_web_search=False,
                simulate_citation_demo=True,
                internal_docs=[
                    InternalDocInput(
                        name="vllm_benchmark.md",
                        content="vLLM hỗ trợ Continuous Batching và FP8 quantization giúp giảm chi phí suy luận khi tải ổn định.",
                    )
                ],
            )
        )
        ok3 = bool(
            r3.citation_v1 is not None
            and r3.citation_v1.decision == "REVISE"
            and "S99" in r3.citation_v1.invalid_citations
            and r3.metrics.revisions_triggered == 1
            and any(t.task_id == "T-FIX" and t.status == "done" for t in r3.tasks)
            and r3.citation_final is not None
            and r3.citation_final.decision == "APPROVE"
        )
        cases.append(
            {
                "id": "eval-03-citation-reflection",
                "title": "Citation Verifier bắt trích dẫn ảo [S99] → tự mở T-FIX → V2 đạt APPROVE",
                "passed": ok3,
                "grounding_score": r3.citation_final.grounding_score if r3.citation_final else 0,
                "detail": (
                    f"V1={r3.citation_v1.decision if r3.citation_v1 else '?'} ({r3.citation_v1.grounding_score if r3.citation_v1 else 0}) → "
                    f"V2={r3.citation_final.decision if r3.citation_final else '?'} ({r3.citation_final.grounding_score if r3.citation_final else 0})"
                ),
            }
        )

        # Case 4: Tường lửa SSRF chặn tuyệt đối localhost, metadata AWS/GCP và file://
        blocked = [
            "http://127.0.0.1:8024/api/health",
            "http://169.254.169.254/latest/meta-data/",
            "http://localhost:5189/",
            "file:///etc/passwd",
        ]
        ok4 = all(not is_safe_public_url(u)[0] for u in blocked)
        cases.append(
            {
                "id": "eval-04-ssrf-firewall",
                "title": "Tường lửa SSRF chặn 4/4 URL nội bộ (127.0.0.1, 169.254.169.254, localhost, file://)",
                "passed": ok4,
                "grounding_score": 100 if ok4 else 0,
                "detail": "Chặn an toàn toàn bộ đích nội bộ" if ok4 else "Có đích chưa bị chặn",
            }
        )

        # Xóa 2 phiên sinh ra bởi Eval để không làm rác lịch sử người dùng
        self.delete_run(planned.run_id)
        self.delete_run(r3.run_id)

        passed_count = sum(1 for c in cases if c["passed"])
        return {
            "passed": passed_count,
            "total": len(cases),
            "pass_rate": round(passed_count / len(cases), 2),
            "cases": cases,
        }
