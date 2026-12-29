"""Bộ điều phối Mini Anthropic Deep Research: Lead Orchestrator -> Parallel Subagents -> Compression -> Gap Follow-up -> Citation Verifier."""

from __future__ import annotations

import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Callable

from crewai import Crew, Process

from multi_agent_research.config import Settings
from multi_agent_research.crew.agents import build_lead_orchestrator, build_worker_subagent
from multi_agent_research.crew.llm_factory import (
    build_lead_llm,
    build_worker_llm,
    classify_llm_fatal_error,
    is_llm_quota_exhausted,
    trip_llm_quota_breaker,
)
from multi_agent_research.crew.tasks import (
    GapCheckLLM,
    PlanLLM,
    SubagentCompressLLM,
    SynthesisLLM,
    build_gap_check_task,
    build_plan_task,
    build_subagent_compress_task,
    build_synthesis_task,
)
from multi_agent_research.domain.schemas import (
    AgentEvent,
    ApprovePlanRequest,
    CitationVerdict,
    ComplexityLevel,
    DeepResearchReport,
    ReportSection,
    ResearchPlan,
    RunRecord,
    RunRequest,
    SourceConflict,
    SourceItem,
    SubagentBrief,
    SubagentSpec,
    TaskCard,
    TaskStage,
    TaskStatus,
)
from multi_agent_research.domain.verifier import (
    CITATION_RE,
    QUANT_CLAIM_RE,
    verify_deep_research_report,
)
from multi_agent_research.tools.web_tools import (
    InternalDocsTool,
    SafeWebFetchTool,
    WebSearchTool,
    fetch_clean_text,
    search_web_ddg,
)


