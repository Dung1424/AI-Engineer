"""Bộ điều phối Pipeline 4 tầng của Mây Guard & Bộ chấm điểm Golden Benchmark Precision/Recall."""

from __future__ import annotations

import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from code_reviewer.config import Settings
from code_reviewer.domain.ast_analyzer import analyze_ast_impacts
from code_reviewer.domain.diff_parser import parse_unified_diff, read_local_git_diff
from code_reviewer.domain.models import (
    BenchmarkCaseResult,
    BenchmarkSummary,
    DiffFile,
    ReviewReport,
    ReviewRequest,
    SamplePrMeta,
    StageTimings,
)
from code_reviewer.domain.repo_loader import (
    clone_github_repo,
    load_files_from_directory,
    load_files_from_uploads,
    wrap_plain_code_as_diff,
)
from code_reviewer.domain.samples import GOLDEN_SAMPLES, SAMPLE_MAP
from code_reviewer.domain.static_scanner import run_static_scan
from code_reviewer.domain.verifier import (
    render_github_markdown,
    score_and_decide,
    verify_and_merge_findings,
)
from code_reviewer.providers.dependency_auditor import audit_dependencies_osv
from code_reviewer.providers.llm_reviewer import build_repo_overview, run_llm_review
from code_reviewer.repositories.store import ReviewStore


