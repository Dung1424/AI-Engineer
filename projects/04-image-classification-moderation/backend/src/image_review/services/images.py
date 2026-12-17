import csv
import hashlib
import io
import re
import time

from image_review.config import BACKEND_ROOT
from image_review.domain.errors import AppError
from image_review.domain.policy import compute_routing_lane, evaluate
from image_review.domain.schemas import (
    Analysis,
    PipelineStep,
    Policy,
    QRCodeResult,
    Safety,
    VisionAssessment,
)
from image_review.providers.image_worker import measure_quality, sanitize
from image_review.providers.phash import compute_dhash
from image_review.services.analysis import MAX_UPLOAD

SAMPLES = {
    "flower": {
        "filename": "flower.jpg",
        "title": "Cận cảnh một bông hoa",
        "description": "Thử phân loại ảnh tự nhiên, quan sát top 5 nhãn và nhóm nghiệp vụ.",
    },
    "architecture": {
        "filename": "architecture.jpg",
        "title": "Một góc kiến trúc",
        "description": "Quan sát model phân biệt các loại công trình và đo OOD.",
    },
    "dark": {
        "filename": "dark-flower.jpg",
        "title": "Khi ảnh thiếu sáng",
        "description": "Bản giảm sáng để thử tín hiệu chất lượng và điểm rủi ro.",
    },
    "blurred": {
        "filename": "blurred-flower.jpg",
        "title": "Khi ảnh ít chi tiết",
        "description": "Bản làm mờ để thử cảnh báo, OOD và dHash gần trùng với ảnh gốc.",
    },
}


