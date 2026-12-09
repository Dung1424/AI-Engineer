import hashlib
import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from call_notes.database import write_transaction
from call_notes.domain.errors import AppError
from call_notes.repositories.models import CallRecord, Job, Report, Transcript

ACTIVE = ("queued", "running")


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    return json.dumps(value, ensure_ascii=False)


def call_data(row):
    return {
        key: getattr(row, key)
        for key in ("id", "title", "duration_ms", "revision", "current_version", "created_at")
    }


def transcript_data(row):
    if row is None:
        return None
    return {
        **{
            key: getattr(row, key)
            for key in ("version", "source", "engine", "fingerprint", "language", "created_at")
        },
        "segments": json.loads(row.segments),
        "warnings": json.loads(row.warnings),
    }


def report_data(row):
    return {
        **{
            key: getattr(row, key)
            for key in (
                "id",
                "transcript_version",
                "provider",
                "engine",
                "fingerprint",
                "review_status",
                "review_note",
                "created_at",
            )
        },
        "content": json.loads(row.content),
    }


def job_data(row):
    return {
        key: getattr(row, key)
        for key in (
            "id",
            "kind",
            "provider",
            "language",
            "status",
            "error_code",
            "error_message",
            "duration_ms",
            "created_at",
            "finished_at",
        )
    }


class CallRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    @staticmethod
    def require_call(session, owner, call_id):
        row = session.scalar(
            select(CallRecord).where(CallRecord.id == call_id, CallRecord.owner_id == owner)
        )
        if row is None:
            raise AppError("not_found", "Không có bản ghi trong phiên này.", 404)
        return row

    @staticmethod
    def require_editable(session, row, revision):
        if row.revision != revision:
            raise AppError(
                "revision_conflict", "Bản ghi đã đổi. Tải bản mới trước khi thao tác.", 409
            )
        if session.scalar(select(Job.id).where(Job.call_id == row.id, Job.status.in_(ACTIVE))):
            raise AppError(
                "job_active", "Bản ghi đang có tác vụ. Đợi hoàn tất rồi thao tác tiếp.", 409
            )

    def list(self, owner):
        with self.session_factory() as session:
            rows = session.scalars(
                select(CallRecord)
                .where(CallRecord.owner_id == owner)
                .order_by(CallRecord.created_at.desc(), CallRecord.id)
            ).all()
            return [call_data(row) for row in rows]

    def add(self, owner, title, audio, duration, reference=None):
        digest = hashlib.sha256(audio).hexdigest()
        with write_transaction(self.session_factory) as session:
            duplicate = session.scalar(
                select(CallRecord).where(
                    CallRecord.owner_id == owner, CallRecord.audio_hash == digest
                )
            )
            if duplicate:
                return {"call": call_data(duplicate), "duplicate": True}
            count = session.scalar(
                select(func.count()).select_from(CallRecord).where(CallRecord.owner_id == owner)
            )
            if count >= 20:
                raise AppError("call_limit", "Phiên local nhận tối đa 20 bản ghi.", 409)
            row = CallRecord(
                id=uuid.uuid4().hex,
                owner_id=owner,
                title=title,
                audio=audio,
                audio_hash=digest,
                duration_ms=round(duration * 1000),
                revision=0,
                current_version=0,
                created_at=now(),
            )
            session.add(row)
            session.flush()
            if reference:
                self.append_transcript(session, row, reference, "reference")
            return {"call": call_data(row), "duplicate": False}

    @staticmethod
    def append_transcript(session, row, result, source):
        row.current_version += 1
        row.revision += 1
        session.add(
            Transcript(
                call_id=row.id,
                version=row.current_version,
                source=source,
                engine=result["engine"],
                fingerprint=result["fingerprint"],
                language=result["language"],
                segments=encode(result["segments"]),
                warnings=encode(result["warnings"]),
                created_at=now(),
            )
        )

    def detail(self, owner, call_id):
        with write_transaction(self.session_factory) as session:
            row = self.require_call(session, owner, call_id)
            transcripts = session.scalars(
                select(Transcript)
                .where(Transcript.call_id == row.id)
                .order_by(Transcript.version.desc())
            ).all()
            reports = session.scalars(
                select(Report)
                .where(Report.call_id == row.id)
                .order_by(Report.created_at.desc(), Report.id)
            ).all()
            jobs = session.scalars(
                select(Job).where(Job.call_id == row.id).order_by(Job.created_at.desc())
            ).all()
            current = next(
                (item for item in transcripts if item.version == row.current_version), None
            )
            current_reports = [
                item for item in reports if item.transcript_version == row.current_version
            ]
            return {
                **call_data(row),
                "transcript": transcript_data(current),
                "report": report_data(current_reports[0]) if current_reports else None,
                "versions": [
                    {"version": item.version, "source": item.source, "created_at": item.created_at}
                    for item in transcripts
                ],
                "reports": [
                    {key: value for key, value in report_data(item).items() if key != "content"}
                    for item in reports
                ],
                "jobs": [job_data(item) for item in jobs],
            }

    def audio(self, owner, call_id):
        with self.session_factory() as session:
            return self.require_call(session, owner, call_id).audio

    def snapshot(self, owner, call_id, version=None, report_id=None):
        with write_transaction(self.session_factory) as session:
            row = self.require_call(session, owner, call_id)
            report = None
            if report_id:
                report = session.scalar(
                    select(Report).where(Report.id == report_id, Report.call_id == call_id)
                )
                if not report:
                    raise AppError("not_found", "Không tìm thấy bản tóm tắt của bản ghi này.", 404)
                version = report.transcript_version
            version = version if version is not None else row.current_version
            transcript = session.scalar(
                select(Transcript).where(
                    Transcript.call_id == call_id, Transcript.version == version
                )
            )
            if not transcript:
                raise AppError("transcript_missing", "Chưa có phiên bản bản chép này.", 404)
            return {
                "call": call_data(row),
                "transcript": transcript_data(transcript),
                "report": report_data(report) if report else None,
            }

    def edit(self, owner, call_id, revision, segments):
        with write_transaction(self.session_factory) as session:
            row = self.require_call(session, owner, call_id)
            self.require_editable(session, row, revision)
            prior = session.scalar(
                select(Transcript).where(
                    Transcript.call_id == call_id, Transcript.version == row.current_version
                )
            )
            if not prior:
                raise AppError("transcript_missing", "Cần có bản chép trước khi hiệu chỉnh.", 422)
            result = {
                "segments": segments,
                "language": prior.language,
                "engine": "manual-edit",
                "fingerprint": "manual-v1",
                "warnings": [
                    "Người dùng hiệu chỉnh câu chữ; mốc thời gian giữ từ bản nguồn, chưa căn chỉnh lại."
                ],
            }
            self.append_transcript(session, row, result, "manual")

    def reserve_job(self, owner, call_id, data):
        payload_hash = hashlib.sha256(
            json.dumps(data.model_dump(exclude={"revision", "request_id"}), sort_keys=True).encode()
        ).hexdigest()
        with write_transaction(self.session_factory) as session:
            row = self.require_call(session, owner, call_id)
            prior = session.scalar(
                select(Job).where(Job.call_id == call_id, Job.request_id == data.request_id)
            )
            if prior:
                if prior.payload_hash != payload_hash:
                    raise AppError(
                        "idempotency_conflict", "Mã yêu cầu đã được dùng cho tác vụ khác.", 409
                    )
                return prior.id, False
            self.require_editable(session, row, data.revision)
            if (
                session.scalar(select(func.count()).select_from(Job).where(Job.status.in_(ACTIVE)))
                >= 8
            ):
                raise AppError(
                    "queue_full", "Hàng đợi local đang đầy. Thử lại khi tác vụ trước hoàn tất.", 429
                )
            if data.kind == "summarize" and not row.current_version:
                raise AppError("transcript_missing", "Cần bản chép trước khi tóm tắt.", 422)
            count = session.scalar(
                select(func.count()).select_from(Job).where(Job.call_id == call_id)
            )
            if count >= 60:
                raise AppError("job_limit", "Bản ghi đạt giới hạn 60 tác vụ local.", 409)
            row.revision += 1
            job = Job(
                id=uuid.uuid4().hex,
                call_id=call_id,
                request_id=data.request_id,
                payload_hash=payload_hash,
                kind=data.kind,
                provider=data.provider,
                language=data.language,
                status="queued",
                base_revision=row.revision,
                transcript_version=row.current_version,
                error_code="",
                error_message="",
                duration_ms=0,
                created_at=now(),
                finished_at="",
            )
            session.add(job)
            return job.id, True

    def existing_job(self, owner, call_id, data):
        payload_hash = hashlib.sha256(
            json.dumps(data.model_dump(exclude={"revision", "request_id"}), sort_keys=True).encode()
        ).hexdigest()
        with self.session_factory() as session:
            self.require_call(session, owner, call_id)
            row = session.scalar(
                select(Job).where(Job.call_id == call_id, Job.request_id == data.request_id)
            )
            if row and row.payload_hash != payload_hash:
                raise AppError("idempotency_conflict", "Mã yêu cầu đã dùng cho tác vụ khác.", 409)
            return row.id if row else None

    def claim_job(self, job_id):
        with write_transaction(self.session_factory) as session:
            job = session.get(Job, job_id)
            if not job or job.status != "queued":
                return None
            row = session.get(CallRecord, job.call_id)
            job.status = "running"
            transcript = session.scalar(
                select(Transcript).where(
                    Transcript.call_id == row.id, Transcript.version == job.transcript_version
                )
            )
            return {
                **job_data(job),
                "call_id": row.id,
                "owner": row.owner_id,
                "audio": row.audio,
                "duration": row.duration_ms / 1000,
                "transcript": transcript_data(transcript),
            }

    def complete_job(self, job_id, result, duration_ms):
        with write_transaction(self.session_factory) as session:
            job = session.get(Job, job_id)
            if not job or job.status != "running":
                raise AppError("job_interrupted", "Tác vụ không còn ở trạng thái đang xử lý.", 409)
            row = session.get(CallRecord, job.call_id)
            if row.revision != job.base_revision or row.current_version != job.transcript_version:
                raise AppError(
                    "revision_conflict",
                    "Nguồn đã thay đổi trong lúc xử lý; không ghi kết quả cũ.",
                    409,
                )
            if job.kind == "transcribe":
                self.append_transcript(session, row, result, "whisper")
            else:
                session.add(
                    Report(
                        id=uuid.uuid4().hex,
                        call_id=row.id,
                        transcript_version=job.transcript_version,
                        provider=job.provider,
                        engine=result["engine"],
                        fingerprint=result["fingerprint"],
                        content=encode(result["content"]),
                        review_status="draft",
                        review_note="",
                        created_at=now(),
                    )
                )
                row.revision += 1
            job.status, job.finished_at, job.duration_ms = "succeeded", now(), duration_ms

    def fail_job(self, job_id, code, message, duration_ms=0):
        with write_transaction(self.session_factory) as session:
            job = session.get(Job, job_id)
            if job and job.status in ACTIVE:
                job.status = "interrupted" if code == "job_interrupted" else "failed"
                job.error_code, job.error_message = code, message
                job.finished_at, job.duration_ms = now(), duration_ms

    def interrupt_pending(self):
        with write_transaction(self.session_factory) as session:
            for job in session.scalars(select(Job).where(Job.status.in_(ACTIVE))):
                job.status, job.error_code = "interrupted", "server_restarted"
                job.error_message = (
                    "Phiên server trước đã dừng; kết quả cũ vẫn giữ, có thể chạy lại bước này."
                )
                job.finished_at = now()

    def review(self, owner, call_id, report_id, data):
        with write_transaction(self.session_factory) as session:
            row = self.require_call(session, owner, call_id)
            self.require_editable(session, row, data.revision)
            report = session.scalar(
                select(Report).where(Report.id == report_id, Report.call_id == call_id)
            )
            if not report:
                raise AppError("not_found", "Không có bản tóm tắt này.", 404)
            latest = session.scalar(
                select(Report.id)
                .where(Report.call_id == call_id, Report.transcript_version == row.current_version)
                .order_by(Report.created_at.desc(), Report.id)
            )
            if report.transcript_version != row.current_version or report.id != latest:
                raise AppError(
                    "stale_report",
                    "Chỉ đối chiếu bản tóm tắt mới nhất của bản chép hiện hành.",
                    409,
                )
            report.review_status, report.review_note = data.status, data.note
            row.revision += 1

    def remove(self, owner, call_id, revision):
        with write_transaction(self.session_factory) as session:
            row = self.require_call(session, owner, call_id)
            self.require_editable(session, row, revision)
            session.delete(row)
