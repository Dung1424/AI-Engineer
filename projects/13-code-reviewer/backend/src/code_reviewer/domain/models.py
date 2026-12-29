"""Lược đồ dữ liệu chuẩn (Pydantic) cho toàn bộ pipeline 4 tầng của Mây Guard."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["critical", "high", "medium", "low"]
Category = Literal["security", "bug", "performance", "maintainability"]
MergeDecision = Literal["BLOCK", "COMMENT", "APPROVE"]
FindingSource = Literal["static", "ast", "llm"]


class DiffLine(BaseModel):
    kind: Literal["add", "del", "context"]
    old_line: int | None = None
    new_line: int | None = None
    content: str


class DiffHunk(BaseModel):
    header: str
    old_start: int
    new_start: int
    lines: list[DiffLine] = Field(default_factory=list)


class DiffFile(BaseModel):
    path: str
    language: str
    added_count: int = 0
    deleted_count: int = 0
    hunks: list[DiffHunk] = Field(default_factory=list)


class AstImpact(BaseModel):
    file: str
    symbol: str
    kind: Literal["function", "class", "method"]
    line: int
    callers: list[str] = Field(default_factory=list)


class ReviewFinding(BaseModel):
    id: str
    file: str
    line: int
    severity: Severity
    category: Category
    source: FindingSource
    rule_id: str
    title: str
    evidence: str
    explanation: str
    suggested_patch: str = ""
    verified: bool = True


class StageTimings(BaseModel):
    t1_diff_ast_ms: float = 0.0
    t2_static_ms: float = 0.0
    t3_llm_ms: float = 0.0
    t4_verify_ms: float = 0.0
    total_ms: float = 0.0


class RepoOverview(BaseModel):
    tech_stack: list[str] = Field(default_factory=list)
    total_lines_scanned: int = 0
    llm_files_reviewed: int = 0
    llm_batches_run: int = 0
    dependencies_checked: int = 0
    cve_findings_count: int = 0
    architecture_summary: str = ""
    top_priorities: list[str] = Field(default_factory=list)


class ReviewReport(BaseModel):
    id: str
    title: str
    source_kind: Literal["sample", "diff", "git_repo", "repo_upload", "repo_full", "github_url"]
    created_at: str
    ai_mode: Literal["cloudflare", "heuristic"]
    model_used: str
    score: int
    decision: MergeDecision
    summary: str
    scanned_files_count: int = 0
    repo_overview: RepoOverview = Field(default_factory=RepoOverview)
    files: list[DiffFile] = Field(default_factory=list)
    ast_impacts: list[AstImpact] = Field(default_factory=list)
    findings: list[ReviewFinding] = Field(default_factory=list)
    dropped_hallucinations: int = 0
    deduplicated_count: int = 0
    timings: StageTimings = Field(default_factory=StageTimings)
    markdown_comment: str = ""


class ReviewRequest(BaseModel):
    title: str = "PR Review"
    diff_text: str | None = None
    sample_id: str | None = None
    repo_path: str | None = None
    github_url: str | None = None
    scan_mode: Literal["full_repo", "git_diff"] = "full_repo"
    scope_profile: Literal["production_code", "security_critical", "all_code"] = "production_code"
    include_dirs: list[str] = Field(default_factory=list)
    git_scope: Literal["working", "staged", "last_commit"] = "working"
    use_ai: bool = True


class RepoPreviewRequest(BaseModel):
    repo_path: str


class SamplePrMeta(BaseModel):
    id: str
    title: str
    description: str
    badge: Literal["vulnerable", "buggy", "clean"]
    expected_decision: MergeDecision
    diff_preview_files: list[str]


class BenchmarkCaseResult(BaseModel):
    sample_id: str
    title: str
    expected_rules: list[str]
    matched_rules: list[str]
    false_positives: int
    decision_expected: MergeDecision
    decision_actual: MergeDecision
    passed: bool


class BenchmarkSummary(BaseModel):
    total_cases: int
    passed_cases: int
    precision: float
    recall: float
    f1: float
    hallucinations_dropped: int
    cases: list[BenchmarkCaseResult]