class ImageService:
    def __init__(self, repository, analyzer, vision_client=None, worker=None, settings=None):
        self.repository = repository
        self.analyzer = analyzer
        self.vision_client = vision_client
        self.worker = worker
        self.settings = settings

    @property
    def _async_enabled(self) -> bool:
        return bool(self.settings is None or self.settings.async_worker_enabled)

    @property
    def _max_attempts(self) -> int:
        return self.settings.job_max_attempts if self.settings is not None else 2

    def _build_initial_analysis(self, owner: str, data: bytes, policy: Policy):
        """Sync Ingestion (<100ms): chuẩn hóa JPEG, xóa EXIF, đo chất lượng, tính dHash và quét Tầng 0 Blocklist."""
        started = time.perf_counter()
        image, canonical = sanitize(data)
        quality = measure_quality(image)
        perceptual_hash = compute_dhash(image)
        matches = self.repository.find_perceptual_matches(
            owner, perceptual_hash, policy.phash_max_distance
        )
        t0_ms = round((time.perf_counter() - started) * 1000)
        blocklist_hits = [m for m in matches if m.is_blocklist]
        safety = Safety(
            status="not_configured",
            model="pending-worker",
            message="Đang chờ phân tích ở nền…",
        )
        evaluated_policy, signals, recommendation, risk_score, priority, sensitive_blur = evaluate(
            quality,
            safety,
            policy=policy,
            perceptual_matches=matches,
            vision=VisionAssessment(),
            qr=QRCodeResult(),
        )
        routing_lane = compute_routing_lane(
            signals, risk_score, safety, None, policy=evaluated_policy
        )
        stage0_detail = (
            f"Trùng ảnh đã từ chối '{blocklist_hits[0].matched_name}' (cách {blocklist_hits[0].hamming_distance} bit) — bật sẵn Blur Guard."
            if blocklist_hits
            else (
                f"Gần trùng '{matches[0].matched_name}' (cách {matches[0].hamming_distance} bit)."
                if matches
                else "Chuẩn hóa JPEG, xóa EXIF và chưa thấy trùng Blocklist; đã xếp hàng chờ Tầng 1."
            )
        )
        analysis = Analysis(
            quality=quality,
            safety=safety,
            qr=QRCodeResult(),
            vision=VisionAssessment(),
            perceptual_hash=perceptual_hash,
            perceptual_matches=matches,
            pipeline_trace=[
                PipelineStep(
                    stage="stage0_blocklist",
                    label="Tầng 0 · Ingest & Blocklist dHash",
                    status="flagged" if matches else "passed",
                    duration_ms=t0_ms,
                    detail=stage0_detail,
                )
            ],
            signals=signals,
            recommendation=recommendation,
            routing_lane=routing_lane,
            risk_score=risk_score,
            priority=priority,
            sensitive_blur=sensitive_blur,
            policy=evaluated_policy,
            duration_ms=t0_ms,
        )
        return canonical, analysis

    def upload(self, owner, filename, data, actor=None):
        if not data or len(data) > MAX_UPLOAD:
            raise AppError("file_size", "Ảnh cần có nội dung, tối đa 5 MiB.", 413)
        name = re.sub(
            r"[\x00-\x1f\x7f]", "", (filename or "image").replace("\\", "/").split("/")[-1]
        )[:180]
        fingerprint = hashlib.sha256(data).hexdigest()
        duplicate = self.repository.find_duplicate(owner, fingerprint)
        if duplicate:
            return duplicate, False
        policy = self.repository.get_policy(owner)
        canonical, initial_analysis = self._build_initial_analysis(owner, data, policy)
        detail, created, job_id = self.repository.create_with_job(
            owner,
            fingerprint,
            name or "image",
            canonical,
            initial_analysis,
            max_attempts=self._max_attempts,
            actor=actor,
        )
        if not created or job_id is None:
            return detail, False
        if self._async_enabled and self.worker is not None:
            self.worker.notify()
            return detail, True
        if self.worker is not None:
            self.worker.process_next_job(job_id=job_id)
            return self.repository.get(owner, detail.id), True
        return detail, True

    def sample_path(self, sample_id):
        if sample_id not in SAMPLES:
            raise AppError("sample_not_found", "Không có ảnh mẫu này.", 404)
        return BACKEND_ROOT / "data/samples" / SAMPLES[sample_id]["filename"]

    def sample(self, owner, sample_id, actor=None):
        path = self.sample_path(sample_id)
        return self.upload(owner, path.name, path.read_bytes(), actor=actor)

    def review(self, owner, image_id, request, actor=None):
        if actor and actor["role"] not in {"moderator", "admin"}:
            raise AppError(
                "forbidden",
                "Chỉ kiểm duyệt viên (moderator) hoặc quản trị (admin) mới được lưu quyết định duyệt.",
                403,
            )
        if not request.inspected:
            raise AppError(
                "inspection_required",
                "Cần xác nhận đã xem ảnh và các tín hiệu trước khi lưu quyết định.",
                422,
            )
        if len(request.reason.strip()) < 5:
            raise AppError("reason_required", "Lý do cần ít nhất 5 ký tự có nội dung.", 422)
        return self.repository.review(owner, image_id, request, actor=actor)

    def reanalyze(self, owner, image_id, revision, actor=None):
        if actor and actor["role"] not in {"moderator", "admin"}:
            raise AppError(
                "forbidden",
                "Chỉ kiểm duyệt viên (moderator) hoặc quản trị (admin) mới được phân tích lại ảnh.",
                403,
            )
        detail, job_id = self.repository.enqueue_existing_job(
            owner,
            image_id,
            revision,
            job_type="reanalyze",
            force_vision=False,
            max_attempts=self._max_attempts,
            actor=actor,
        )
        if self._async_enabled and self.worker is not None:
            self.worker.notify()
            return detail
        if self.worker is not None:
            self.worker.process_next_job(job_id=job_id, propagate_conflict=True)
            return self.repository.get(owner, image_id)
        return detail

    def escalate_vision(self, owner, image_id, revision, actor=None):
        if actor and actor["role"] not in {"moderator", "admin"}:
            raise AppError(
                "forbidden",
                "Chỉ kiểm duyệt viên (moderator) hoặc quản trị (admin) mới được gọi Vision AI thủ công.",
                403,
            )
        if self.vision_client is None or not self.vision_client.is_configured():
            raise AppError(
                "vision_not_configured",
                "Chưa cấu hình Cloudflare Vision API trong backend/.env để gọi thủ công.",
                422,
            )
        detail, job_id = self.repository.enqueue_existing_job(
            owner,
            image_id,
            revision,
            job_type="escalate_vision",
            force_vision=True,
            max_attempts=self._max_attempts,
            actor=actor,
        )
        if self._async_enabled and self.worker is not None:
            self.worker.notify()
            return detail
        if self.worker is not None:
            self.worker.process_next_job(job_id=job_id, propagate_conflict=True)
            return self.repository.get(owner, image_id)
        return detail

    def retry_job(self, owner, image_id, actor=None):
        if actor and actor["role"] not in {"moderator", "admin"}:
            raise AppError(
                "forbidden",
                "Chỉ kiểm duyệt viên (moderator) hoặc quản trị (admin) mới được thử phân tích lại.",
                403,
            )
        current = self.repository.get(owner, image_id)
        if current.processing_state != "failed":
            raise AppError("not_failed", "Ảnh này không ở trạng thái lỗi phân tích.", 409)
        detail, job_id = self.repository.enqueue_existing_job(
            owner,
            image_id,
            None,
            job_type="retry",
            force_vision=False,
            max_attempts=self._max_attempts,
            actor=actor,
        )
        if self._async_enabled and self.worker is not None:
            self.worker.notify()
            return detail
        if self.worker is not None:
            self.worker.process_next_job(job_id=job_id)
            return self.repository.get(owner, image_id)
        return detail

    def queue_stats(self, owner):
        return self.repository.queue_stats(owner)

    def get_policy(self, owner):
        return self.repository.get_policy(owner)

    def update_policy(self, owner, body, actor):
        if actor["role"] != "admin":
            raise AppError(
                "forbidden", "Chỉ quản trị viên (admin) mới được chỉnh ngưỡng Policy.", 403
            )
        if body.dark_brightness >= body.bright_brightness:
            raise AppError(
                "invalid_policy",
                "Ngưỡng ảnh tối phải nhỏ hơn ngưỡng ảnh sáng mạnh.",
                422,
            )
        policy = Policy(version="local-v3", **body.model_dump())
        return self.repository.save_policy(owner, policy, actor)

    def export(self, owner, image_id):
        image = self.repository.get(owner, image_id)
        return {
            "schema_version": 3,
            "image": image.model_dump(),
            "note": "Quyết định kiểm duyệt có lịch sử actor và Pipeline Trace; chưa phải chứng nhận pháp lý hay bản quyền.",
        }

    def export_csv(self, items: list) -> str:
        buffer = io.StringIO()
        buffer.write("\ufeff")
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "id",
                "name",
                "status",
                "processing_state",
                "routing_lane",
                "priority",
                "risk_score",
                "recommendation",
                "qr_found",
                "vision_status",
                "business_group",
                "summary_vi",
                "category",
                "reason",
                "signals",
                "perceptual_hash",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )
        for image in items:
            writer.writerow(
                [
                    image.id,
                    image.name,
                    image.status,
                    image.processing_state,
                    image.routing_lane,
                    image.priority,
                    image.risk_score,
                    image.recommendation,
                    "yes" if image.qr_found else "no",
                    image.vision_status,
                    image.business_group or "",
                    image.summary_vi or "",
                    image.category,
                    image.reason,
                    "; ".join(image.signal_codes),
                    image.perceptual_hash,
                    image.reviewed_by or "",
                    image.reviewed_at or "",
                    image.updated_at,
                ]
            )
        return buffer.getvalue()

    def export_batch(self, owner, status_filter="all"):
        details = self.repository.list_details(owner, status_filter=status_filter)
        return {
            "schema_version": 3,
            "count": len(details),
            "status_filter": status_filter,
            "items": [item.model_dump() for item in details],
        }, details
