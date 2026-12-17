import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from image_review.database import write_transaction
from image_review.domain.errors import AppError
from image_review.domain.schemas import (
    Analysis,
    ImageDetail,
    ImageSummary,
    PerceptualMatch,
    Policy,
)
from image_review.providers.phash import hamming_distance
from image_review.repositories.models import (
    AnalysisJob,
    AnalysisRecord,
    ImageRecord,
    ReviewEvent,
    WorkspacePolicy,
)


def now():
    return datetime.now(timezone.utc).isoformat()


def future_iso(seconds: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


class ImageRepository:
    def __init__(self, session_factory, max_images):
        self.session_factory, self.max_images = session_factory, max_images

    def row(self, session, owner, image_id):
        row = session.scalar(
            select(ImageRecord).where(ImageRecord.id == image_id, ImageRecord.owner_id == owner)
        )
        if row is None:
            raise AppError("not_found", "Không tìm thấy ảnh trong kho này.", 404)
        return row

    def latest(self, session, image_id):
        return session.scalar(
            select(AnalysisRecord)
            .where(AnalysisRecord.image_id == image_id)
            .order_by(AnalysisRecord.id.desc())
            .limit(1)
        )

    def get_policy(self, owner: str) -> Policy:
        with self.session_factory() as session:
            record = session.get(WorkspacePolicy, owner)
            if record is None:
                return Policy()
            return Policy.model_validate_json(record.policy_json)

    def save_policy(self, owner: str, policy: Policy, actor: dict) -> Policy:
        with write_transaction(self.session_factory) as session:
            record = session.get(WorkspacePolicy, owner)
            serialized = policy.model_dump_json()
            timestamp = now()
            if record is None:
                session.add(
                    WorkspacePolicy(
                        workspace_id=owner,
                        policy_json=serialized,
                        updated_by=actor["email"] if actor else None,
                        updated_at=timestamp,
                    )
                )
            else:
                record.policy_json = serialized
                record.updated_by = actor["email"] if actor else None
                record.updated_at = timestamp
        return policy

    def find_perceptual_matches(
        self,
        owner: str,
        perceptual_hash: str,
        max_distance: int,
        exclude_id: str = None,
    ) -> list:
        if not perceptual_hash:
            return []
        matches = []
        with self.session_factory() as session:
            rows = session.execute(
                select(
                    ImageRecord.id,
                    ImageRecord.name,
                    ImageRecord.status,
                    ImageRecord.perceptual_hash,
                ).where(ImageRecord.owner_id == owner, ImageRecord.perceptual_hash != "")
            ).all()
        for row_id, row_name, row_status, row_phash in rows:
            if exclude_id and row_id == exclude_id:
                continue
            dist = hamming_distance(perceptual_hash, row_phash)
            if dist <= max_distance:
                matches.append(
                    PerceptualMatch(
                        matched_image_id=row_id,
                        matched_name=row_name,
                        matched_status=row_status,
                        hamming_distance=dist,
                        is_blocklist=(row_status == "rejected"),
                    )
                )
        matches.sort(key=lambda item: (not item.is_blocklist, item.hamming_distance))
        return matches[:10]

    def summary(self, row, analysis):
        vision_ready = bool(analysis.vision and analysis.vision.status == "ready")
        vision_category = (
            analysis.vision.business_category
            if vision_ready and analysis.vision.business_category
            else None
        )
        vision_summary = (
            analysis.vision.summary_vi if vision_ready and analysis.vision.summary_vi else None
        )
        return ImageSummary(
            id=row.id,
            name=row.name,
            status=row.status,
            revision=row.revision,
            category=row.category,
            created_at=row.created_at,
            updated_at=row.updated_at,
            width=analysis.quality.width,
            height=analysis.quality.height,
            recommendation=analysis.recommendation,
            routing_lane=analysis.routing_lane,
            risk_score=analysis.risk_score,
            priority=analysis.priority,
            sensitive_blur=analysis.sensitive_blur,
            processing_state=row.processing_state or "done",
            processing_stage=row.processing_stage or "",
            processing_error=row.processing_error or "",
            perceptual_hash=row.perceptual_hash or analysis.perceptual_hash,
            qr_found=bool(analysis.qr and analysis.qr.found),
            vision_status=analysis.vision.status if analysis.vision else "not_configured",
            signal_codes=[sig.code for sig in analysis.signals],
            business_group=vision_category,
            summary_vi=vision_summary,
            reviewed_by=row.reviewed_by,
            reviewed_at=row.reviewed_at,
        )

    def detail(self, session, row):
        analysis = Analysis.model_validate_json(self.latest(session, row.id).payload_json)
        events = session.scalars(
            select(ReviewEvent)
            .where(ReviewEvent.image_id == row.id)
            .order_by(ReviewEvent.id.desc())
        ).all()
        return ImageDetail(
            **self.summary(row, analysis).model_dump(),
            analysis=analysis,
            reason=row.reason,
            history=[
                {
                    "revision": event.revision,
                    "action": event.action,
                    "analysis_id": event.analysis_id,
                    "actor_email": event.actor_email,
                    "actor_role": event.actor_role,
                    "created_at": event.created_at,
                    "changes": json.loads(event.changes_json),
                }
                for event in events
            ],
        )

    def list(self, owner, sort_by="priority"):
        with self.session_factory() as session:
            rows = session.scalars(
                select(ImageRecord)
                .where(ImageRecord.owner_id == owner)
                .order_by(ImageRecord.created_at.desc())
            ).all()
            items = [
                self.summary(
                    row, Analysis.model_validate_json(self.latest(session, row.id).payload_json)
                )
                for row in rows
            ]
        if sort_by == "priority":
            status_rank = {"pending": 0, "rejected": 1, "approved": 2}
            prio_rank = {"critical": 0, "high": 1, "normal": 2}
            items.sort(
                key=lambda item: (
                    status_rank.get(item.status, 3),
                    prio_rank.get(item.priority, 3),
                    -item.risk_score,
                )
            )
        return items

    def list_details(self, owner, status_filter=None):
        with self.session_factory() as session:
            query = (
                select(ImageRecord)
                .where(ImageRecord.owner_id == owner)
                .order_by(ImageRecord.updated_at.desc())
            )
            if status_filter and status_filter != "all":
                query = query.where(ImageRecord.status == status_filter)
            rows = session.scalars(query).all()
            return [self.detail(session, row) for row in rows]

    def get(self, owner, image_id):
        with self.session_factory() as session:
            return self.detail(session, self.row(session, owner, image_id))

    def content(self, owner, image_id):
        with self.session_factory() as session:
            return self.row(session, owner, image_id).content

    def snapshot(self, owner, image_id, analysis_id):
        with self.session_factory() as session:
            self.row(session, owner, image_id)
            analysis = session.scalar(
                select(AnalysisRecord).where(
                    AnalysisRecord.id == analysis_id, AnalysisRecord.image_id == image_id
                )
            )
            if analysis is None:
                raise AppError("not_found", "Không có lần phân tích này.", 404)
            return Analysis.model_validate_json(analysis.payload_json)

    def find_duplicate(self, owner, fingerprint):
        with self.session_factory() as session:
            row = session.scalar(
                select(ImageRecord).where(
                    ImageRecord.owner_id == owner, ImageRecord.source_hash == fingerprint
                )
            )
            return self.detail(session, row) if row else None

    def create(self, owner, fingerprint, name, content, analysis, actor=None):
        with write_transaction(self.session_factory) as session:
            duplicate = session.scalar(
                select(ImageRecord).where(
                    ImageRecord.owner_id == owner, ImageRecord.source_hash == fingerprint
                )
            )
            if duplicate:
                return self.detail(session, duplicate), False
            count = session.scalar(
                select(func.count()).select_from(ImageRecord).where(ImageRecord.owner_id == owner)
            )
            if count >= self.max_images:
                raise AppError("library_full", "Kho ảnh đã đầy; xóa bớt trước khi thêm.", 409)
            created_at = now()
            row = ImageRecord(
                id=uuid.uuid4().hex,
                owner_id=owner,
                source_hash=fingerprint,
                perceptual_hash=analysis.perceptual_hash or "",
                name=name,
                content=content,
                status="pending",
                revision=1,
                category="",
                reason="",
                risk_score=analysis.risk_score,
                priority=analysis.priority,
                processing_state="done",
                processing_stage="",
                processing_error="",
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(row)
            session.flush()
            result = AnalysisRecord(
                image_id=row.id, payload_json=analysis.model_dump_json(), created_at=created_at
            )
            session.add(result)
            session.flush()
            session.add(
                ReviewEvent(
                    image_id=row.id,
                    analysis_id=result.id,
                    revision=1,
                    action="analyzed",
                    changes_json="{}",
                    actor_email=actor["email"] if actor else None,
                    actor_role=actor["role"] if actor else None,
                    created_at=created_at,
                )
            )
            session.flush()
            return self.detail(session, row), True

    def create_with_job(
        self,
        owner,
        fingerprint,
        name,
        content,
        initial_analysis,
        max_attempts=2,
        actor=None,
    ):
        """Transactional Outbox: lưu ảnh + analysis khởi tạo + job phân tích trong CÙNG 1 transaction."""
        with write_transaction(self.session_factory) as session:
            duplicate = session.scalar(
                select(ImageRecord).where(
                    ImageRecord.owner_id == owner, ImageRecord.source_hash == fingerprint
                )
            )
            if duplicate:
                return self.detail(session, duplicate), False, None
            count = session.scalar(
                select(func.count()).select_from(ImageRecord).where(ImageRecord.owner_id == owner)
            )
            if count >= self.max_images:
                raise AppError("library_full", "Kho ảnh đã đầy; xóa bớt trước khi thêm.", 409)
            created_at = now()
            row = ImageRecord(
                id=uuid.uuid4().hex,
                owner_id=owner,
                source_hash=fingerprint,
                perceptual_hash=initial_analysis.perceptual_hash or "",
                name=name,
                content=content,
                status="pending",
                revision=1,
                category="",
                reason="",
                risk_score=initial_analysis.risk_score,
                priority=initial_analysis.priority,
                processing_state="queued",
                processing_stage="stage0_blocklist",
                processing_error="",
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(row)
            session.flush()
            result = AnalysisRecord(
                image_id=row.id,
                payload_json=initial_analysis.model_dump_json(),
                created_at=created_at,
            )
            session.add(result)
            session.flush()
            session.add(
                ReviewEvent(
                    image_id=row.id,
                    analysis_id=result.id,
                    revision=1,
                    action="queued",
                    changes_json="{}",
                    actor_email=actor["email"] if actor else None,
                    actor_role=actor["role"] if actor else None,
                    created_at=created_at,
                )
            )
            job = AnalysisJob(
                id=uuid.uuid4().hex,
                image_id=row.id,
                owner_id=owner,
                job_type="initial",
                status="queued",
                stage="stage0_blocklist",
                expected_revision=1,
                force_vision=0,
                attempts=0,
                max_attempts=max_attempts,
                lease_until=None,
                last_error="",
                actor_email=actor["email"] if actor else None,
                actor_role=actor["role"] if actor else None,
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(job)
            session.flush()
            return self.detail(session, row), True, job.id

    def enqueue_existing_job(
        self,
        owner,
        image_id,
        revision,
        job_type,
        force_vision=False,
        max_attempts=2,
        actor=None,
    ):
        """Tạo job chạy nền cho ảnh đã tồn tại (reanalyze / escalate_vision / retry)."""
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, image_id)
            if revision is not None:
                self.check_revision(row, revision)
            active_job = session.scalar(
                select(AnalysisJob).where(
                    AnalysisJob.image_id == image_id,
                    AnalysisJob.status.in_(["queued", "running"]),
                )
            )
            if active_job is not None:
                raise AppError(
                    "job_in_progress",
                    "Ảnh này đang có tác vụ phân tích chạy nền. Vui lòng đợi hoàn tất.",
                    409,
                )
            ts = now()
            row.processing_state = "queued"
            row.processing_stage = (
                "stage2_vision" if job_type == "escalate_vision" else "stage0_blocklist"
            )
            row.processing_error = ""
            row.updated_at = ts
            job = AnalysisJob(
                id=uuid.uuid4().hex,
                image_id=row.id,
                owner_id=owner,
                job_type=job_type,
                status="queued",
                stage=row.processing_stage,
                expected_revision=row.revision,
                force_vision=1 if force_vision else 0,
                attempts=0,
                max_attempts=max_attempts,
                lease_until=None,
                last_error="",
                actor_email=actor["email"] if actor else None,
                actor_role=actor["role"] if actor else None,
                created_at=ts,
                updated_at=ts,
            )
            session.add(job)
            session.flush()
            return self.detail(session, row), job.id

    def recover_stale_jobs(self, now_iso: str = None) -> int:
        """Thu hồi job đang running bị quá hạn lease (do crash/restart server)."""
        cutoff = now_iso or now()
        recovered = 0
        with write_transaction(self.session_factory) as session:
            stale = session.scalars(
                select(AnalysisJob).where(
                    AnalysisJob.status == "running",
                    AnalysisJob.lease_until.is_not(None),
                    AnalysisJob.lease_until <= cutoff,
                )
            ).all()
            for job in stale:
                row = session.get(ImageRecord, job.image_id)
                if job.attempts < job.max_attempts:
                    job.status = "queued"
                    job.stage = "stage0_blocklist"
                    job.lease_until = None
                    job.last_error = "Tự động xếp hàng lại sau khi server khởi động lại."
                    job.updated_at = cutoff
                    if row is not None:
                        row.processing_state = "queued"
                        row.processing_stage = "stage0_blocklist"
                        row.processing_error = ""
                        row.updated_at = cutoff
                else:
                    job.status = "failed"
                    job.lease_until = None
                    job.last_error = "Quá số lần thử lại sau khi tiến trình bị gián đoạn."
                    job.updated_at = cutoff
                    if row is not None:
                        row.processing_state = "failed"
                        row.processing_stage = ""
                        row.processing_error = job.last_error
                        row.updated_at = cutoff
                recovered += 1
        return recovered

    def claim_next_job(self, lease_seconds: int = 90, job_id: str = None):
        """Nhận 1 job queued theo thứ tự FIFO và cấp lease trong transaction ngắn."""
        with write_transaction(self.session_factory) as session:
            query = select(AnalysisJob).where(AnalysisJob.status == "queued")
            if job_id is not None:
                query = query.where(AnalysisJob.id == job_id)
            else:
                query = query.order_by(AnalysisJob.created_at.asc()).limit(1)
            job = session.scalar(query)
            if job is None:
                return None
            row = session.get(ImageRecord, job.image_id)
            if row is None:
                job.status = "done"
                job.updated_at = now()
                return None
            ts = now()
            job.status = "running"
            job.attempts += 1
            job.stage = "stage2_vision" if job.job_type == "escalate_vision" else "stage1_triage"
            job.lease_until = future_iso(lease_seconds)
            job.updated_at = ts
            row.processing_state = "running"
            row.processing_stage = job.stage
            row.processing_error = ""
            row.updated_at = ts
            latest_record = self.latest(session, row.id)
            return {
                "id": job.id,
                "image_id": job.image_id,
                "owner_id": job.owner_id,
                "job_type": job.job_type,
                "expected_revision": job.expected_revision,
                "force_vision": bool(job.force_vision),
                "attempts": job.attempts,
                "max_attempts": job.max_attempts,
                "actor_email": job.actor_email,
                "actor_role": job.actor_role,
                "content": row.content,
                "latest_analysis_json": latest_record.payload_json if latest_record else None,
            }

    def update_job_stage(self, job_id: str, image_id: str, stage: str):
        with write_transaction(self.session_factory) as session:
            ts = now()
            job = session.get(AnalysisJob, job_id)
            if job is not None and job.status == "running":
                job.stage = stage
                job.updated_at = ts
            row = session.get(ImageRecord, image_id)
            if row is not None and row.processing_state == "running":
                row.processing_stage = stage
                row.updated_at = ts

    def complete_job(
        self,
        job_id: str,
        owner: str,
        image_id: str,
        job_type: str,
        expected_revision,
        analysis: Analysis,
        auto_approve: bool = False,
        actor_email=None,
        actor_role=None,
    ):
        """Ghi kết quả cuối của worker vào DB, tôn trọng optimistic locking nếu có xung đột."""
        with write_transaction(self.session_factory) as session:
            job = session.get(AnalysisJob, job_id)
            row = session.scalar(
                select(ImageRecord).where(ImageRecord.id == image_id, ImageRecord.owner_id == owner)
            )
            ts = now()
            if row is None:
                if job is not None:
                    job.status = "done"
                    job.lease_until = None
                    job.updated_at = ts
                return None

            if (
                job_type == "reanalyze"
                and expected_revision is not None
                and row.revision != expected_revision
            ):
                if job is not None:
                    job.status = "failed"
                    job.lease_until = None
                    job.last_error = "Ảnh đã thay đổi trong lúc phân tích lại; không ghi đè."
                    job.updated_at = ts
                row.processing_state = "done"
                row.processing_stage = ""
                row.processing_error = ""
                row.updated_at = ts
                raise AppError(
                    "revision_conflict",
                    "Ảnh đã có thay đổi ở cửa sổ khác. Tải bản mới trước khi lưu.",
                    409,
                )

            serialized = analysis.model_dump_json()
            row.perceptual_hash = analysis.perceptual_hash or row.perceptual_hash
            row.risk_score = analysis.risk_score
            row.priority = analysis.priority
            row.processing_state = "done"
            row.processing_stage = ""
            row.processing_error = ""
            row.updated_at = ts

            if job_type == "initial":
                latest_rec = self.latest(session, row.id)
                if latest_rec is not None:
                    latest_rec.payload_json = serialized
                    latest_rec.created_at = ts
                    analysis_id = latest_rec.id
                else:
                    new_rec = AnalysisRecord(
                        image_id=row.id, payload_json=serialized, created_at=ts
                    )
                    session.add(new_rec)
                    session.flush()
                    analysis_id = new_rec.id
                queued_event = session.scalar(
                    select(ReviewEvent)
                    .where(ReviewEvent.image_id == row.id, ReviewEvent.action == "queued")
                    .order_by(ReviewEvent.id.desc())
                    .limit(1)
                )
                if queued_event is not None:
                    queued_event.action = "analyzed"
                    queued_event.analysis_id = analysis_id
                    queued_event.created_at = ts
                else:
                    session.add(
                        ReviewEvent(
                            image_id=row.id,
                            analysis_id=analysis_id,
                            revision=row.revision,
                            action="analyzed",
                            changes_json="{}",
                            actor_email=actor_email,
                            actor_role=actor_role,
                            created_at=ts,
                        )
                    )
                if auto_approve and row.status == "pending" and analysis.routing_lane == "green":
                    before = {"status": row.status, "reason": row.reason, "category": row.category}
                    vision_cat = (
                        analysis.vision.business_category
                        if analysis.vision and analysis.vision.status == "ready"
                        else None
                    )
                    row.status = "approved"
                    row.category = row.category or vision_cat or ""
                    row.reason = (
                        "Tự động duyệt theo Làn Xanh (Policy auto_approve_low_risk): "
                        "an toàn rõ ràng, không lỗi chất lượng, không mã QR hoặc trùng lặp."
                    )
                    row.reviewed_by = "system-policy@may.vn"
                    row.reviewed_at = ts
                    row.revision += 1
                    after = {"status": row.status, "reason": row.reason, "category": row.category}
                    session.add(
                        ReviewEvent(
                            image_id=row.id,
                            analysis_id=analysis_id,
                            revision=row.revision,
                            action="auto_approved",
                            changes_json=json.dumps(
                                {"before": before, "after": after}, ensure_ascii=False
                            ),
                            actor_email="system-policy@may.vn",
                            actor_role="system_policy",
                            created_at=ts,
                        )
                    )
            elif job_type == "reanalyze":
                before = {"status": row.status, "reason": row.reason}
                row.revision += 1
                row.status, row.reason = "pending", ""
                row.reviewed_by = None
                row.reviewed_at = None
                new_rec = AnalysisRecord(image_id=row.id, payload_json=serialized, created_at=ts)
                session.add(new_rec)
                session.flush()
                session.add(
                    ReviewEvent(
                        image_id=row.id,
                        analysis_id=new_rec.id,
                        revision=row.revision,
                        action="reanalyzed",
                        changes_json=json.dumps(
                            {"before": before, "after": {"status": "pending", "reason": ""}},
                            ensure_ascii=False,
                        ),
                        actor_email=actor_email,
                        actor_role=actor_role,
                        created_at=ts,
                    )
                )
            elif job_type == "escalate_vision":
                row.revision += 1
                new_rec = AnalysisRecord(image_id=row.id, payload_json=serialized, created_at=ts)
                session.add(new_rec)
                session.flush()
                session.add(
                    ReviewEvent(
                        image_id=row.id,
                        analysis_id=new_rec.id,
                        revision=row.revision,
                        action="vision_escalated",
                        changes_json="{}",
                        actor_email=actor_email,
                        actor_role=actor_role,
                        created_at=ts,
                    )
                )
            else:
                new_rec = AnalysisRecord(image_id=row.id, payload_json=serialized, created_at=ts)
                session.add(new_rec)
                session.flush()
                session.add(
                    ReviewEvent(
                        image_id=row.id,
                        analysis_id=new_rec.id,
                        revision=row.revision,
                        action="analyzed",
                        changes_json="{}",
                        actor_email=actor_email,
                        actor_role=actor_role,
                        created_at=ts,
                    )
                )

            if job is not None:
                job.status = "done"
                job.stage = "done"
                job.lease_until = None
                job.last_error = ""
                job.updated_at = ts
            session.flush()
            return self.detail(session, row)

    def fail_job(self, job_id: str, image_id: str, error_message: str):
        with write_transaction(self.session_factory) as session:
            ts = now()
            job = session.get(AnalysisJob, job_id)
            row = session.get(ImageRecord, image_id)
            if job is None:
                return
            if job.attempts < job.max_attempts:
                job.status = "queued"
                job.stage = "stage0_blocklist"
                job.lease_until = None
                job.last_error = error_message[:500]
                job.updated_at = ts
                if row is not None:
                    row.processing_state = "queued"
                    row.processing_stage = "stage0_blocklist"
                    row.processing_error = error_message[:500]
                    row.updated_at = ts
            else:
                job.status = "failed"
                job.stage = ""
                job.lease_until = None
                job.last_error = error_message[:500]
                job.updated_at = ts
                if row is not None:
                    row.processing_state = "failed"
                    row.processing_stage = ""
                    row.processing_error = error_message[:500]
                    row.updated_at = ts

    def queue_stats(self, owner: str) -> dict:
        with self.session_factory() as session:
            queued = (
                session.scalar(
                    select(func.count())
                    .select_from(AnalysisJob)
                    .where(AnalysisJob.owner_id == owner, AnalysisJob.status == "queued")
                )
                or 0
            )
            running = (
                session.scalar(
                    select(func.count())
                    .select_from(AnalysisJob)
                    .where(AnalysisJob.owner_id == owner, AnalysisJob.status == "running")
                )
                or 0
            )
            failed = (
                session.scalar(
                    select(func.count())
                    .select_from(ImageRecord)
                    .where(ImageRecord.owner_id == owner, ImageRecord.processing_state == "failed")
                )
                or 0
            )
            rows = session.scalars(select(ImageRecord).where(ImageRecord.owner_id == owner)).all()
            vlm_saved = 0
            vlm_called = 0
            auto_approved = 0
            for row in rows:
                if row.reviewed_by == "system-policy@may.vn":
                    auto_approved += 1
                latest = self.latest(session, row.id)
                if latest is None:
                    continue
                try:
                    parsed = Analysis.model_validate_json(latest.payload_json)
                    if parsed.vision.status == "skipped":
                        vlm_saved += 1
                    elif parsed.vision.status == "ready":
                        vlm_called += 1
                except Exception:
                    continue
        return {
            "queued": int(queued),
            "running": int(running),
            "failed": int(failed),
            "vlm_saved_count": vlm_saved,
            "vlm_called_count": vlm_called,
            "auto_approved_count": auto_approved,
        }

    def check_revision(self, row, revision):
        if row.revision != revision:
            raise AppError(
                "revision_conflict",
                "Ảnh đã có thay đổi ở cửa sổ khác. Tải bản mới trước khi lưu.",
                409,
            )
        if row.revision >= 100:
            raise AppError("revision_limit", "Đạt giới hạn 100 thay đổi cho một ảnh local.", 409)

    def review(self, owner, image_id, request, actor=None):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, image_id)
            self.check_revision(row, request.revision)
            before = {"status": row.status, "reason": row.reason, "category": row.category}
            updated_at = now()
            row.status, row.reason, row.category = (
                request.decision,
                request.reason.strip(),
                request.category.strip(),
            )
            row.revision += 1
            row.updated_at = updated_at
            row.reviewed_by = actor["email"] if actor else None
            row.reviewed_at = updated_at if request.decision in {"approved", "rejected"} else None
            after = {"status": row.status, "reason": row.reason, "category": row.category}
            session.add(
                ReviewEvent(
                    image_id=row.id,
                    analysis_id=self.latest(session, row.id).id,
                    revision=row.revision,
                    action="reviewed",
                    changes_json=json.dumps({"before": before, "after": after}, ensure_ascii=False),
                    actor_email=actor["email"] if actor else None,
                    actor_role=actor["role"] if actor else None,
                    created_at=updated_at,
                )
            )
            session.flush()
            return self.detail(session, row)

    def replace_analysis(self, owner, image_id, revision, analysis, actor=None):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, image_id)
            self.check_revision(row, revision)
            before = {"status": row.status, "reason": row.reason}
            updated_at = now()
            row.revision += 1
            row.status, row.reason, row.updated_at = "pending", "", updated_at
            row.perceptual_hash = analysis.perceptual_hash or row.perceptual_hash
            row.risk_score = analysis.risk_score
            row.priority = analysis.priority
            row.processing_state = "done"
            row.processing_stage = ""
            row.processing_error = ""
            row.reviewed_by = None
            row.reviewed_at = None
            result = AnalysisRecord(
                image_id=row.id, payload_json=analysis.model_dump_json(), created_at=updated_at
            )
            session.add(result)
            session.flush()
            session.add(
                ReviewEvent(
                    image_id=row.id,
                    analysis_id=result.id,
                    revision=row.revision,
                    action="reanalyzed",
                    changes_json=json.dumps(
                        {"before": before, "after": {"status": "pending", "reason": ""}},
                        ensure_ascii=False,
                    ),
                    actor_email=actor["email"] if actor else None,
                    actor_role=actor["role"] if actor else None,
                    created_at=updated_at,
                )
            )
            session.flush()
            return self.detail(session, row)

    def delete(self, owner, image_id, revision, actor=None):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, image_id)
            if actor and actor["role"] == "uploader" and row.status != "pending":
                raise AppError(
                    "forbidden",
                    "Vai trò tải ảnh (uploader) không được xóa ảnh đã kiểm duyệt.",
                    403,
                )
            if row.revision != revision:
                raise AppError(
                    "revision_conflict", "Ảnh đã có bản mới; tải lại trước khi xóa.", 409
                )
            session.delete(row)
