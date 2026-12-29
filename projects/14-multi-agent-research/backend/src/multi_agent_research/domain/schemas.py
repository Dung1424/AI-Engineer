"""Mô hình dữ liệu Pydantic cho kiến trúc Anthropic Orchestrator–Worker Deep Research."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ComplexityLevel = Literal["simple", "moderate", "complex"]
TaskStatus = Literal["todo", "in_progress", "review", "revision", "done", "cancelled", "failed"]
TaskStage = Literal["planning", "subagent", "followup", "synthesis", "citation", "revision"]
RunStatus = Literal[
    "queued",
    "planning",
    "awaiting_approval",
    "running",
    "completed",
    "cancelled",
    "failed",
]


class InternalDocInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1, max_length=30_000)


class SubagentSpec(BaseModel):
    """Đặc tả động của từng Subagent do Lead Orchestrator tạo ra (hoặc người dùng chỉnh trước khi duyệt)."""

    subagent_id: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=100)
    focus: str = Field(min_length=4, max_length=360)
    queries: list[str] = Field(min_length=1, max_length=3)
    expected_output: str = Field(default="Tóm tắt phát hiện cốt lõi kèm dẫn chứng [S#]", max_length=240)
    is_followup: bool = False


class ResearchPlan(BaseModel):
    """Kế hoạch nghiên cứu động có Effort Scaling (2–5 Subagent theo độ khó câu hỏi)."""

    complexity: ComplexityLevel = "moderate"
    effort_rationale: str = ""
    research_goal: str = ""
    subagents: list[SubagentSpec] = Field(default_factory=list)


class SourceItem(BaseModel):
    """Nguồn dữ liệu thật thu thập từ Web (DuckDuckGo/Bing + Deep HTML Fetch) hoặc Tài liệu nội bộ."""

    source_id: str = Field(description="Mã nguồn duy nhất dạng S1, S2...")
    title: str
    url: str
    domain: str
    snippet: str
    full_excerpt: str = ""
    fetched_full_page: bool = False
    origin: Literal["web", "internal_doc"] = "web"
    reliability: Literal["high", "medium", "low"] = "medium"
    retrieved_at: str = ""
    found_by_subagent: str = ""


class SubagentBrief(BaseModel):
    """Gói ngữ cảnh đã nén (Context Compression) mà Subagent gửi về Lead Synthesizer."""

    subagent_id: str
    name: str
    focus: str
    compressed_summary: str
    key_findings: list[str] = Field(default_factory=list)
    evidence_quotes: list[str] = Field(default_factory=list)
    gaps_found: list[str] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)
    raw_chars_read: int = 0
    compressed_chars: int = 0
    compression_ratio_pct: float = 0.0
    model_used: str = ""
    duration_ms: int = 0
    is_followup: bool = False


class ReportSection(BaseModel):
    heading: str
    content: str
    key_points: list[str] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)


class SourceConflict(BaseModel):
    topic: str
    view_a: str
    source_a: str
    view_b: str
    source_b: str
    note: str


class DeepResearchReport(BaseModel):
    """Báo cáo tổng hợp mở theo cấu trúc đa góc nhìn + trích dẫn [S#] kiểm chứng."""

    version: int = 1
    title: str
    executive_answer: str
    sections: list[ReportSection] = Field(default_factory=list)
    key_takeaways: list[str] = Field(default_factory=list)
    conflicts: list[SourceConflict] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class CitationIssue(BaseModel):
    issue_type: Literal["invalid_citation", "ungrounded_claim", "weak_source_match", "structure_gap"]
    severity: Literal["high", "medium", "low"]
    detail: str
    fix_instruction: str


class CitationVerdict(BaseModel):
    """Kết quả kiểm định độc lập của Citation Agent đối chiếu từng trích dẫn với kho nguồn thật."""

    version: int = 1
    decision: Literal["APPROVE", "REVISE"]
    grounding_score: int = Field(ge=0, le=100)
    valid_citations: list[str] = Field(default_factory=list)
    invalid_citations: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    claim_overlap_pct: float = 100.0
    issues: list[CitationIssue] = Field(default_factory=list)
    summary: str


class TaskCard(BaseModel):
    task_id: str
    title: str
    description: str
    owner_agent: str
    agent_label: str
    stage: TaskStage
    status: TaskStatus = "todo"
    depends_on: list[str] = Field(default_factory=list)
    model_tier: Literal["lead", "worker", "code"] = "worker"
    tool_calls: int = 0
    duration_ms: int = 0
    active_action: str = ""
    artifact_summary: str = ""
    artifact_data: dict[str, Any] = Field(default_factory=dict)
    started_at: str | None = None
    finished_at: str | None = None


class AgentEvent(BaseModel):
    seq: int
    timestamp: str
    event_type: Literal[
        "run_started",
        "plan_ready",
        "plan_approved",
        "task_created",
        "task_status",
        "agent_action",
        "tool_call",
        "tool_result",
        "subagent_compressed",
        "followup_spawned",
        "handoff",
        "citation_verdict",
        "run_completed",
        "run_cancelled",
        "run_failed",
    ]
    agent_id: str
    task_id: str = ""
    title: str
    detail: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)


class RunMetrics(BaseModel):
    total_duration_ms: int = 0
    parallel_saved_ms: int = 0
    total_tool_calls: int = 0
    subagents_spawned: int = 0
    followup_spawned: int = 0
    revisions_triggered: int = 0
    llm_calls_lead: int = 0
    llm_calls_worker: int = 0
    llm_used: bool = False
    crewai_executed: bool = False
    lead_model_name: str = ""
    worker_model_name: str = ""
    web_sources_count: int = 0
    deep_pages_fetched: int = 0
    raw_chars_total: int = 0
    compressed_chars_total: int = 0
    compression_ratio_pct: float = 0.0


class RunRequest(BaseModel):
    query: str = Field(min_length=4, max_length=500)
    require_plan_approval: bool = True
    max_subagents: int = Field(default=4, ge=2, le=5)
    use_ai: bool = True
    use_web_search: bool = True
    simulate_citation_demo: bool = False
    internal_docs: list[InternalDocInput] = Field(default_factory=list)


class ApprovePlanRequest(BaseModel):
    research_goal: str = Field(min_length=4, max_length=400)
    subagents: list[SubagentSpec] = Field(min_length=1, max_length=5)


class RunSummary(BaseModel):
    run_id: str
    query: str
    complexity: ComplexityLevel = "moderate"
    status: RunStatus
    grounding_score: int | None = None
    decision: str | None = None
    subagents_count: int = 0
    sources_count: int = 0
    tasks_done: int = 0
    tasks_total: int = 0
    created_at: str
    updated_at: str


class RunRecord(BaseModel):
    run_id: str
    query: str
    require_plan_approval: bool = True
    max_subagents: int = 4
    use_ai: bool = True
    use_web_search: bool = True
    simulate_citation_demo: bool = False
    internal_docs: list[InternalDocInput] = Field(default_factory=list)
    status: RunStatus = "queued"
    error: str | None = None
    created_at: str
    updated_at: str
    plan: ResearchPlan | None = None
    tasks: list[TaskCard] = Field(default_factory=list)
    events: list[AgentEvent] = Field(default_factory=list)
    sources: list[SourceItem] = Field(default_factory=list)
    subagent_briefs: list[SubagentBrief] = Field(default_factory=list)
    report_v1: DeepResearchReport | None = None
    citation_v1: CitationVerdict | None = None
    report_final: DeepResearchReport | None = None
    citation_final: CitationVerdict | None = None
    metrics: RunMetrics = Field(default_factory=RunMetrics)
    markdown_report: str = ""