class CodeReviewerService:
    def __init__(self, settings: Settings, store: ReviewStore):
        self.settings = settings
        self.store = store

    def list_samples(self) -> list[SamplePrMeta]:
        out: list[SamplePrMeta] = []
        for s in GOLDEN_SAMPLES:
            files = [df.path for df in parse_unified_diff(s.diff_text)]
            out.append(
                SamplePrMeta(
                    id=s.id,
                    title=s.title,
                    description=s.description,
                    badge=s.badge,  # type: ignore[arg-type]
                    expected_decision=s.expected_decision,
                    diff_preview_files=files,
                )
            )
        return out

    def _execute_pipeline(
        self,
        *,
        files: list[DiffFile],
        title: str,
        source_kind: str,
        use_ai: bool,
        repo_root: Path | None = None,
        persist: bool = True,
    ) -> ReviewReport:
        t0 = time.perf_counter()

        # Tầng 1: AST Blast Radius trên các file đã nạp
        t1_start = time.perf_counter()
        impacts = analyze_ast_impacts(files, repo_root=repo_root)
        t1_ms = (time.perf_counter() - t1_start) * 1000

        # Tầng 2: Quét tĩnh bảo mật & độ tin cậy (0 AI) + Quét CVE thư viện qua OSV.dev
        t2_start = time.perf_counter()
        static_findings = run_static_scan(files)
        cve_findings, dependencies_checked = audit_dependencies_osv(files, enabled=True)
        static_findings = static_findings + cve_findings
        t2_ms = (time.perf_counter() - t2_start) * 1000

        # Tầng 3: AI Reviewer đa lô song song (Cloudflare Llama 3.3 70B hoặc Heuristic offline)
        t3_start = time.perf_counter()
        llm_findings, ai_mode, model_used, llm_files_reviewed, llm_batches_run = run_llm_review(
            self.settings,
            files=files,
            impacts=impacts,
            static_findings=static_findings,
            use_ai=use_ai,
        )
        t3_ms = (time.perf_counter() - t3_start) * 1000

        # Tầng 4: Grounding Verifier (chống bịa số dòng) + Khử trùng + Chấm điểm PR/Repo
        t4_start = time.perf_counter()
        merged, dropped_hallucinations, dedup_count = verify_and_merge_findings(
            files, static_findings, llm_findings
        )
        score, decision, summary = score_and_decide(merged)
        repo_overview = build_repo_overview(
            self.settings,
            title=title,
            files=files,
            findings=merged,
            llm_files_reviewed=llm_files_reviewed,
            llm_batches_run=llm_batches_run,
            use_ai=use_ai,
        )
        repo_overview.dependencies_checked = dependencies_checked
        repo_overview.cve_findings_count = sum(1 for f in merged if f.rule_id == "DEP-CVE")
        markdown_comment = render_github_markdown(
            title=title,
            score=score,
            decision=decision,
            summary=summary,
            findings=merged,
            impacts=impacts,
            dropped_hallucinations=dropped_hallucinations,
        )
        t4_ms = (time.perf_counter() - t4_start) * 1000
        total_ms = (time.perf_counter() - t0) * 1000

        # Với repo lớn, ưu tiên hiển thị các file có lỗi trước (giới hạn 40 file giữ payload nhẹ)
        flagged_paths = {f.file for f in merged}
        ordered_files = sorted(files, key=lambda df: (df.path not in flagged_paths, df.path))
        display_files = ordered_files[:40]

        report = ReviewReport(
            id=f"rev-{uuid.uuid4().hex[:10]}",
            title=title,
            source_kind=source_kind,  # type: ignore[arg-type]
            created_at=datetime.now(timezone.utc).isoformat(),
            ai_mode=ai_mode,  # type: ignore[arg-type]
            model_used=model_used,
            score=score,
            decision=decision,
            summary=summary,
            scanned_files_count=len(files),
            repo_overview=repo_overview,
            files=display_files,
            ast_impacts=impacts[:30],
            findings=merged,
            dropped_hallucinations=dropped_hallucinations,
            deduplicated_count=dedup_count,
            timings=StageTimings(
                t1_diff_ast_ms=round(t1_ms, 2),
                t2_static_ms=round(t2_ms, 2),
                t3_llm_ms=round(t3_ms, 2),
                t4_verify_ms=round(t4_ms, 2),
                total_ms=round(total_ms, 2),
            ),
            markdown_comment=markdown_comment,
        )

        if persist:
            self.store.save(report)
        return report

    def run_upload_review(
        self,
        entries: list[tuple[str, bytes]],
        title: str = "Quét Repo tải lên",
        scope_profile: str = "production_code",
        include_dirs: list[str] | None = None,
        use_ai: bool = True,
        persist: bool = True,
    ) -> ReviewReport:
        """Quét đúng các phần cần quét của Repo tải lên (.zip, thư mục chọn lọc hoặc file code lẻ)."""
        files, _ = load_files_from_uploads(
            entries, scope_profile=scope_profile, include_dirs=include_dirs
        )
        clean_title = title.strip() or f"Repo tải lên ({len(files)} file)"
        return self._execute_pipeline(
            files=files,
            title=clean_title,
            source_kind="repo_upload",
            use_ai=use_ai,
            persist=persist,
        )

    def run_review(self, req: ReviewRequest, persist: bool = True) -> ReviewReport:
        repo_root: Path | None = None
        temp_clone_dir: Path | None = None

        try:
            if req.sample_id:
                sample = SAMPLE_MAP.get(req.sample_id)
                if not sample:
                    raise ValueError(f"Không tìm thấy PR mẫu: {req.sample_id}")
                files = parse_unified_diff(sample.diff_text)
                title = sample.title
                source_kind = "sample"
            elif req.github_url and req.github_url.strip():
                label, temp_clone_dir = clone_github_repo(req.github_url)
                files, _ = load_files_from_directory(
                    temp_clone_dir,
                    scope_profile=req.scope_profile,
                    include_dirs=req.include_dirs or None,
                )
                repo_root = temp_clone_dir
                title = req.title if req.title not in ("", "PR Review") else label
                source_kind = "github_url"
            elif req.repo_path and req.repo_path.strip():
                target = Path(req.repo_path).expanduser().resolve()
                if req.scan_mode == "git_diff":
                    label, diff_text = read_local_git_diff(str(target), req.git_scope)
                    if not diff_text.strip():
                        raise ValueError(
                            f"Không có thay đổi git nào ở chế độ `{req.git_scope}` trong `{target.name}`. "
                            "Hãy chuyển sang chế độ 'Quét các phần đã chọn' để kiểm tra mã nguồn."
                        )
                    files = parse_unified_diff(diff_text)
                    title = req.title if req.title not in ("", "PR Review") else label
                    source_kind = "git_repo"
                else:
                    files, _ = load_files_from_directory(
                        target,
                        scope_profile=req.scope_profile,
                        include_dirs=req.include_dirs or None,
                    )
                    title = (
                        req.title
                        if req.title not in ("", "PR Review")
                        else f"Repo · {target.name}"
                    )
                    source_kind = "repo_full"
                repo_root = target
            elif req.diff_text and req.diff_text.strip():
                raw = req.diff_text
                files = parse_unified_diff(raw)
                if not files:
                    # Hỗ trợ dán thẳng code Python/JS/Vue bình thường mà không cần header git diff
                    files = wrap_plain_code_as_diff(raw)
                title = req.title or "Kiểm tra đoạn mã"
                source_kind = "diff"
            else:
                raise ValueError(
                    "Hãy tải lên thư mục/file .zip, nhập link GitHub, chọn thư mục máy hoặc dán mã nguồn."
                )

            if not files:
                raise ValueError("Không có tệp mã nguồn hợp lệ nào để phân tích.")

            return self._execute_pipeline(
                files=files,
                title=title,
                source_kind=source_kind,
                use_ai=req.use_ai,
                repo_root=repo_root,
                persist=persist,
            )
        finally:
            if temp_clone_dir and temp_clone_dir.exists():
                shutil.rmtree(temp_clone_dir, ignore_errors=True)

    def run_golden_benchmark(self, use_ai: bool = False) -> BenchmarkSummary:
        """Đánh giá tự động Precision / Recall / F1 trên 6 PR chuẩn (4 PR lỗi + 2 PR sạch)."""
        cases: list[BenchmarkCaseResult] = []
        tp = 0
        fp = 0
        fn = 0
        hallucinations = 0

        for sample in GOLDEN_SAMPLES:
            report = self.run_review(
                ReviewRequest(sample_id=sample.id, use_ai=use_ai),
                persist=False,
            )
            hallucinations += report.dropped_hallucinations
            actual_rules = {f.rule_id for f in report.findings}
            expected_set = set(sample.expected_rules)

            matched = sorted(expected_set & actual_rules)
            missing = expected_set - actual_rules
            extra_fp = len(actual_rules - expected_set) if not expected_set else 0

            tp += len(matched)
            fn += len(missing)
            fp += extra_fp

            passed = (
                len(missing) == 0
                and extra_fp == 0
                and report.decision == sample.expected_decision
            )
            cases.append(
                BenchmarkCaseResult(
                    sample_id=sample.id,
                    title=sample.title,
                    expected_rules=sample.expected_rules,
                    matched_rules=matched,
                    false_positives=extra_fp,
                    decision_expected=sample.expected_decision,
                    decision_actual=report.decision,
                    passed=passed,
                )
            )

        precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
        f1 = (
            (2 * precision * recall) / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )

        return BenchmarkSummary(
            total_cases=len(cases),
            passed_cases=sum(1 for c in cases if c.passed),
            precision=round(precision, 4),
            recall=round(recall, 4),
            f1=round(f1, 4),
            hallucinations_dropped=hallucinations,
            cases=cases,
        )
