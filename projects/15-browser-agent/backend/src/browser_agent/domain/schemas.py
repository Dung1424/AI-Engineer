"""Mô hình dữ liệu Pydantic cho Mây Pilot — Web Browser Automation Agent."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

BrowserChoice = Literal["chrome", "coccoc", "auto"]
ProviderChoice = Literal["auto", "cloudflare", "gemini", "groq", "ollama", "heuristic"]
ActionType = Literal["navigate", "click", "type", "select", "scroll", "extract", "done"]
RunStatus = Literal[
    "queued",
    "running",
    "awaiting_approval",
    "blocked_captcha",
    "completed",
    "cancelled",
    "failed",
]
StepStatus = Literal["ok", "awaiting_approval", "approved", "rejected", "blocked", "error"]


class DomElement(BaseModel):
    """Một phần tử tương tác trên trang web được gắn nhãn số Set-of-Mark [1..N]."""

    element_id: int
    tag: str
    role: str = ""
    text: str = ""
    placeholder: str = ""
    input_type: str = ""
    href: str = ""
    value: str = ""
    options: list[str] = Field(default_factory=list)
    bbox: dict[str, int] = Field(default_factory=dict)
    is_sensitive: bool = False


class AgentAction(BaseModel):
    """Hành động có cấu trúc duy nhất Agent quyết định cho từng bước."""

    action: ActionType
    element_id: int | None = None
    url: str = ""
    text: str = ""
    option: str = ""
    direction: Literal["down", "up"] = "down"
    reason: str = ""
    extracted_items: list[dict[str, Any]] = Field(default_factory=list)
    final_answer: str = ""


class PendingApproval(BaseModel):
    """Thông tin bước nhạy cảm hoặc CAPTCHA đang tạm dừng chờ con người thao tác / phê duyệt (HITL)."""

    step_index: int
    kind: Literal["sensitive_action", "captcha_handoff"] = "sensitive_action"
    action: AgentAction
    element_summary: str
    risk_reason: str
    screenshot_url: str = ""
    element_bbox: dict[str, int] = Field(default_factory=dict)


class StepRecord(BaseModel):
    """Nhật ký đầy đủ của 1 bước trong vòng lặp Observe -> Think -> Guard -> Act (phục vụ Step Replay)."""

    step_index: int
    timestamp: str
    url: str
    page_title: str = ""
    elements_count: int = 0
    screenshot_url: str = ""
    thought: str = ""
    action: AgentAction
    status: StepStatus = "ok"
    result_note: str = ""
    duration_ms: int = 0
    provider_used: str = ""
    used_vision: bool = False


class PilotEvent(BaseModel):
    seq: int
    timestamp: str
    event_type: Literal[
        "run_started",
        "step_observed",
        "step_executed",
        "awaiting_approval",
        "approval_decided",
        "blocked_captcha",
        "loop_guard",
        "run_completed",
        "run_cancelled",
        "run_failed",
    ]
    title: str
    detail: str = ""
    step_index: int = 0
    payload: dict[str, Any] = Field(default_factory=dict)


class RunMetrics(BaseModel):
    total_duration_ms: int = 0
    steps_executed: int = 0
    hitl_pauses: int = 0
    hitl_approved: int = 0
    hitl_rejected: int = 0
    llm_calls: int = 0
    vision_calls: int = 0
    provider_used: str = ""
    browser_used: str = ""


class RunRequest(BaseModel):
    goal: str = Field(min_length=4, max_length=500)
    start_url: str = Field(default="", max_length=500)
    browser: BrowserChoice = "chrome"
    headed: bool = False
    keep_open: bool = False
    use_persistent_profile: bool = False
    max_steps: int = Field(default=12, ge=2, le=16)
    require_hitl: bool = True
    use_ai: bool = True
    use_vision: bool = True
    provider: ProviderChoice = "auto"


class RemoteInteractRequest(BaseModel):
    action: Literal["click", "type", "key", "scroll"]
    x: float | None = None
    y: float | None = None
    text: str = Field(default="", max_length=500)
    key: str = Field(default="Enter", max_length=40)
    delta_y: int = Field(default=420, ge=-2000, le=2000)


class ApprovalDecisionRequest(BaseModel):
    approved: bool
    note: str = Field(default="", max_length=300)


class RunSummary(BaseModel):
    run_id: str
    goal: str
    start_url: str
    browser: str
    status: RunStatus
    steps_executed: int = 0
    hitl_pauses: int = 0
    created_at: str
    updated_at: str


class RunRecord(BaseModel):
    run_id: str
    goal: str
    start_url: str
    browser: BrowserChoice = "chrome"
    headed: bool = False
    keep_open: bool = False
    use_persistent_profile: bool = False
    browser_open: bool = False
    max_steps: int = 12
    require_hitl: bool = True
    use_ai: bool = True
    use_vision: bool = True
    provider: ProviderChoice = "auto"
    status: RunStatus = "queued"
    error: str | None = None
    created_at: str
    updated_at: str
    current_url: str = ""
    current_title: str = ""
    latest_screenshot_url: str = ""
    pending_approval: PendingApproval | None = None
    steps: list[StepRecord] = Field(default_factory=list)
    events: list[PilotEvent] = Field(default_factory=list)
    extracted_items: list[dict[str, Any]] = Field(default_factory=list)
    final_answer: str = ""
    metrics: RunMetrics = Field(default_factory=RunMetrics)
