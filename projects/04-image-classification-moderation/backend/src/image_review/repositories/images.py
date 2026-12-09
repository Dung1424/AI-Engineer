import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from image_review.database import write_transaction
from image_review.domain.errors import AppError
from image_review.domain.schemas import Analysis, ImageDetail, ImageSummary
from image_review.repositories.models import AnalysisRecord, ImageRecord, ReviewEvent


def now():
    return datetime.now(timezone.utc).isoformat()


class ImageRepository:
    def __init__(self, session_factory, max_images):
        self.session_factory, self.max_images = session_factory, max_images

    def row(self, session, owner, image_id):
        row = session.scalar(
            select(ImageRecord).where(ImageRecord.id == image_id, ImageRecord.owner_id == owner)
        )
        if row is None:
            raise AppError("not_found", "Không tìm thấy ảnh trong phiên này.", 404)
        return row

    def latest(self, session, image_id):
        return session.scalar(
            select(AnalysisRecord)
            .where(AnalysisRecord.image_id == image_id)
            .order_by(AnalysisRecord.id.desc())
            .limit(1)
        )

    def summary(self, row, analysis):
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
            top_label=analysis.classification.predictions[0].display_label
            if analysis.classification.predictions
            else None,
        )

    def detail(self, session, row):
        analysis = Analysis.model_validate_json(self.latest(session, row.id).payload_json)
        events = session.scalars(
            select(ReviewEvent)
            .where(ReviewEvent.image_id == row.id)
            .order_by(ReviewEvent.revision.desc())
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
                    "created_at": event.created_at,
                    "changes": json.loads(event.changes_json),
                }
                for event in events
            ],
        )

    def list(self, owner):
        with self.session_factory() as session:
            rows = session.scalars(
                select(ImageRecord)
                .where(ImageRecord.owner_id == owner)
                .order_by(ImageRecord.created_at.desc())
            ).all()
            return [
                self.summary(
                    row, Analysis.model_validate_json(self.latest(session, row.id).payload_json)
                )
                for row in rows
            ]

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

    def create(self, owner, fingerprint, name, content, analysis):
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
                raise AppError("library_full", "Kho ảnh local đã đầy; xóa bớt trước khi thêm.", 409)
            row = ImageRecord(
                id=uuid.uuid4().hex,
                owner_id=owner,
                source_hash=fingerprint,
                name=name,
                content=content,
                status="pending",
                revision=1,
                category="",
                reason="",
                created_at=now(),
                updated_at=now(),
            )
            session.add(row)
            session.flush()
            result = AnalysisRecord(
                image_id=row.id, payload_json=analysis.model_dump_json(), created_at=now()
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
                    created_at=now(),
                )
            )
            session.flush()
            return self.detail(session, row), True

    def check_revision(self, row, revision):
        if row.revision != revision:
            raise AppError(
                "revision_conflict",
                "Ảnh đã có thay đổi ở cửa sổ khác. Tải bản mới trước khi lưu.",
                409,
            )
        if row.revision >= 100:
            raise AppError("revision_limit", "Đạt giới hạn 100 thay đổi cho một ảnh local.", 409)

    def review(self, owner, image_id, request):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, image_id)
            self.check_revision(row, request.revision)
            before = {"status": row.status, "reason": row.reason, "category": row.category}
            row.status, row.reason, row.category = (
                request.decision,
                request.reason.strip(),
                request.category.strip(),
            )
            row.revision += 1
            row.updated_at = now()
            after = {"status": row.status, "reason": row.reason, "category": row.category}
            session.add(
                ReviewEvent(
                    image_id=row.id,
                    analysis_id=self.latest(session, row.id).id,
                    revision=row.revision,
                    action="reviewed",
                    changes_json=json.dumps({"before": before, "after": after}, ensure_ascii=False),
                    created_at=now(),
                )
            )
            session.flush()
            return self.detail(session, row)

    def replace_analysis(self, owner, image_id, revision, analysis):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, image_id)
            self.check_revision(row, revision)
            before = {"status": row.status, "reason": row.reason}
            row.revision += 1
            row.status, row.reason, row.updated_at = "pending", "", now()
            result = AnalysisRecord(
                image_id=row.id, payload_json=analysis.model_dump_json(), created_at=now()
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
                    created_at=now(),
                )
            )
            session.flush()
            return self.detail(session, row)

    def delete(self, owner, image_id, revision):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, image_id)
            if row.revision != revision:
                raise AppError(
                    "revision_conflict", "Ảnh đã có bản mới; tải lại trước khi xóa.", 409
                )
            session.delete(row)