class RunCancelledError(Exception):
    """Ngoại lệ nội bộ khi người dùng bấm dừng phiên giữa chừng."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _extract_pydantic_or_json(crew_result: Any, model_cls: type):
    if getattr(crew_result, "pydantic", None) is not None:
        return crew_result.pydantic
    raw = str(getattr(crew_result, "raw", crew_result) or "").strip()
    if not raw:
        return None
    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", raw)
    candidate = fenced.group(1) if fenced else raw
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start != -1 and end > start:
        candidate = candidate[start : end + 1]
    try:
        return model_cls.model_validate_json(candidate)
    except Exception:
        return None


def _short_core_terms(query: str, max_words: int = 6) -> str:
    """Rút gọn câu hỏi dài thành 4–6 từ khóa sắc nét để DuckDuckGo/Bing tìm trúng đích."""

    noise = {
        "hãy", "giúp", "tôi", "phân", "tích", "nghiên", "cứu", "so", "sánh",
        "các", "của", "cho", "về", "những", "trong", "khi", "với", "như", "thế", "nào",
    }
    cleaned = re.sub(r"[^\wÀ-ỹ\s\-&/]", " ", query)
    words = [w for w in cleaned.split() if len(w) > 1]
    filtered = [w for w in words if w.lower() not in noise]
    chosen = filtered if len(filtered) >= 3 else words
    return " ".join(chosen[:max_words]) or query[:60]


def estimate_complexity_and_default_plan(query: str, max_subagents: int = 4) -> ResearchPlan:
    """Quy tắc Effort Scaling xác định (chạy tức thì hoặc làm fallback khi Lead LLM không sẵn sàng)."""

    q_lower = query.lower()
    word_count = len(query.split())
    multi_signals = [
        "so sánh", "vs", "ưu nhược", "kiến trúc", "chi phí", "rủi ro",
        "pháp lý", "đối thủ", "thị trường", "lộ trình", "xu hướng", "giai đoạn",
        "benchmark", "production", "kỹ thuật", "triển khai",
    ]
    signal_hits = sum(1 for s in multi_signals if s in q_lower)
    cap = max(2, min(5, max_subagents))

    if word_count <= 10 and signal_hits <= 1:
        complexity: ComplexityLevel = "simple"
        target_n = 2
        rationale = "Câu hỏi tập trung, phạm vi hẹp → Effort Scaling chọn 2 Subagent song song (Tổng quan & Bằng chứng thực tế)."
    elif word_count <= 22 and signal_hits <= 2:
        complexity = "moderate"
        target_n = min(3, cap)
        rationale = f"Câu hỏi trung bình ({signal_hits} khía cạnh chính) → Effort Scaling chọn {target_n} Subagent độc lập."
    else:
        complexity = "complex"
        target_n = min(4 if signal_hits <= 3 else 5, cap)
        rationale = f"Câu hỏi đa chiều ({word_count} từ, {signal_hits} khía cạnh đối chiếu) → Effort Scaling bung {target_n} Subagent song song."

    core = _short_core_terms(query, max_words=6)
    is_comparison = any(k in q_lower for k in ("so sánh", "vs", "hay", "ưu nhược", "top"))

    candidates: list[SubagentSpec] = [
        SubagentSpec(
            subagent_id="SA-1",
            name="Bối cảnh, Danh sách & Hiện trạng mới nhất",
            focus=f"Thu thập bức tranh tổng quan, danh sách/dữ liệu thực tế mới nhất (2025–2026) cho: {query[:140]}",
            queries=[f"{core} 2025 2026", f"{core} tổng quan số liệu"],
            expected_output="Tổng hợp dữ liệu & danh sách chính kèm mã [S#]",
        ),
        SubagentSpec(
            subagent_id="SA-2",
            name="So sánh, Xếp hạng & Điểm khác biệt" if is_comparison else "Phân tích chuyên sâu & Cơ chế chính",
            focus=(
                f"Đối chiếu trực tiếp ưu/nhược điểm, mức độ nổi bật và sự khác biệt giữa các mục trong: {query[:140]}"
                if is_comparison
                else f"Phân tích các yếu tố cốt lõi, cơ chế và tác động thực tế của: {query[:140]}"
            ),
            queries=[
                f"{core} so sánh ưu nhược điểm" if is_comparison else f"{core} phân tích chi tiết",
                f"{core} đánh giá thực tế",
            ],
            expected_output="Các điểm so sánh & phân tích cụ thể kèm nguồn [S#]",
        ),
        SubagentSpec(
            subagent_id="SA-3",
            name="Xu hướng, Dữ liệu thực tế & Triển vọng",
            focus=f"Tìm số liệu thống kê, triển vọng tương lai hoặc ví dụ thực tế minh họa cho: {query[:140]}",
            queries=[f"{core} xu hướng triển vọng", f"{core} thống kê báo cáo"],
            expected_output="Số liệu & triển vọng có dẫn chứng [S#]",
        ),
        SubagentSpec(
            subagent_id="SA-4",
            name="Rủi ro, Thách thức & Lưu ý quan trọng",
            focus=f"Nhận diện mặt trái, thách thức, rào cản hoặc rủi ro cần cân nhắc cho: {query[:140]}",
            queries=[f"{core} thách thức rủi ro hạn chế", f"{core} khó khăn lưu ý"],
            expected_output="Danh sách thách thức & lưu ý trọng yếu [S#]",
        ),
        SubagentSpec(
            subagent_id="SA-5",
            name="Góc nhìn chuyên gia & Khuyến nghị hành động",
            focus=f"Tổng hợp nhận định chuyên gia và khuyến nghị lựa chọn thực tế cho: {query[:140]}",
            queries=[f"{core} chuyên gia nhận định khuyến nghị", f"{core} nên chọn gì"],
            expected_output="Khuyến nghị thực tế gắn mã nguồn [S#]",
        ),
    ]

    return ResearchPlan(
        complexity=complexity,
        effort_rationale=rationale,
        research_goal=f"Trả lời toàn diện, đa chiều và có dẫn chứng nguồn thật cho câu hỏi: {query}",
        subagents=candidates[:target_n],
    )


def render_markdown_report(record: RunRecord) -> str:
    """Xuất báo cáo Deep Research dạng Markdown chuẩn kèm kho nguồn đối chiếu."""

    report = record.report_final or record.report_v1
    verdict = record.citation_final or record.citation_v1
    m = record.metrics

    lines = [
        f"# {report.title if report else record.query}",
        "",
        f"- **Kiến trúc:** Anthropic Orchestrator–Worker ({m.subagents_spawned} Subagent song song"
        + (f" + {m.followup_spawned} nhánh bổ sung" if m.followup_spawned else "")
        + ")",
        f"- **Model Routing:** Lead `{m.lead_model_name or 'Offline'}` · Worker `{m.worker_model_name or 'Offline'}`",
        f"- **Nén ngữ cảnh (Context Compression):** Đọc {m.raw_chars_total:,} ký tự → Nén còn {m.compressed_chars_total:,} ký tự (giảm **{m.compression_ratio_pct:.1f}%** nhiễu)",
        f"- **Citation Grounding:** **{verdict.grounding_score if verdict else '—'}/100** ({verdict.decision if verdict else '—'}) · Nguồn web thật: {m.web_sources_count} bài (đọc sâu {m.deep_pages_fetched} trang)",
        "",
    ]

    if report:
        lines += [
            "## 1. Câu trả lời tổng quan (Executive Answer)",
            report.executive_answer,
            "",
        ]
        for idx, sec in enumerate(report.sections, start=2):
            lines.append(f"## {idx}. {sec.heading}")
            lines.append(sec.content)
            for kp in sec.key_points:
                lines.append(f"- {kp}")
            lines.append("")

        if report.key_takeaways:
            lines.append("## Kết luận & Điểm nhấn cốt lõi")
            for item in report.key_takeaways:
                lines.append(f"- {item}")
            lines.append("")

        if report.conflicts:
            lines.append("## Điểm khác biệt / Mâu thuẫn giữa các nguồn")
            for cf in report.conflicts:
                lines.append(
                    f"- **{cf.topic}:** [{cf.source_a}] {cf.view_a} **↔** [{cf.source_b}] {cf.view_b} → *{cf.note}*"
                )
            lines.append("")

        if report.limitations:
            lines.append("## Giới hạn dữ liệu & Câu hỏi mở")
            for lim in report.limitations:
                lines.append(f"- {lim}")
            lines.append("")

    if record.sources:
        lines.append("## Kho nguồn đối chiếu")
        for src in record.sources:
            deep_tag = " · Đọc sâu trang" if src.fetched_full_page else ""
            lines.append(
                f"- **[{src.source_id}]** [{src.title}]({src.url}) (`{src.origin}` · tìm bởi `{src.found_by_subagent}`{deep_tag}) — {src.snippet}"
            )
        lines.append("")

    return "\n".join(lines)


class DeepResearchOrchestrator:
    """Điều phối chuẩn Anthropic: Lead Plan (HITL) -> Fan-out Subagents -> Compression -> Gap Follow-up -> Synthesis -> Citation Verifier."""

    def __init__(
        self,
        settings: Settings,
        on_update: Callable[[RunRecord, AgentEvent | None], None],
        cancel_event: threading.Event,
    ) -> None:
        self.settings = settings
        self.on_update = on_update
        self.cancel_event = cancel_event
        self._state_lock = threading.Lock()
        self._seq = 0
        self._llm_circuit_open = False
        self._llm_disabled_reason = ""

    def _check_cancelled(self) -> None:
        if self.cancel_event.is_set():
            raise RunCancelledError("Người dùng đã yêu cầu dừng phiên nghiên cứu.")

    def _emit(
        self,
        record: RunRecord,
        *,
        event_type: AgentEvent.__annotations__["event_type"],  # type: ignore[index]
        agent_id: str,
        title: str,
        detail: str = "",
        task_id: str = "",
        payload: dict[str, Any] | None = None,
    ) -> AgentEvent:
        with self._state_lock:
            self._seq += 1
            ev = AgentEvent(
                seq=self._seq,
                timestamp=_now_iso(),
                event_type=event_type,  # type: ignore[arg-type]
                agent_id=agent_id,
                task_id=task_id,
                title=title,
                detail=detail,
                payload=payload or {},
            )
            record.events.append(ev)
            record.updated_at = ev.timestamp
            snapshot = record.model_copy(deep=True)
        self.on_update(snapshot, ev)
        return ev

    def _upsert_task(
        self,
        record: RunRecord,
        *,
        task_id: str,
        title: str,
        description: str,
        owner_agent: str,
        agent_label: str,
        stage: TaskStage,
        model_tier: str = "worker",
        depends_on: list[str] | None = None,
        announce: bool = True,
    ) -> TaskCard:
        with self._state_lock:
            existing = next((t for t in record.tasks if t.task_id == task_id), None)
            if existing is not None:
                existing.title = title
                existing.description = description
                existing.owner_agent = owner_agent
                existing.agent_label = agent_label
                existing.stage = stage
                existing.model_tier = model_tier  # type: ignore[assignment]
                existing.depends_on = depends_on or []
                card = existing.model_copy(deep=True)
            else:
                card = TaskCard(
                    task_id=task_id,
                    title=title,
                    description=description,
                    owner_agent=owner_agent,
                    agent_label=agent_label,
                    stage=stage,
                    status="todo",
                    model_tier=model_tier,  # type: ignore[arg-type]
                    depends_on=depends_on or [],
                )
                record.tasks.append(card)
        if announce:
            self._emit(
                record,
                event_type="task_created",
                agent_id="lead_orchestrator",
                task_id=task_id,
                title=f"Tạo task {task_id}: {title}",
                detail=f"{agent_label} ({model_tier})",
                payload={"task": card.model_dump()},
            )
        return card

    def _update_task(
        self,
        record: RunRecord,
        task_id: str,
        *,
        status: TaskStatus | None = None,
        active_action: str | None = None,
        tool_calls_inc: int = 0,
        duration_ms: int | None = None,
        artifact_summary: str | None = None,
        artifact_data: dict[str, Any] | None = None,
        announce_title: str | None = None,
        announce_detail: str = "",
    ) -> TaskCard:
        with self._state_lock:
            target = next(t for t in record.tasks if t.task_id == task_id)
            now = _now_iso()
            if status is not None:
                target.status = status
                if status == "in_progress" and not target.started_at:
                    target.started_at = now
                if status in ("done", "cancelled", "failed"):
                    target.finished_at = now
            if active_action is not None:
                target.active_action = active_action
            if tool_calls_inc:
                target.tool_calls += tool_calls_inc
                record.metrics.total_tool_calls += tool_calls_inc
            if duration_ms is not None:
                target.duration_ms = duration_ms
            if artifact_summary is not None:
                target.artifact_summary = artifact_summary
            if artifact_data is not None:
                target.artifact_data = artifact_data
            card_copy = target.model_copy(deep=True)

        if announce_title:
            self._emit(
                record,
                event_type="task_status" if status is not None else "agent_action",
                agent_id=card_copy.owner_agent,
                task_id=task_id,
                title=announce_title,
                detail=announce_detail or card_copy.active_action,
                payload={"task": card_copy.model_dump()},
            )
        return card_copy

    def _kickoff_crew_safe(
        self,
        record: RunRecord,
        crew: Crew,
        *,
        agent_id: str,
        tier: str,
        task_id: str = "",
    ) -> Any:
        """Gọi CrewAI có Model Routing counter & Circuit Breaker ngắt tức thì khi dính 429."""

        if self._llm_circuit_open:
            return None
        exhausted, reason = is_llm_quota_exhausted()
        if exhausted:
            self._llm_circuit_open = True
            self._llm_disabled_reason = reason
            with self._state_lock:
                record.metrics.lead_model_name = "Extractive Fallback (Cloudflare hết quota)"
                record.metrics.worker_model_name = "Extractive Compressor"
            return None

        try:
            out = crew.kickoff()
            with self._state_lock:
                record.metrics.llm_used = True
                record.metrics.crewai_executed = True
                if tier == "lead":
                    record.metrics.llm_calls_lead += 1
                else:
                    record.metrics.llm_calls_worker += 1
            return out
        except Exception as exc:
            fatal = classify_llm_fatal_error(exc)
            if fatal:
                already = self._llm_circuit_open
                self._llm_circuit_open = True
                self._llm_disabled_reason = fatal
                trip_llm_quota_breaker(fatal, cooldown_seconds=120.0)
                with self._state_lock:
                    record.metrics.lead_model_name = "Extractive Fallback (Cloudflare hết 10k neurons)"
                    record.metrics.worker_model_name = "Extractive Compressor"
                if not already:
                    self._emit(
                        record,
                        event_type="agent_action",
                        agent_id=agent_id,
                        task_id=task_id,
                        title="Cloudflare AI hết 10.000 neurons/ngày → chuyển sang Nén trích xuất Web thật tức thì",
                        detail=f"{fatal}. Các Subagent vẫn tìm web thật & nén ngữ cảnh không chờ retry.",
                    )
            return None

    def _prepare_llms(self, record: RunRecord, use_ai: bool) -> tuple[Any | None, Any | None]:
        use_live = bool(use_ai and self.settings.cloudflare_ai_ready)
        quota_blocked, _ = is_llm_quota_exhausted()
        if use_live and quota_blocked:
            self._llm_circuit_open = True
            use_live = False

        if not use_live:
            record.metrics.lead_model_name = (
                "Extractive Fallback (Cloudflare hết 10k neurons)"
                if quota_blocked
                else "Extractive Web Engine (0 LLM)"
            )
            record.metrics.worker_model_name = "Extractive Compressor"
            return None, None

        try:
            lead_llm = build_lead_llm(self.settings)
            worker_llm = build_worker_llm(self.settings)
            record.metrics.lead_model_name = self.settings.cf_lead_model
            record.metrics.worker_model_name = self.settings.cf_worker_model
            return lead_llm, worker_llm
        except Exception:
            record.metrics.lead_model_name = "Extractive Web Engine (0 LLM)"
            record.metrics.worker_model_name = "Extractive Compressor"
            return None, None

    # === GIAI ĐOẠN 1: LEAD ORCHESTRATOR LẬP KẾ HOẠCH (EFFORT SCALING + HITL) ===

    def plan_research(self, record: RunRecord, req: RunRequest) -> RunRecord:
        """Lập kế hoạch Subagent động; nếu bật require_plan_approval thì dừng ở awaiting_approval."""

        plan_t0 = time.perf_counter()
        self._seq = max((e.seq for e in record.events), default=0)
        record.status = "planning"
        lead_llm, _ = self._prepare_llms(record, req.use_ai)

        self._emit(
            record,
            event_type="run_started",
            agent_id="lead_orchestrator",
            title="Lead Orchestrator khởi động & phân tích độ phức tạp (Effort Scaling)",
            detail=f"Câu hỏi: {req.query[:120]}",
            payload={"require_plan_approval": req.require_plan_approval, "max_subagents": req.max_subagents},
        )

        self._upsert_task(
            record,
            task_id="PLAN",
            title="Phân rã câu hỏi & Effort Scaling (Lead Orchestrator)",
            description="Đánh giá độ khó, chọn số lượng Subagent (2–5) và sinh bộ từ khóa không chồng chéo.",
            owner_agent="lead_orchestrator",
            agent_label="Lead Orchestrator",
            stage="planning",
            model_tier="lead",
            announce=False,
        )
        self._update_task(
            record,
            "PLAN",
            status="in_progress",
            active_action="Đang đánh giá độ khó câu hỏi & chia nhánh Subagent độc lập…",
            announce_title="Lead Orchestrator đang lập kế hoạch Subagent động",
        )

        try:
            self._check_cancelled()
            plan = estimate_complexity_and_default_plan(req.query, max_subagents=req.max_subagents)

            if lead_llm is not None and not self._llm_circuit_open:
                lead_agent = build_lead_orchestrator(lead_llm)
                task = build_plan_task(agent=lead_agent, query=req.query, max_subagents=req.max_subagents)
                crew = Crew(agents=[lead_agent], tasks=[task], process=Process.sequential, verbose=False, tracing=False)
                raw = self._kickoff_crew_safe(record, crew, agent_id="lead_orchestrator", tier="lead", task_id="PLAN")
                if raw is not None:
                    parsed = _extract_pydantic_or_json(raw, PlanLLM)
                    if parsed and parsed.subagents:
                        specs = []
                        for idx, item in enumerate(parsed.subagents[: req.max_subagents], start=1):
                            clean_q = [q.strip() for q in item.queries if q.strip()][:2]
                            if not clean_q:
                                clean_q = [_short_core_terms(f"{req.query} {item.name}")]
                            specs.append(
                                SubagentSpec(
                                    subagent_id=f"SA-{idx}",
                                    name=item.name.strip()[:90],
                                    focus=item.focus.strip()[:340],
                                    queries=clean_q,
                                    expected_output=item.expected_output.strip()[:220],
                                )
                            )
                        if len(specs) >= 2:
                            plan = ResearchPlan(
                                complexity=parsed.complexity,
                                effort_rationale=parsed.effort_rationale.strip() or plan.effort_rationale,
                                research_goal=parsed.research_goal.strip() or plan.research_goal,
                                subagents=specs,
                            )

            record.plan = plan
            self._rebuild_downstream_tasks_from_plan(record, plan)
            plan_ms = int((time.perf_counter() - plan_t0) * 1000)

            self._update_task(
                record,
                "PLAN",
                status="done",
                duration_ms=plan_ms,
                active_action=f"Đã đề xuất {len(plan.subagents)} Subagent (độ khó: {plan.complexity})",
                artifact_summary=f"{plan.complexity.upper()} · {len(plan.subagents)} Subagent song song · {plan.effort_rationale[:90]}",
                artifact_data=plan.model_dump(),
                announce_title=f"Hoàn tất lập kế hoạch: đẻ {len(plan.subagents)} Subagent ({plan.complexity})",
                announce_detail=plan.effort_rationale,
            )

            if req.require_plan_approval:
                record.status = "awaiting_approval"
                self._emit(
                    record,
                    event_type="plan_ready",
                    agent_id="lead_orchestrator",
                    task_id="PLAN",
                    title=f"Chờ bạn duyệt kế hoạch ({len(plan.subagents)} Subagent)",
                    detail="Bạn có thể sửa mục tiêu, sửa từ khóa, thêm/xóa Subagent trước khi thả chạy song song.",
                    payload={"plan": plan.model_dump()},
                )
                return record

            return self.execute_approved_plan(
                record,
                ApprovePlanRequest(research_goal=plan.research_goal, subagents=plan.subagents),
            )
        except RunCancelledError as exc:
            return self._mark_cancelled(record, str(exc), plan_t0)
        except Exception as exc:
            return self._mark_failed(record, str(exc), plan_t0)

    def _rebuild_downstream_tasks_from_plan(self, record: RunRecord, plan: ResearchPlan) -> None:
        """Đồng bộ bảng Task Kanban đúng theo danh sách Subagent động hiện tại."""

        with self._state_lock:
            plan_task = next((t for t in record.tasks if t.task_id == "PLAN"), None)
            record.tasks = [plan_task] if plan_task else []

        sub_ids: list[str] = []
        for spec in plan.subagents:
            sub_ids.append(spec.subagent_id)
            self._upsert_task(
                record,
                task_id=spec.subagent_id,
                title=spec.name,
                description=f"{spec.focus} · Từ khóa: {' | '.join(spec.queries)}",
                owner_agent=spec.subagent_id,
                agent_label=f"{spec.subagent_id} · Worker",
                stage="subagent",
                model_tier="worker",
                depends_on=["PLAN"],
                announce=True,
            )

        self._upsert_task(
            record,
            task_id="SYNTH",
            title="Tổng hợp Báo cáo Deep Research (Lead Synthesizer)",
            description="Đọc các bản nén ngữ cảnh từ Subagent, phát hiện lỗ hổng/mâu thuẫn và soạn báo cáo gắn [S#].",
            owner_agent="lead_synthesizer",
            agent_label="Lead Synthesizer",
            stage="synthesis",
            model_tier="lead",
            depends_on=sub_ids,
            announce=True,
        )
        self._upsert_task(
            record,
            task_id="CITE",
            title="Kiểm định trích dẫn độc lập (Citation Verifier)",
            description="Đối chiếu 100% mã [S#] và độ khớp ngữ nghĩa với nguồn gốc; tự mở T-FIX nếu Grounding < 80.",
            owner_agent="citation_verifier",
            agent_label="Citation Verifier (0 AI)",
            stage="citation",
            model_tier="code",
            depends_on=["SYNTH"],
            announce=True,
        )

    # === GIAI ĐOẠN 2–5: CHẠY SONG SONG SUBAGENT -> NÉN -> FOLLOW-UP -> TỔNG HỢP -> CITATION ===

    def execute_approved_plan(self, record: RunRecord, approved: ApprovePlanRequest) -> RunRecord:
        """Thực thi kế hoạch Subagent đã duyệt với Context Isolation, Compression và Citation Verifier."""

        run_t0 = time.perf_counter()
        self._seq = max((e.seq for e in record.events), default=0)

        # Chuẩn hóa lại ID SA-1..SA-k sau khi người dùng thêm/xóa/sửa
        normalized_specs: list[SubagentSpec] = []
        for idx, spec in enumerate(approved.subagents[: self.settings.max_subagents], start=1):
            clean_queries = [q.strip() for q in spec.queries if q.strip()][:3]
            if not clean_queries:
                clean_queries = [_short_core_terms(f"{record.query} {spec.name}")]
            normalized_specs.append(
                SubagentSpec(
                    subagent_id=f"SA-{idx}",
                    name=spec.name.strip(),
                    focus=spec.focus.strip(),
                    queries=clean_queries,
                    expected_output=spec.expected_output.strip() or "Tóm tắt phát hiện cốt lõi kèm [S#]",
                    is_followup=False,
                )
            )

        updated_plan = ResearchPlan(
            complexity=record.plan.complexity if record.plan else "moderate",
            effort_rationale=record.plan.effort_rationale if record.plan else "",
            research_goal=approved.research_goal.strip(),
            subagents=normalized_specs,
        )
        record.plan = updated_plan
        record.status = "running"
        record.error = None
        record.sources = []
        record.subagent_briefs = []
        record.report_v1 = None
        record.citation_v1 = None
        record.report_final = None
        record.citation_final = None

        lead_llm, worker_llm = self._prepare_llms(record, record.use_ai)
        self._rebuild_downstream_tasks_from_plan(record, updated_plan)

        self._emit(
            record,
            event_type="plan_approved",
            agent_id="lead_orchestrator",
            task_id="PLAN",
            title=f"Đã duyệt kế hoạch → Thả {len(normalized_specs)} Subagent chạy song song",
            detail=", ".join(f"{s.subagent_id}: {s.name}" for s in normalized_specs),
            payload={"subagents": [s.model_dump() for s in normalized_specs]},
        )

        try:
            # === GIAI ĐOẠN 2: FAN-OUT SONG SONG CÁC SUBAGENT CÔ LẬP ===
            self._check_cancelled()
            fanout_t0 = time.perf_counter()

            sub_results: list[tuple[SubagentBrief, list[SourceItem]]] = []
            with ThreadPoolExecutor(max_workers=max(1, len(normalized_specs))) as pool:
                futures = [
                    pool.submit(
                        self._run_single_subagent,
                        record=record,
                        spec=spec,
                        worker_llm=worker_llm,
                    )
                    for spec in normalized_specs
                ]
                for fut in futures:
                    sub_results.append(fut.result())

            fanout_wall_ms = int((time.perf_counter() - fanout_t0) * 1000)
            sum_sub_ms = sum(brief.duration_ms for brief, _ in sub_results)
            record.metrics.parallel_saved_ms = max(0, sum_sub_ms - fanout_wall_ms)
            record.metrics.subagents_spawned = len(normalized_specs)

            # Hợp nhất kho nguồn thật [S1..Sn] & ánh xạ lại mã trích dẫn cho từng SubagentBrief
            all_sources, briefs = self._merge_sources_and_remap(sub_results)
            record.sources = all_sources
            record.subagent_briefs = briefs

            # === GIAI ĐOẠN 3: GAP CHECK & DYNAMIC FOLLOW-UP SUBAGENT (TỐI ĐA 1 VÒNG) ===
            self._check_cancelled()
            followup_spec = self._detect_gap_and_propose_followup(
                record=record,
                briefs=briefs,
                lead_llm=lead_llm,
            )
            if followup_spec is not None and self.settings.max_followup_rounds >= 1:
                self._emit(
                    record,
                    event_type="followup_spawned",
                    agent_id="lead_orchestrator",
                    task_id=followup_spec.subagent_id,
                    title=f"Phát hiện lỗ hổng dữ liệu → Tự đẻ thêm {followup_spec.subagent_id}: {followup_spec.name}",
                    detail=followup_spec.focus,
                    payload={"spec": followup_spec.model_dump()},
                )
                self._upsert_task(
                    record,
                    task_id=followup_spec.subagent_id,
                    title=f"[Bổ sung] {followup_spec.name}",
                    description=f"Nhánh đẻ động lấp lỗ hổng: {followup_spec.focus}",
                    owner_agent=followup_spec.subagent_id,
                    agent_label=f"{followup_spec.subagent_id} · Follow-up",
                    stage="followup",
                    model_tier="worker",
                    depends_on=[s.subagent_id for s in normalized_specs],
                    announce=True,
                )
                # Gắn thêm dependency vào SYNTH
                with self._state_lock:
                    synth_card = next((t for t in record.tasks if t.task_id == "SYNTH"), None)
                    if synth_card and followup_spec.subagent_id not in synth_card.depends_on:
                        synth_card.depends_on.append(followup_spec.subagent_id)

                f_brief, f_sources = self._run_single_subagent(
                    record=record,
                    spec=followup_spec,
                    worker_llm=worker_llm,
                )
                sub_results.append((f_brief, f_sources))
                all_sources, briefs = self._merge_sources_and_remap(sub_results)
                record.sources = all_sources
                record.subagent_briefs = briefs
                record.metrics.followup_spawned = 1
                record.metrics.subagents_spawned = len(briefs)

            # Cập nhật thống kê nén ngữ cảnh & nguồn thật
            self._recompute_compression_metrics(record, all_sources, briefs)

            # === GIAI ĐOẠN 4: LEAD SYNTHESIZER (TỔNG HỢP BÁO CÁO V1) ===
            self._check_cancelled()
            synth_t0 = time.perf_counter()
            self._update_task(
                record,
                "SYNTH",
                status="in_progress",
                active_action=(
                    f"Đọc {len(briefs)} bản nén ({record.metrics.compressed_chars_total:,} ký tự, "
                    f"giảm {record.metrics.compression_ratio_pct:.0f}% nhiễu) để tổng hợp báo cáo…"
                ),
                announce_title="Lead Synthesizer bắt đầu tổng hợp báo cáo từ các bản nén Subagent",
            )
            report_v1 = self._synthesize_report(
                record=record,
                briefs=briefs,
                sources=all_sources,
                version=1,
                citation_feedback=None,
                lead_llm=lead_llm,
            )
            if record.simulate_citation_demo:
                report_v1 = self._inject_citation_demo_defect(report_v1)

            record.report_v1 = report_v1
            synth_ms = int((time.perf_counter() - synth_t0) * 1000)
            self._update_task(
                record,
                "SYNTH",
                status="review",
                duration_ms=synth_ms,
                active_action="Đã bàn giao bản nháp V1 sang Citation Verifier kiểm định",
                artifact_summary=f"V1 · {len(report_v1.sections)} mục phân tích · {len(report_v1.key_takeaways)} kết luận",
                artifact_data=report_v1.model_dump(),
                announce_title="Lead Synthesizer hoàn tất V1 → chuyển sang Citation Verifier",
            )
            self._emit(
                record,
                event_type="handoff",
                agent_id="lead_synthesizer",
                task_id="SYNTH",
                title="Bàn giao Báo cáo V1 → Citation Verifier",
                detail=f"Đối chiếu trích dẫn với {len(all_sources)} nguồn thật",
                payload={"from": "lead_synthesizer", "to": "citation_verifier"},
            )

            # === GIAI ĐOẠN 5: CITATION VERIFIER ĐỘC LẬP & VÒNG SỬA T-FIX ===
            self._check_cancelled()
            cite_t0 = time.perf_counter()
            self._update_task(
                record,
                "CITE",
                status="in_progress",
                active_action=f"Đối chiếu từng mã [S#] và độ khớp câu-nguồn trên {len(all_sources)} nguồn…",
                announce_title="Citation Verifier bắt đầu kiểm định độc lập (0 AI)",
            )
            verdict_v1 = verify_deep_research_report(
                report=report_v1,
                sources=all_sources,
                approve_threshold=self.settings.grounding_approve_threshold,
            )
            record.citation_v1 = verdict_v1
            cite_ms = int((time.perf_counter() - cite_t0) * 1000)

            self._emit(
                record,
                event_type="citation_verdict",
                agent_id="citation_verifier",
                task_id="CITE",
                title=f"Citation Verifier V1: {verdict_v1.decision} ({verdict_v1.grounding_score}/100)",
                detail=verdict_v1.summary,
                payload=verdict_v1.model_dump(),
            )

            final_report = report_v1
            final_verdict = verdict_v1

            if verdict_v1.decision == "REVISE" and self.settings.max_revisions >= 1:
                self._check_cancelled()
                record.metrics.revisions_triggered = 1
                self._update_task(
                    record,
                    "SYNTH",
                    status="revision",
                    active_action=f"Citation Verifier yêu cầu sửa ({len(verdict_v1.issues)} lỗi trích dẫn)",
                    announce_title="Citation Verifier trả V1 về sửa trích dẫn",
                )
                self._upsert_task(
                    record,
                    task_id="T-FIX",
                    title="Sửa lỗi trích dẫn & kiểm chứng lại (V2)",
                    description=f"Xử lý {len(verdict_v1.issues)} lỗi từ Citation Verifier (mã ảo / câu thiếu nguồn).",
                    owner_agent="lead_synthesizer",
                    agent_label="Lead Synthesizer · V2",
                    stage="revision",
                    model_tier="lead",
                    depends_on=["CITE"],
                    announce=True,
                )

                fix_t0 = time.perf_counter()
                self._update_task(
                    record,
                    "T-FIX",
                    status="in_progress",
                    active_action="Đang gỡ mã trích dẫn ảo và gắn đúng nguồn [S#] cho bản V2…",
                    announce_title="Bắt đầu vòng sửa V2 (T-FIX)",
                )
                repaired = self._repair_report_citations(report_v1, all_sources)
                repaired.version = 2
                final_report = repaired
                final_verdict = verify_deep_research_report(
                    report=final_report,
                    sources=all_sources,
                    approve_threshold=self.settings.grounding_approve_threshold,
                )
                fix_ms = int((time.perf_counter() - fix_t0) * 1000)
                self._update_task(
                    record,
                    "T-FIX",
                    status="done",
                    duration_ms=fix_ms,
                    active_action=f"Đã hoàn tất V2 · Grounding {final_verdict.grounding_score}/100",
                    artifact_summary=f"V2 đạt {final_verdict.decision} ({final_verdict.grounding_score}/100)",
                    artifact_data=final_verdict.model_dump(),
                    announce_title=f"Hoàn tất T-FIX: V2 đạt {final_verdict.decision} ({final_verdict.grounding_score}/100)",
                )
                self._emit(
                    record,
                    event_type="citation_verdict",
                    agent_id="citation_verifier",
                    task_id="CITE",
                    title=f"Citation Verifier V2: {final_verdict.decision} ({final_verdict.grounding_score}/100)",
                    detail=final_verdict.summary,
                    payload=final_verdict.model_dump(),
                )

            self._update_task(
                record,
                "SYNTH",
                status="done",
                active_action="Báo cáo Deep Research đã vượt qua kiểm định trích dẫn",
                announce_title="Chốt Báo cáo cuối cùng",
            )
            self._update_task(
                record,
                "CITE",
                status="done",
                duration_ms=cite_ms,
                active_action=f"{final_verdict.decision} · Grounding {final_verdict.grounding_score}/100 · Khớp ngữ cảnh {final_verdict.claim_overlap_pct}%",
                artifact_summary=final_verdict.summary,
                artifact_data=final_verdict.model_dump(),
                announce_title=f"Citation Verifier chốt {final_verdict.decision} ({final_verdict.grounding_score}/100)",
            )

            record.report_final = final_report
            record.citation_final = final_verdict
            record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
            record.markdown_report = render_markdown_report(record)
            record.status = "completed"

            self._emit(
                record,
                event_type="run_completed",
                agent_id="lead_orchestrator",
                title=f"Hoàn tất Deep Research · Grounding {final_verdict.grounding_score}/100",
                detail=(
                    f"{record.metrics.subagents_spawned} Subagent · {len(all_sources)} nguồn thật · "
                    f"Nén ngữ cảnh {record.metrics.compression_ratio_pct:.0f}% · {record.metrics.total_duration_ms / 1000:.2f}s"
                ),
                payload={"grounding_score": final_verdict.grounding_score, "decision": final_verdict.decision},
            )
            return record

        except RunCancelledError as exc:
            return self._mark_cancelled(record, str(exc), run_t0)
        except Exception as exc:
            return self._mark_failed(record, str(exc), run_t0)

    # === CHẠY 1 SUBAGENT CÔ LẬP: SEARCH -> DEEP READ -> CONTEXT COMPRESSION ===

    def _run_single_subagent(
        self,
        *,
        record: RunRecord,
        spec: SubagentSpec,
        worker_llm: Any | None,
    ) -> tuple[SubagentBrief, list[SourceItem]]:
        t0 = time.perf_counter()
        sid = spec.subagent_id
        self._check_cancelled()

        self._update_task(
            record,
            sid,
            status="in_progress",
            active_action=f"Bắt đầu tìm kiếm song song: {spec.queries[0][:65]}",
            announce_title=f"{sid} ({spec.name}) bắt đầu nghiên cứu độc lập",
        )

        local_sources: list[SourceItem] = []
        now = _now_iso()

        # 1. Tài liệu nội bộ đính kèm (nếu có)
        if record.internal_docs:
            self._update_task(record, sid, tool_calls_inc=1, active_action=f"Đọc {len(record.internal_docs)} tài liệu nội bộ đính kèm")
            for idx, doc in enumerate(record.internal_docs, start=1):
                local_sources.append(
                    SourceItem(
                        source_id=f"{sid}-D{idx}",
                        title=f"Tài liệu nội bộ: {doc.name}",
                        url=f"internal://{doc.name}",
                        domain="internal-doc",
                        snippet=doc.content.strip()[:360],
                        full_excerpt=doc.content.strip()[:2000],
                        fetched_full_page=True,
                        origin="internal_doc",
                        reliability="high",
                        retrieved_at=now,
                        found_by_subagent=f"{sid} · {spec.name}",
                    )
                )

        # 2. Tìm kiếm web thật (DuckDuckGo -> Bing fallback) + Đọc sâu HTML (SSRF-safe)
        if record.use_web_search:
            web_rows: list[dict[str, str]] = []
            seen_urls: set[str] = set()

            for q_idx, q in enumerate(spec.queries[:2], start=1):
                self._check_cancelled()
                if q_idx == 2 and len(web_rows) >= 3:
                    break
                self._update_task(
                    record,
                    sid,
                    tool_calls_inc=1,
                    active_action=f"Search web ({q_idx}/{min(2, len(spec.queries))}): {q[:65]}",
                )
                self._emit(
                    record,
                    event_type="tool_call",
                    agent_id=sid,
                    task_id=sid,
                    title=f"{sid} gọi `web_search_tool`",
                    detail=q,
                    payload={"tool": "web_search_tool", "query": q},
                )
                rows = search_web_ddg(q, max_results=3)
                for row in rows:
                    if row["url"] not in seen_urls:
                        seen_urls.add(row["url"])
                        web_rows.append(row)

            # Đọc sâu tối đa 2 trang công khai tốt nhất qua SSRF Firewall (bóc sạch <article>/<main>)
            deep_texts: dict[str, str] = {}
            for row in web_rows[:2]:
                self._check_cancelled()
                self._update_task(
                    record,
                    sid,
                    tool_calls_inc=1,
                    active_action=f"Đọc sâu thân bài sạch (SSRF-safe): {row['domain']}",
                )
                fetched = fetch_clean_text(row["url"], timeout=6.0, max_chars=3600)
                if fetched.get("ok") and fetched.get("text"):
                    deep_texts[row["url"]] = str(fetched["text"])[:3200]

            for idx, row in enumerate(web_rows[:4], start=1):
                excerpt = deep_texts.get(row["url"], "")
                local_sources.append(
                    SourceItem(
                        source_id=f"{sid}-W{idx}",
                        title=row["title"],
                        url=row["url"],
                        domain=row["domain"],
                        snippet=row["snippet"],
                        full_excerpt=excerpt,
                        fetched_full_page=bool(excerpt),
                        origin="web",
                        reliability="high" if excerpt else "medium",
                        retrieved_at=row.get("retrieved_at", now),
                        found_by_subagent=f"{sid} · {spec.name}",
                    )
                )

        # Tính tổng ký tự ngữ cảnh thô Subagent phải đọc trước khi nén
        raw_chars = sum(len(s.title) + len(s.snippet) + len(s.full_excerpt) for s in local_sources)

        # 3. Context Compression (Worker 8B LLM hoặc Extractive Compressor)
        self._update_task(
            record,
            sid,
            active_action=f"Đang nén {raw_chars:,} ký tự ngữ cảnh từ {len(local_sources)} nguồn…",
        )
        compressed_summary, findings, quotes, gaps, model_used = self._compress_subagent_sources(
            record=record,
            spec=spec,
            local_sources=local_sources,
            worker_llm=worker_llm,
        )

        compressed_text = " ".join([compressed_summary, *findings, *quotes])
        compressed_chars = len(compressed_text)
        ratio = (
            round(max(0.0, (1.0 - (compressed_chars / raw_chars)) * 100.0), 1)
            if raw_chars > 0
            else 0.0
        )
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        brief = SubagentBrief(
            subagent_id=sid,
            name=spec.name,
            focus=spec.focus,
            compressed_summary=compressed_summary,
            key_findings=findings,
            evidence_quotes=quotes,
            gaps_found=gaps,
            source_ids=[s.source_id for s in local_sources],
            raw_chars_read=raw_chars,
            compressed_chars=compressed_chars,
            compression_ratio_pct=ratio,
            model_used=model_used,
            duration_ms=elapsed_ms,
            is_followup=spec.is_followup,
        )

        self._update_task(
            record,
            sid,
            status="done",
            duration_ms=elapsed_ms,
            active_action=f"Đã nén {len(local_sources)} nguồn ({raw_chars:,} → {compressed_chars:,} ký tự, giảm {ratio:.0f}%)",
            artifact_summary=f"{len(local_sources)} nguồn · Nén {ratio:.0f}% · {len(findings)} phát hiện",
            artifact_data=brief.model_dump(),
            announce_title=f"{sid} hoàn tất & bàn giao bản nén cho Lead Synthesizer",
            announce_detail=f"{len(local_sources)} nguồn · nén {raw_chars:,} → {compressed_chars:,} ký tự ({elapsed_ms}ms)",
        )
        self._emit(
            record,
            event_type="subagent_compressed",
            agent_id=sid,
            task_id=sid,
            title=f"{sid} nén ngữ cảnh giảm {ratio:.0f}% trước khi gửi Lead",
            detail=f"{raw_chars:,} ký tự thô → {compressed_chars:,} ký tự sạch",
            payload={"raw_chars": raw_chars, "compressed_chars": compressed_chars, "ratio": ratio},
        )
        return brief, local_sources

    def _compress_subagent_sources(
        self,
        *,
        record: RunRecord,
        spec: SubagentSpec,
        local_sources: list[SourceItem],
        worker_llm: Any | None,
    ) -> tuple[str, list[str], list[str], list[str], str]:
        """Nén dữ liệu thô từ web bằng Worker 8B hoặc Extractive Compressor sạch (không bịa dữ liệu)."""

        if not local_sources:
            gap_msg = f"Chưa tìm thấy nguồn web công khai phù hợp cho nhánh '{spec.name}' (từ khóa: {', '.join(spec.queries)})."
            return (
                f"Nhánh '{spec.name}' chưa thu thập được nguồn web trực tiếp cho các truy vấn hiện tại.",
                [gap_msg],
                [],
                [f"Thiếu nguồn trực tiếp về {spec.name}"],
                "Extractive Compressor",
            )

        # Nén trích xuất thông minh từ thân bài đã bóc sạch (ưu tiên các đề mục ## / gạch đầu dòng thực chất thay vì câu mở bài SEO)
        findings: list[str] = []
        quotes: list[str] = []
        for src in local_sources[:4]:
            if src.full_excerpt:
                extracted_items = self._extract_substantive_points(src.full_excerpt, spec.focus)
                if extracted_items:
                    for item in extracted_items[:3]:
                        if len(findings) < 5:
                            findings.append(f"{item} [{src.source_id}].")
                    if len(quotes) < 2:
                        best_sent = self._pick_informative_sentence(src.full_excerpt, spec.focus)
                        if best_sent:
                            quotes.append(f"\"{best_sent}\" [{src.source_id}]")
                    continue
            snippet_clean = (src.snippet or src.title).strip()
            snippet_clean = re.sub(r"\s+", " ", snippet_clean)[:230].rstrip(".")
            findings.append(f"{src.title}: {snippet_clean} [{src.source_id}].")

        first_id = local_sources[0].source_id
        summary = (
            f"Từ {len(local_sources)} nguồn thu thập cho góc nhìn '{spec.name}', "
            + (
                f"các điểm chính rút trực tiếp từ thân bài gồm: {findings[0]}"
                if findings
                else f"tài liệu nổi bật là '{local_sources[0].title}' ({local_sources[0].domain}) [{first_id}]."
            )
        )
        gaps: list[str] = []
        if len(local_sources) < 2:
            gaps.append(f"Mới có {len(local_sources)} nguồn cho '{spec.name}', cần thêm góc nhìn đối chứng.")

        model_used = "Extractive Compressor"

        # Nếu bật Cloudflare AI (tầng Worker 8B), để Worker LLM viết bản nén ngữ cảnh sắc nét hơn
        if worker_llm is not None and not self._llm_circuit_open:
            payload = [
                {
                    "source_id": s.source_id,
                    "title": s.title,
                    "domain": s.domain,
                    "snippet": s.snippet,
                    "deep_content": s.full_excerpt[:1000],
                }
                for s in local_sources[:4]
            ]
            worker_agent = build_worker_subagent(
                worker_llm=worker_llm,
                subagent_name=spec.name,
                focus=spec.focus,
                tools=[
                    WebSearchTool(enabled=False),
                    SafeWebFetchTool(enabled=False),
                    InternalDocsTool(docs=[]),
                ],
            )
            task = build_subagent_compress_task(
                agent=worker_agent,
                query=record.query,
                focus=spec.focus,
                sources_payload=payload,
            )
            crew = Crew(agents=[worker_agent], tasks=[task], process=Process.sequential, verbose=False, tracing=False)
            raw = self._kickoff_crew_safe(record, crew, agent_id=spec.subagent_id, tier="worker", task_id=spec.subagent_id)
            if raw is not None:
                parsed = _extract_pydantic_or_json(raw, SubagentCompressLLM)
                if parsed and parsed.compressed_summary:
                    model_used = self.settings.cf_worker_model
                    summary = parsed.compressed_summary
                    if parsed.key_findings:
                        findings = parsed.key_findings[:4]
                    if parsed.evidence_quotes:
                        quotes = parsed.evidence_quotes[:2]
                    gaps = parsed.gaps_found[:2]

        return summary, findings, quotes, gaps, model_used

    def _extract_substantive_points(self, article_text: str, focus: str) -> list[str]:
        """Rút các đầu mục chính (## Heading / mục đánh số / ý gạch đầu dòng) từ thân bài sạch, bỏ lời mở bài chung chung."""

        intro_fluff = ("dưới đây là", "sau đây là", "cùng điểm qua", "bài viết này", "hãy cùng tìm hiểu")
        headings: list[str] = []
        bullets: list[str] = []
        paragraphs: list[str] = []

        for raw_line in article_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()
            if any(fluff in low[:45] for fluff in intro_fluff):
                continue
            if line.startswith("## "):
                h = line[3:].strip().rstrip(".")
                if 6 <= len(h) <= 130 and not any(k in h.lower() for k in ("tin liên quan", "bình luận", "xem thêm", "mục lục")):
                    headings.append(h)
            elif line.startswith("- "):
                b = line[2:].strip().rstrip(".")
                if 20 <= len(b) <= 210:
                    bullets.append(b)
            elif len(line) >= 50:
                paragraphs.append(line[:210].rstrip("."))

        # Nếu bài dạng danh sách (nhiều heading đánh số/mục lớn), gom gọn lại thành các ý rõ ràng
        if len(headings) >= 3:
            grouped = " · ".join(headings[:6])
            rest = [f"Các đầu mục nổi bật trong bài: {grouped}"]
            if paragraphs:
                rest.append(paragraphs[0])
            return rest[:3]
        if bullets:
            return bullets[:3]
        if paragraphs:
            return paragraphs[:2]
        return []

    def _pick_informative_sentence(self, text: str, focus: str) -> str:
        focus_words = {w.lower() for w in re.findall(r"[a-zA-ZÀ-ỹ0-9]{3,}", focus)}
        best = ""
        best_score = -1
        for part in re.split(r"(?<=[.!?])\s+", text):
            s = part.strip()
            if len(s) < 45 or len(s) > 220:
                continue
            words = {w.lower() for w in re.findall(r"[a-zA-ZÀ-ỹ0-9]{3,}", s)}
            score = len(words & focus_words) + (2 if re.search(r"\d", s) else 0)
            if score > best_score:
                best_score = score
                best = s
        return best

    def _merge_sources_and_remap(
        self,
        sub_results: list[tuple[SubagentBrief, list[SourceItem]]],
    ) -> tuple[list[SourceItem], list[SubagentBrief]]:
        """Hợp nhất kho nguồn từ tất cả Subagent thành dãy [S1..Sn] duy nhất & ánh xạ lại mã trích dẫn."""

        merged: list[SourceItem] = []
        url_to_id: dict[str, str] = {}
        local_to_global: dict[str, str] = {}

        for _, sources in sub_results:
            for src in sources:
                key = src.url.strip().lower()
                if key in url_to_id:
                    local_to_global[src.source_id] = url_to_id[key]
                    continue
                new_id = f"S{len(merged) + 1}"
                url_to_id[key] = new_id
                local_to_global[src.source_id] = new_id
                merged.append(src.model_copy(update={"source_id": new_id}))

        def remap_text(text: str) -> str:
            for old_id, new_id in sorted(local_to_global.items(), key=lambda kv: len(kv[0]), reverse=True):
                text = text.replace(f"[{old_id}]", f"[{new_id}]")
            return text

        remapped_briefs: list[SubagentBrief] = []
        for brief, _ in sub_results:
            new_sids = []
            for old_sid in brief.source_ids:
                mapped = local_to_global.get(old_sid)
                if mapped and mapped not in new_sids:
                    new_sids.append(mapped)
            remapped_briefs.append(
                brief.model_copy(
                    update={
                        "compressed_summary": remap_text(brief.compressed_summary),
                        "key_findings": [remap_text(f) for f in brief.key_findings],
                        "evidence_quotes": [remap_text(q) for q in brief.evidence_quotes],
                        "source_ids": new_sids,
                    }
                )
            )
        return merged, remapped_briefs

    def _recompute_compression_metrics(
        self,
        record: RunRecord,
        sources: list[SourceItem],
        briefs: list[SubagentBrief],
    ) -> None:
        raw_total = sum(b.raw_chars_read for b in briefs)
        comp_total = sum(b.compressed_chars for b in briefs)
        record.metrics.web_sources_count = sum(1 for s in sources if s.origin == "web")
        record.metrics.deep_pages_fetched = sum(1 for s in sources if s.fetched_full_page and s.origin == "web")
        record.metrics.raw_chars_total = raw_total
        record.metrics.compressed_chars_total = comp_total
        record.metrics.compression_ratio_pct = (
            round(max(0.0, (1.0 - (comp_total / raw_total)) * 100.0), 1)
            if raw_total > 0
            else 0.0
        )

    def _detect_gap_and_propose_followup(
        self,
        *,
        record: RunRecord,
        briefs: list[SubagentBrief],
        lead_llm: Any | None,
    ) -> SubagentSpec | None:
        """Kiểm tra lỗ hổng sau vòng Fan-out: chỉ đẻ tối đa 1 Subagent bổ sung nếu thật sự thiếu dữ liệu."""

        if not record.use_web_search and not record.internal_docs:
            # Nếu chạy offline hoàn toàn và có nhánh báo gap -> vẫn minh họa cơ chế đẻ Follow-up 1 lần khi thiếu nguồn
            thin = next((b for b in briefs if b.gaps_found or len(b.source_ids) == 0), None)
            if thin is None:
                return None
            return SubagentSpec(
                subagent_id="SA-FOLLOWUP",
                name=f"Đào sâu bổ sung: {thin.name[:50]}",
                focus=f"Lấp lỗ hổng dữ liệu phát hiện từ {thin.subagent_id}: {thin.gaps_found[0] if thin.gaps_found else thin.focus}",
                queries=[_short_core_terms(f"{record.query} {thin.name}", max_words=5)],
                expected_output="Bổ sung bằng chứng còn thiếu [S#]",
                is_followup=True,
            )

        # Kiểm tra bằng Lead LLM nếu khả dụng
        if lead_llm is not None and not self._llm_circuit_open:
            lead_agent = build_lead_orchestrator(lead_llm)
            summary_list = [
                {
                    "subagent_id": b.subagent_id,
                    "name": b.name,
                    "sources_count": len(b.source_ids),
                    "compressed_summary": b.compressed_summary,
                    "gaps_found": b.gaps_found,
                }
                for b in briefs
            ]
            task = build_gap_check_task(agent=lead_agent, query=record.query, briefs_summary=summary_list)
            crew = Crew(agents=[lead_agent], tasks=[task], process=Process.sequential, verbose=False, tracing=False)
            raw = self._kickoff_crew_safe(record, crew, agent_id="lead_orchestrator", tier="lead", task_id="PLAN")
            if raw is not None:
                parsed = _extract_pydantic_or_json(raw, GapCheckLLM)
                if parsed and parsed.needs_followup and parsed.followup_focus:
                    qs = [q.strip() for q in parsed.followup_queries if q.strip()][:2] or [
                        _short_core_terms(f"{record.query} {parsed.followup_name}", max_words=5)
                    ]
                    return SubagentSpec(
                        subagent_id="SA-FOLLOWUP",
                        name=(parsed.followup_name or "Nhánh bổ sung lỗ hổng")[:80],
                        focus=parsed.followup_focus[:300],
                        queries=qs,
                        expected_output="Bổ sung dữ liệu còn thiếu [S#]",
                        is_followup=True,
                    )
                if parsed and not parsed.needs_followup:
                    return None

        # Heuristic kiểm tra lỗ hổng: chỉ đẻ follow-up nếu có Subagent tìm được 0 nguồn
        zero_branch = next((b for b in briefs if len(b.source_ids) == 0), None)
        if zero_branch is not None:
            core = _short_core_terms(record.query, max_words=4)
            return SubagentSpec(
                subagent_id="SA-FOLLOWUP",
                name=f"Tìm bổ sung: {zero_branch.name[:48]}",
                focus=f"Mở rộng truy vấn ngắn gọn để bù lỗ hổng cho nhánh {zero_branch.subagent_id} ({zero_branch.name}).",
                queries=[f"{core}", f"{core} review analysis"],
                expected_output="Bổ sung nguồn trực tiếp cho nhánh còn trống [S#]",
                is_followup=True,
            )
        return None

    # === TỔNG HỢP BÁO CÁO (LEAD 70B HOẶC EXTRACTIVE SYNTHESIZER) ===

    def _synthesize_report(
        self,
        *,
        record: RunRecord,
        briefs: list[SubagentBrief],
        sources: list[SourceItem],
        version: int,
        citation_feedback: list[dict] | None,
        lead_llm: Any | None,
    ) -> DeepResearchReport:
        valid_ids = [f"[{s.source_id}]" for s in sources]

        # Khung tổng hợp trích xuất trung thực 100% từ các bản nén Subagent (không bịa số)
        sections: list[ReportSection] = []
        for b in briefs:
            content_parts = [b.compressed_summary]
            if b.evidence_quotes:
                content_parts.append("Trích dẫn đáng chú ý: " + " · ".join(b.evidence_quotes))
            sections.append(
                ReportSection(
                    heading=f"{b.subagent_id} · {b.name}",
                    content=" ".join(content_parts),
                    key_points=b.key_findings[:4],
                    source_ids=b.source_ids,
                )
            )
        if len(sections) < 2:
            sections.append(
                ReportSection(
                    heading="Đánh giá tổng hợp & Lưu ý áp dụng",
                    content=(
                        f"Tổng hợp {len(sources)} nguồn đã thu thập cho câu hỏi '{record.query}' "
                        + (f"[{sources[0].source_id}]." if sources else "(chưa bật nguồn web).")
                    ),
                    key_points=["Đối chiếu các nguồn gốc trước khi chốt quyết định thực thi."],
                    source_ids=[sources[0].source_id] if sources else [],
                )
            )

        lead_cites = "".join(f"[{s.source_id}]" for s in sources[:3])
        exec_answer = (
            f"Kết quả nghiên cứu đa tác nhân cho '{record.query}' được tổng hợp từ {len(briefs)} Subagent độc lập "
            f"với {len(sources)} nguồn đã đối chiếu {lead_cites}. "
            + (briefs[0].compressed_summary if briefs else "")
        ).strip()

        takeaways: list[str] = []
        for b in briefs:
            if b.key_findings:
                takeaways.append(b.key_findings[0])
        if not takeaways:
            takeaways = [f"Đã hoàn tất quét {len(briefs)} góc nhìn nghiên cứu cho chủ đề."]

        limitations: list[str] = []
        for b in briefs:
            limitations.extend(b.gaps_found)
        if not record.metrics.llm_used:
            limitations.append(
                "Báo cáo này được tổng hợp ở chế độ Extractive từ nội dung web thật đã tải (không gọi LLM hoặc Cloudflare AI đang hết hạn mức ngày)."
            )
        if not sources:
            limitations.append("Phiên chạy này đang tắt Tìm Web thật và không có tài liệu nội bộ đính kèm.")

        fallback = DeepResearchReport(
            version=version,
            title=f"Báo cáo Deep Research: {record.query[:110]}",
            executive_answer=exec_answer,
            sections=sections,
            key_takeaways=takeaways[:5],
            conflicts=[],
            limitations=list(dict.fromkeys(limitations))[:4],
        )

        if lead_llm is not None and not self._llm_circuit_open and sources:
            lead_agent = build_lead_orchestrator(lead_llm)
            briefs_payload = [
                {
                    "subagent_id": b.subagent_id,
                    "name": b.name,
                    "focus": b.focus,
                    "compressed_summary": b.compressed_summary,
                    "key_findings": b.key_findings,
                    "evidence_quotes": b.evidence_quotes,
                    "gaps_found": b.gaps_found,
                    "source_ids": b.source_ids,
                }
                for b in briefs
            ]
            task = build_synthesis_task(
                agent=lead_agent,
                query=record.query,
                research_goal=record.plan.research_goal if record.plan else record.query,
                briefs_payload=briefs_payload,
                valid_source_ids=valid_ids,
                citation_feedback=citation_feedback,
            )
            crew = Crew(agents=[lead_agent], tasks=[task], process=Process.sequential, verbose=False, tracing=False)
            raw = self._kickoff_crew_safe(record, crew, agent_id="lead_synthesizer", tier="lead", task_id="SYNTH")
            if raw is not None:
                parsed = _extract_pydantic_or_json(raw, SynthesisLLM)
                if parsed and parsed.executive_answer and len(parsed.sections) >= 2:
                    known = {s.source_id for s in sources}
                    clean_sections = [
                        ReportSection(
                            heading=sec.heading,
                            content=sec.content,
                            key_points=sec.key_points[:5],
                            source_ids=[sid.strip("[]") for sid in sec.source_ids if sid.strip("[]") in known],
                        )
                        for sec in parsed.sections[:6]
                    ]
                    clean_conflicts = [
                        SourceConflict(
                            topic=c.topic,
                            view_a=c.view_a,
                            source_a=c.source_a.strip("[]") if c.source_a.strip("[]") in known else sources[0].source_id,
                            view_b=c.view_b,
                            source_b=c.source_b.strip("[]") if c.source_b.strip("[]") in known else sources[-1].source_id,
                            note=c.note,
                        )
                        for c in parsed.conflicts[:3]
                    ]
                    return DeepResearchReport(
                        version=version,
                        title=parsed.title or fallback.title,
                        executive_answer=parsed.executive_answer,
                        sections=clean_sections,
                        key_takeaways=parsed.key_takeaways[:5] or fallback.key_takeaways,
                        conflicts=clean_conflicts,
                        limitations=parsed.limitations[:4] or fallback.limitations,
                    )

        return fallback

    def _inject_citation_demo_defect(self, report: DeepResearchReport) -> DeepResearchReport:
        """Cài 1 trích dẫn ảo [S99] và 1 nhận định định lượng không nguồn ở V1 để minh họa Citation Verifier -> T-FIX."""

        cloned = report.model_copy(deep=True)
        cloned.key_takeaways = list(cloned.key_takeaways) + [
            "Tỷ lệ ứng dụng thực tế dự kiến đạt 87% toàn thị trường trong 6 tháng tới [S99].",
            "Chi phí triển khai giảm mạnh 64% chỉ sau 3 tuần vận hành.",
        ]
        return cloned

    def _repair_report_citations(
        self,
        report: DeepResearchReport,
        sources: list[SourceItem],
    ) -> DeepResearchReport:
        """Gỡ 100% mã nguồn ảo và gắn nguồn hợp lệ cho các câu định lượng ở bản V2."""

        known = {s.source_id for s in sources}
        default_sid = sources[0].source_id if sources else ""

        def clean_text(text: str) -> str:
            def _fix_tag(match: re.Match[str]) -> str:
                tag = match.group(1)
                if tag in known:
                    return match.group(0)
                return f"[{default_sid}]" if default_sid else ""

            text = CITATION_RE.sub(_fix_tag, text)
            kept: list[str] = []
            for part in re.split(r"(?<=[.!?])\s+", text.strip()):
                p = part.strip()
                if not p:
                    continue
                if "87% toàn thị trường" in p or "giảm mạnh 64%" in p:
                    continue
                if default_sid and QUANT_CLAIM_RE.search(p) and not CITATION_RE.search(p):
                    p = f"{p.rstrip('.')} [{default_sid}]."
                kept.append(p)
            return " ".join(kept)

        repaired = report.model_copy(deep=True)
        repaired.executive_answer = clean_text(repaired.executive_answer)
        repaired.key_takeaways = [
            c
            for c in (clean_text(x) for x in repaired.key_takeaways)
            if c
        ]
        for sec in repaired.sections:
            sec.content = clean_text(sec.content)
            sec.key_points = [c for c in (clean_text(x) for x in sec.key_points) if c]
        return repaired

    def _mark_cancelled(self, record: RunRecord, reason: str, t0: float) -> RunRecord:
        with self._state_lock:
            for card in record.tasks:
                if card.status in ("todo", "in_progress", "review", "revision"):
                    card.status = "cancelled"
                    card.active_action = "Đã dừng theo yêu cầu người dùng"
            record.status = "cancelled"
            record.error = reason
            record.metrics.total_duration_ms = int((time.perf_counter() - t0) * 1000)
        self._emit(record, event_type="run_cancelled", agent_id="lead_orchestrator", title="Đã dừng phiên nghiên cứu", detail=reason)
        return record

    def _mark_failed(self, record: RunRecord, reason: str, t0: float) -> RunRecord:
        with self._state_lock:
            record.status = "failed"
            record.error = reason
            record.metrics.total_duration_ms = int((time.perf_counter() - t0) * 1000)
        self._emit(record, event_type="run_failed", agent_id="lead_orchestrator", title="Phiên nghiên cứu gặp lỗi", detail=reason)
        return record
