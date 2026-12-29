"""Bộ kiểm thử tự động toàn diện cho Mini Anthropic Orchestrator–Worker Deep Research (Repo 14)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from multi_agent_research.config import Settings
from multi_agent_research.crew.llm_factory import (
    classify_llm_fatal_error,
    is_llm_quota_exhausted,
    reset_llm_quota_breaker,
    trip_llm_quota_breaker,
)
from multi_agent_research.crew.orchestrator import estimate_complexity_and_default_plan
from multi_agent_research.domain.schemas import (
    ApprovePlanRequest,
    DeepResearchReport,
    InternalDocInput,
    ReportSection,
    RunRequest,
    SourceItem,
    SubagentSpec,
)
from multi_agent_research.domain.verifier import verify_deep_research_report
from multi_agent_research.main import create_app
from multi_agent_research.services.research_service import ResearchService
from multi_agent_research.tools.web_tools import is_safe_public_url


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        cf_account_id="",
        cf_api_token="",
        db_path=tmp_path / "test_deep_research.sqlite3",
    )


def test_effort_scaling_adapts_subagent_count_to_complexity():
    simple = estimate_complexity_and_default_plan("vLLM là gì?", max_subagents=5)
    assert simple.complexity == "simple"
    assert len(simple.subagents) == 2

    moderate = estimate_complexity_and_default_plan(
        "Phân tích ưu nhược điểm và cách triển khai RAG cho tài liệu nội bộ doanh nghiệp",
        max_subagents=5,
    )
    assert moderate.complexity == "moderate"
    assert len(moderate.subagents) == 3

    complex_plan = estimate_complexity_and_default_plan(
        "So sánh kiến trúc, ưu nhược điểm, chi phí vận hành, benchmark hiệu năng và rủi ro pháp lý giữa LangGraph, CrewAI và Anthropic Orchestrator–Worker trong production 2026",
        max_subagents=5,
    )
    assert complex_plan.complexity == "complex"
    assert len(complex_plan.subagents) >= 4
    # Tất cả Subagent phải có ID riêng biệt và truy vấn khác nhau
    assert len({s.subagent_id for s in complex_plan.subagents}) == len(complex_plan.subagents)


def test_ssrf_firewall_blocks_internal_targets():
    for bad in [
        "http://127.0.0.1:8024/api/health",
        "http://localhost:5189/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/secret",
        "file:///etc/passwd",
        "ftp://example.com/a",
    ]:
        ok, _ = is_safe_public_url(bad)
        assert not ok, f"Phải chặn URL nguy hiểm: {bad}"


def test_citation_verifier_catches_fake_tags_and_weak_matches():
    sources = [
        SourceItem(
            source_id="S1",
            title="Kiến trúc Anthropic Orchestrator–Worker",
            url="https://anthropic.com/research",
            domain="anthropic.com",
            snippet="Anthropic sử dụng Lead Agent và nhiều Subagent chạy song song để nén ngữ cảnh.",
            found_by_subagent="SA-1",
        )
    ]
    bad = DeepResearchReport(
        version=1,
        title="Báo cáo kiểm thử",
        executive_answer="Anthropic dùng Orchestrator–Worker [S1] và đạt tốc độ nhanh gấp 99 lần [S99].",
        sections=[
            ReportSection(
                heading="Phân tích",
                content="Chi phí giảm 85% trong 2 tuần.",
                key_points=["Điểm bịa [S99]."],
                source_ids=["S1"],
            )
        ],
        key_takeaways=["Bổ sung [S99]."],
    )
    verdict = verify_deep_research_report(report=bad, sources=sources)
    assert verdict.decision == "REVISE"
    assert "S99" in verdict.invalid_citations
    assert len(verdict.unsupported_claims) >= 1
    assert verdict.grounding_score < 80


def test_hitl_plan_approval_and_context_compression(tmp_path: Path):
    service = ResearchService(_make_settings(tmp_path))
    long_doc = (
        "Anthropic xây dựng hệ thống Deep Research theo mô hình Orchestrator–Worker với Lead Agent dùng model lớn và các Subagent dùng model nhỏ chạy song song. "
        "Mỗi Subagent tự đọc tài liệu dài trong cửa sổ ngữ cảnh cô lập rồi nén lại thành tóm tắt ngắn gọn để tránh ngộ độc ngữ cảnh cho Lead Agent. "
        "Cuối cùng Citation Agent đối chiếu độc lập từng mã nguồn trích dẫn trước khi xuất bản báo cáo. "
        * 5
    )

    # 1. Tạo phiên có require_plan_approval=True -> dừng sạch ở trạng thái awaiting_approval
    paused = service.run_sync(
        RunRequest(
            query="Phân tích mô hình Multi-Agent của Anthropic",
            require_plan_approval=True,
            max_subagents=3,
            use_ai=False,
            use_web_search=False,
            internal_docs=[InternalDocInput(name="anthropic_blog.md", content=long_doc)],
        )
    )
    assert paused.status == "awaiting_approval"
    assert paused.plan is not None
    assert paused.report_final is None

    # 2. Người dùng sửa/chỉnh còn đúng 2 Subagent theo ý muốn rồi duyệt chạy tiếp
    approved = ApprovePlanRequest(
        research_goal="Hiểu sâu cơ chế nén ngữ cảnh và phân tầng model",
        subagents=[
            SubagentSpec(
                subagent_id="SA-1",
                name="Nén ngữ cảnh Subagent",
                focus="Cơ chế tách context window và nén tài liệu",
                queries=["Anthropic context compression"],
            ),
            SubagentSpec(
                subagent_id="SA-2",
                name="Citation Agent & Model Routing",
                focus="Phân tầng model lớn/nhỏ và kiểm định trích dẫn",
                queries=["Anthropic citation agent"],
            ),
        ],
    )
    done = service.approve_plan_sync(paused.run_id, approved)
    assert done is not None
    assert done.status == "completed"
    assert len(done.subagent_briefs) == 2
    assert done.metrics.raw_chars_total > done.metrics.compressed_chars_total
    assert done.metrics.compression_ratio_pct > 0
    assert done.citation_final is not None and done.citation_final.decision == "APPROVE"
    assert "## 1. Câu trả lời tổng quan" in done.markdown_report


def test_dynamic_followup_subagent_and_citation_revision_loop(tmp_path: Path):
    service = ResearchService(_make_settings(tmp_path))
    # Không có nguồn nào ở vòng 1 (use_web_search=False, internal_docs=[]) -> kích hoạt đẻ SA-FOLLOWUP tối đa 1 vòng
    rec = service.run_sync(
        RunRequest(
            query="Đánh giá xu hướng công nghệ pin thể rắn 2026",
            require_plan_approval=False,
            max_subagents=2,
            use_ai=False,
            use_web_search=False,
            simulate_citation_demo=True,
        )
    )
    assert rec.status == "completed"
    assert rec.metrics.followup_spawned == 1
    assert any(t.task_id == "SA-FOLLOWUP" and t.status == "done" for t in rec.tasks)
    assert rec.citation_v1 is not None and rec.citation_v1.decision == "REVISE"
    assert rec.metrics.revisions_triggered == 1
    assert any(t.task_id == "T-FIX" and t.status == "done" for t in rec.tasks)
    assert rec.citation_final is not None and rec.citation_final.decision == "APPROVE"


def test_circuit_breaker_for_cloudflare_429():
    reset_llm_quota_breaker()
    assert is_llm_quota_exhausted()[0] is False
    reason = classify_llm_fatal_error(RuntimeError("Error code: 429 - you have used up your daily free allocation of 10,000 neurons"))
    assert reason is not None and "429" in reason
    trip_llm_quota_breaker(reason, cooldown_seconds=30.0)
    assert is_llm_quota_exhausted()[0] is True
    reset_llm_quota_breaker()


def test_fastapi_endpoints_hitl_stream_and_eval(tmp_path: Path):
    app = create_app(_make_settings(tmp_path))
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert "lead_model" in health.json() and "worker_model" in health.json()

    prompts = client.get("/api/prompts")
    assert prompts.status_code == 200
    assert len(prompts.json()["prompts"]) == 4

    eval_res = client.post("/api/eval")
    assert eval_res.status_code == 200
    assert eval_res.json()["passed"] == eval_res.json()["total"] == 4

    created = client.post(
        "/api/runs/sync",
        json={
            "query": "So sánh LangGraph và CrewAI trong production",
            "require_plan_approval": True,
            "max_subagents": 3,
            "use_ai": False,
            "use_web_search": False,
            "internal_docs": [
                {
                    "name": "notes.md",
                    "content": "LangGraph mạnh về đồ thị trạng thái có checkpoint, còn CrewAI mạnh về khai báo nhanh theo vai trò.",
                }
            ],
        },
    )
    assert created.status_code == 200
    run_id = created.json()["run_id"]
    rec = created.json()["record"]
    assert rec["status"] == "awaiting_approval"
    assert len(rec["plan"]["subagents"]) >= 2

    approved = client.post(
        f"/api/runs/{run_id}/approve-plan/sync",
        json={
            "research_goal": rec["plan"]["research_goal"],
            "subagents": rec["plan"]["subagents"],
        },
    )
    assert approved.status_code == 200
    assert approved.json()["record"]["status"] == "completed"

    md = client.get(f"/api/runs/{run_id}/markdown")
    assert md.status_code == 200
    assert "Câu trả lời tổng quan" in md.text

    stream = client.get(f"/api/runs/{run_id}/stream")
    assert stream.status_code == 200
    assert '"type": "snapshot"' in stream.text

    listed = client.get("/api/runs")
    assert listed.status_code == 200
    assert any(item["run_id"] == run_id for item in listed.json()["runs"])

    deleted = client.delete(f"/api/runs/{run_id}")
    assert deleted.status_code == 200
