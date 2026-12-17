"""Worker nền xử lý hàng đợi analysis_jobs trong SQLite với Lease, Retry, Crash Recovery và Safety-Aware Gating."""

import logging
import threading
import time

from image_review.domain.errors import AppError
from image_review.domain.policy import compute_routing_lane, decide_vision_gating, evaluate
from image_review.domain.schemas import Analysis, PipelineStep, VisionAssessment

logger = logging.getLogger(__name__)

LANE_LABELS = {
    "red": "Đỏ (Khẩn / Chặn)",
    "yellow": "Vàng (Người duyệt)",
    "green": "Xanh (An toàn rõ)",
}


class AnalysisJobWorker:
    def __init__(self, repository, analyzer, vision_client, settings):
        self.repository = repository
        self.analyzer = analyzer
        self.vision_client = vision_client
        self.settings = settings
        self._stop_event = threading.Event()
        self._wakeup_event = threading.Event()
        self._thread = None

    def start(self):
        recovered = self.repository.recover_stale_jobs()
        if recovered:
            logger.info("Đã khôi phục %s job bị gián đoạn trước đó.", recovered)
        if not self.settings.async_worker_enabled:
            return
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop, name="may-lens-job-worker", daemon=True
        )
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self._wakeup_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=5.0)
        self._thread = None

    def notify(self):
        self._wakeup_event.set()

    def _run_loop(self):
        last_recovery = time.monotonic()
        while not self._stop_event.is_set():
            try:
                worked = self.process_next_job()
                if worked:
                    continue
                now_mono = time.monotonic()
                if now_mono - last_recovery >= 15.0:
                    self.repository.recover_stale_jobs()
                    last_recovery = now_mono
            except Exception:
                logger.exception("Lỗi vòng lặp AnalysisJobWorker.")
            self._wakeup_event.wait(timeout=1.0)
            self._wakeup_event.clear()

    def process_next_job(self, job_id: str = None, propagate_conflict: bool = False) -> bool:
        job = self.repository.claim_next_job(
            lease_seconds=self.settings.job_lease_seconds, job_id=job_id
        )
        if job is None:
            return False
        try:
            self._execute_job(job)
        except AppError as error:
            if error.code == "revision_conflict" and propagate_conflict:
                raise
            if error.code != "revision_conflict":
                self.repository.fail_job(job["id"], job["image_id"], error.message)
        except Exception as error:
            logger.exception("Job %s thất bại.", job["id"])
            self.repository.fail_job(
                job["id"],
                job["image_id"],
                f"Lỗi xử lý phân tích: {type(error).__name__}",
            )
        return True

    def _execute_job(self, job: dict):
        started_all = time.perf_counter()
        owner = job["owner_id"]
        image_id = job["image_id"]
        job_type = job["job_type"]
        canonical = job["content"]
        policy = self.repository.get_policy(owner)
        trace = []

        # Tầng 1: Sàng lọc cục bộ (hoặc tái dùng nếu là escalate_vision thủ công).
        t1_start = time.perf_counter()
        if job_type == "escalate_vision" and job.get("latest_analysis_json"):
            analysis = Analysis.model_validate_json(job["latest_analysis_json"])
            t1_ms = 0
            stage1_detail = "Tái sử dụng kết quả Tầng 1 gần nhất để gọi bổ sung Vision AI."
        else:
            self.repository.update_job_stage(job["id"], image_id, "stage1_triage")
            _, analysis = self.analyzer.run(canonical, canonical=True, policy=policy)
            t1_ms = round((time.perf_counter() - t1_start) * 1000)
            qr_note = (
                f"Phát hiện {len(analysis.qr.payloads)} mã QR"
                if analysis.qr.found
                else "Không có QR"
            )
            stage1_detail = (
                f"Chất lượng ({analysis.quality.width}×{analysis.quality.height}, "
                f"sáng {analysis.quality.brightness:.0f}, biên {analysis.quality.sharpness:.0f}) · {qr_note}"
            )

        # Tầng 0: Đối chiếu dHash Blocklist / gần trùng trong kho.
        t0_start = time.perf_counter()
        matches = self.repository.find_perceptual_matches(
            owner,
            analysis.perceptual_hash,
            policy.phash_max_distance,
            exclude_id=image_id,
        )
        t0_ms = round((time.perf_counter() - t0_start) * 1000)
        blocklist_hits = [m for m in matches if m.is_blocklist]
        if blocklist_hits:
            best = blocklist_hits[0]
            trace.append(
                PipelineStep(
                    stage="stage0_blocklist",
                    label="Tầng 0 · Blocklist dHash",
                    status="flagged",
                    duration_ms=t0_ms,
                    detail=f"Trùng ảnh đã từ chối '{best.matched_name}' (cách {best.hamming_distance} bit) → Dừng sớm VLM.",
                )
            )
        elif matches:
            best = matches[0]
            trace.append(
                PipelineStep(
                    stage="stage0_blocklist",
                    label="Tầng 0 · Blocklist dHash",
                    status="flagged",
                    duration_ms=t0_ms,
                    detail=f"Gần trùng ảnh '{best.matched_name}' (cách {best.hamming_distance} bit).",
                )
            )
        else:
            trace.append(
                PipelineStep(
                    stage="stage0_blocklist",
                    label="Tầng 0 · Blocklist dHash",
                    status="passed",
                    duration_ms=t0_ms,
                    detail="Không trùng ảnh nào trong kho hoặc Blocklist.",
                )
            )

        stage1_flagged = bool(
            analysis.qr.found
            or analysis.quality.sharpness < policy.blur_threshold
            or min(analysis.quality.width, analysis.quality.height) < policy.min_short_side
        )
        trace.append(
            PipelineStep(
                stage="stage1_triage",
                label="Tầng 1 · Sàng lọc local & QR",
                status="flagged" if stage1_flagged else "passed",
                duration_ms=t1_ms,
                detail=stage1_detail,
            )
        )

        # Tầng 2: Safety-Aware Vision Gating -> Cloudflare Llama 4 Scout.
        should_call, skip_reason, gate_detail = decide_vision_gating(
            policy,
            analysis.quality,
            analysis.safety,
            perceptual_matches=matches,
            qr=analysis.qr,
            force_vision=job["force_vision"],
        )
        if not should_call:
            vision = VisionAssessment(
                status="skipped",
                model=self.settings.cloudflare_vision_model,
                skip_reason=skip_reason,
                message=gate_detail,
            )
            trace.append(
                PipelineStep(
                    stage="stage2_vision",
                    label="Tầng 2 · Vision AI Gating",
                    status="skipped",
                    duration_ms=0,
                    detail=gate_detail,
                )
            )
        elif self.vision_client is None or not self.vision_client.is_configured():
            vision = VisionAssessment(
                status="not_configured",
                model=self.settings.cloudflare_vision_model,
                message="Chưa cấu hình Cloudflare Vision; dùng kết quả phân tích local.",
            )
            trace.append(
                PipelineStep(
                    stage="stage2_vision",
                    label="Tầng 2 · Vision AI Gating",
                    status="skipped",
                    duration_ms=0,
                    detail="Chưa cấu hình Cloudflare Vision API; giữ kết quả local.",
                )
            )
        else:
            self.repository.update_job_stage(job["id"], image_id, "stage2_vision")
            t2_start = time.perf_counter()
            vision = self.vision_client.assess(canonical)
            t2_ms = (
                vision.latency_ms
                if vision.latency_ms is not None
                else round((time.perf_counter() - t2_start) * 1000)
            )
            if vision.status == "ready":
                v_status = (
                    "flagged"
                    if vision.safety_risk in {"medium", "high"} or vision.flags
                    else "passed"
                )
                v_detail = (
                    f"{vision.business_category or 'Đã phân tích'} · rủi ro {vision.safety_risk} "
                    f"({gate_detail})"
                )
            else:
                v_status = "fallback"
                v_detail = vision.message
            trace.append(
                PipelineStep(
                    stage="stage2_vision",
                    label="Tầng 2 · Cloudflare Vision AI",
                    status=v_status,
                    duration_ms=t2_ms,
                    detail=v_detail,
                )
            )

        # Tầng 3: Policy tổng hợp & phân 3 làn (Red / Yellow / Green).
        self.repository.update_job_stage(job["id"], image_id, "stage3_policy")
        t3_start = time.perf_counter()
        evaluated_policy, signals, recommendation, risk_score, priority, sensitive_blur = evaluate(
            analysis.quality,
            analysis.safety,
            policy=policy,
            perceptual_matches=matches,
            vision=vision,
            qr=analysis.qr,
        )
        routing_lane = compute_routing_lane(
            signals, risk_score, analysis.safety, vision, policy=evaluated_policy
        )
        t3_ms = round((time.perf_counter() - t3_start) * 1000)
        trace.append(
            PipelineStep(
                stage="stage3_policy",
                label="Tầng 3 · Policy & Phân làn",
                status="flagged" if routing_lane == "red" else "passed",
                duration_ms=t3_ms,
                detail=f"Làn {LANE_LABELS[routing_lane]} · Rủi ro {risk_score}/100 · Ưu tiên {priority}",
            )
        )

        total_ms = round((time.perf_counter() - started_all) * 1000)
        enriched = analysis.model_copy(
            update={
                "vision": vision,
                "perceptual_matches": matches,
                "pipeline_trace": trace,
                "policy": evaluated_policy,
                "signals": signals,
                "recommendation": recommendation,
                "routing_lane": routing_lane,
                "risk_score": risk_score,
                "priority": priority,
                "sensitive_blur": sensitive_blur,
                "duration_ms": max(analysis.duration_ms, total_ms),
            }
        )
        self.repository.complete_job(
            job_id=job["id"],
            owner=owner,
            image_id=image_id,
            job_type=job_type,
            expected_revision=job["expected_revision"],
            analysis=enriched,
            auto_approve=evaluated_policy.auto_approve_low_risk,
            actor_email=job["actor_email"],
            actor_role=job["actor_role"],
        )
