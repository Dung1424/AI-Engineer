import hashlib
import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from call_notes.database import write_transaction
from call_notes.domain.errors import AppError
from call_notes.domain.rubrics import default_rubric
from call_notes.repositories.models import (
    CallRecord,
    Job,
    QARubric,
    Report,
    ReviewEvent,
    Transcript,
)

ACTIVE = ("queued", "running")


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    return json.dumps(value, ensure_ascii=False)


def _effective_qa_score(report):
    if report is None:
        return None
    return report.final_qa_score if report.final_qa_score is not None else report.qa_score


def call_data(row, latest_report=None):
    base = {
        key: getattr(row, key)
        for key in (
            "id",
            "title",
            "agent_name",
            "duration_ms",
            "revision",
            "current_version",
            "created_at",
        )
    }
    if latest_report is not None:
        base.update(
            {
                "review_status": latest_report.review_status,
                "qa_score": _effective_qa_score(latest_report),
                "ai_qa_score": latest_report.qa_score,
                "final_qa_score": latest_report.final_qa_score,
                "sentiment_label": latest_report.sentiment_label or None,
                "sentiment_score": latest_report.sentiment_score,
                "escalation_risk": latest_report.escalation_risk or None,
                "report_provider": latest_report.provider,
            }
        )
    else:
        base.update(
            {
                "review_status": None,
                "qa_score": None,
                "ai_qa_score": None,
                "final_qa_score": None,
                "sentiment_label": None,
                "sentiment_score": None,
                "escalation_risk": None,
                "report_provider": None,
            }
        )
    return base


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
                "qa_score",
                "final_qa_score",
                "sentiment_label",
                "sentiment_score",
                "escalation_risk",
                "created_at",
            )
        },
        "content": json.loads(row.content),
    }


def review_event_data(row):
    return {
        key: getattr(row, key)
        for key in (
            "id",
            "report_id",
            "actor_email",
            "actor_role",
            "status",
            "note",
            "final_qa_score",
            "created_at",
        )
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

    @staticmethod
    def _latest_reports_by_call(session, rows):
        if not rows:
            return {}
        call_ids = [row.id for row in rows]
        version_by_call = {row.id: row.current_version for row in rows}
        reports = session.scalars(
            select(Report)
            .where(Report.call_id.in_(call_ids))
            .order_by(Report.created_at.desc(), Report.id)
        ).all()
        latest = {}
        for report in reports:
            if report.call_id not in latest and report.transcript_version == version_by_call.get(
                report.call_id
            ):
                latest[report.call_id] = report
        return latest

    @staticmethod
    def _rubric_from_session(session, owner):
        row = session.get(QARubric, owner)
        if row is None:
            return default_rubric()
        return {
            "name": row.name,
            "criteria": json.loads(row.criteria_json),
            "fatal_rules": json.loads(row.fatal_rules_json),
            "updated_at": row.updated_at,
        }

    def get_rubric(self, owner):
        with self.session_factory() as session:
            return self._rubric_from_session(session, owner)

    def save_rubric(self, owner, data):
        criteria_payload = [c.model_dump() for c in data.criteria]
        fatal_payload = [r.model_dump() for r in data.fatal_rules]
        timestamp = now()
        with write_transaction(self.session_factory) as session:
            row = session.get(QARubric, owner)
            if row is None:
                row = QARubric(
                    owner_id=owner,
                    name=data.name,
                    criteria_json=encode(criteria_payload),
                    fatal_rules_json=encode(fatal_payload),
                    updated_at=timestamp,
                )
                session.add(row)
            else:
                row.name = data.name
                row.criteria_json = encode(criteria_payload)
                row.fatal_rules_json = encode(fatal_payload)
                row.updated_at = timestamp
        return {
            "name": data.name,
            "criteria": criteria_payload,
            "fatal_rules": fatal_payload,
            "updated_at": timestamp,
        }

    def list(self, owner):
        with self.session_factory() as session:
            rows = session.scalars(
                select(CallRecord)
                .where(CallRecord.owner_id == owner)
                .order_by(CallRecord.created_at.desc(), CallRecord.id)
            ).all()
            latest = self._latest_reports_by_call(session, rows)
            return [call_data(row, latest.get(row.id)) for row in rows]

    def qa_summary(self, owner):
        items = self.list(owner)
        scores = [item["qa_score"] for item in items if item["qa_score"] is not None]
        return {
            "total_calls": len(items),
            "analyzed_calls": sum(1 for item in items if item["report_provider"] is not None),
            "avg_qa_score": round(sum(scores) / len(scores), 1) if scores else None,
            "high_risk_calls": sum(1 for item in items if item["escalation_risk"] == "high"),
            "negative_sentiment_calls": sum(
                1 for item in items if item["sentiment_label"] in {"negative", "frustrated"}
            ),
            "low_qa_calls": sum(
                1 for item in items if item["qa_score"] is not None and item["qa_score"] < 70
            ),
            "pending_review_calls": sum(
                1 for item in items if item["review_status"] in {"draft", "needs_revision"}
            ),
            "reviewed_calls": sum(1 for item in items if item["review_status"] == "reviewed"),
        }

    def export_rows(self, owner):
        with self.session_factory() as session:
            rows = session.scalars(
                select(CallRecord)
                .where(CallRecord.owner_id == owner)
                .order_by(CallRecord.created_at.desc(), CallRecord.id)
            ).all()
            latest = self._latest_reports_by_call(session, rows)
            result = []
            for row in rows:
                report = latest.get(row.id)
                content = json.loads(report.content) if report else {}
                result.append(
                    {
                        "call_id": row.id,
                        "title": row.title,
                        "agent_name": row.agent_name,
                        "duration_s": round(row.duration_ms / 1000, 1),
                        "created_at": row.created_at,
                        "provider": report.provider if report else "",
                        "review_status": report.review_status if report else "",
                        "ai_qa_score": report.qa_score if report else "",
                        "final_qa_score": (
                            report.final_qa_score
                            if (report and report.final_qa_score is not None)
                            else ""
                        ),
                        "effective_qa_score": (
                            _effective_qa_score(report)
                            if _effective_qa_score(report) is not None
                            else ""
                        ),
                        "sentiment_label": report.sentiment_label if report else "",
                        "sentiment_score": (
                            report.sentiment_score
                            if (report and report.sentiment_score is not None)
                            else ""
                        ),
                        "escalation_risk": report.escalation_risk if report else "",
                        "summary": content.get("summary", ""),
                        "action_count": len(content.get("actions", [])),
                        "review_note": report.review_note if report else "",
                    }
                )
            return result

    def add(self, owner, title, audio, duration, reference=None, agent_name=""):
        digest = hashlib.sha256(audio).hexdigest()
        clean_agent = (agent_name or "").strip()[:80]
        with write_transaction(self.session_factory) as session:
            duplicate = session.scalar(
                select(CallRecord).where(
                    CallRecord.owner_id == owner, CallRecord.audio_hash == digest
                )
            )
            if duplicate:
                latest = self._latest_reports_by_call(session, [duplicate]).get(duplicate.id)
                return {"call": call_data(duplicate, latest), "duplicate": True}
            count = session.scalar(
                select(func.count()).select_from(CallRecord).where(CallRecord.owner_id == owner)
            )
            if count >= 50:
                raise AppError("call_limit", "Workspace local nhận tối đa 50 bản ghi.", 409)
            row = CallRecord(
                id=uuid.uuid4().hex,
                owner_id=owner,
                title=title,
                agent_name=clean_agent,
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
            events = session.scalars(
                select(ReviewEvent)
                .where(ReviewEvent.call_id == row.id)
                .order_by(ReviewEvent.created_at.desc(), ReviewEvent.id)
            ).all()
            current = next(
                (item for item in transcripts if item.version == row.current_version), None
            )
            current_reports = [
                item for item in reports if item.transcript_version == row.current_version
            ]
            latest_report = current_reports[0] if current_reports else None
            return {
                **call_data(row, latest_report),
                "transcript": transcript_data(current),
                "report": report_data(latest_report) if latest_report else None,
                "versions": [
                    {"version": item.version, "source": item.source, "created_at": item.created_at}
                    for item in transcripts
                ],
                "reports": [
                    {key: value for key, value in report_data(item).items() if key != "content"}
                    for item in reports
                ],
                "jobs": [job_data(item) for item in jobs],
                "review_events": [review_event_data(item) for item in events],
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
                "call": call_data(row, report),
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
                "rubric": self._rubric_from_session(session, row.owner_id),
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
                self.append_transcript(session, row, result, job.provider)
            else:
                content = result["content"]
                scorecard = content.get("agent_scorecard") or {}
                sentiment = content.get("customer_sentiment") or {}
                session.add(
                    Report(
                        id=uuid.uuid4().hex,
                        call_id=row.id,
                        transcript_version=job.transcript_version,
                        provider=job.provider,
                        engine=result["engine"],
                        fingerprint=result["fingerprint"],
                        content=encode(content),
                        review_status="draft",
                        review_note="",
                        qa_score=scorecard.get("total_score"),
                        final_qa_score=None,
                        sentiment_label=sentiment.get("label") or "",
                        sentiment_score=sentiment.get("score"),
                        escalation_risk=sentiment.get("escalation_risk") or "",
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

    def review(self, owner, call_id, report_id, data, actor=None):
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
            report.review_status = data.status
            report.review_note = data.note
            if data.final_qa_score is not None:
                report.final_qa_score = data.final_qa_score
            session.add(
                ReviewEvent(
                    call_id=call_id,
                    report_id=report_id,
                    actor_email=actor["email"] if actor else "local@may.vn",
                    actor_role=actor["role"] if actor else "reviewer",
                    status=data.status,
                    note=data.note,
                    final_qa_score=data.final_qa_score,
                    created_at=now(),
                )
            )
            row.revision += 1

    def remove(self, owner, call_id, revision):
        with write_transaction(self.session_factory) as session:
            row = self.require_call(session, owner, call_id)
            self.require_editable(session, row, revision)
            session.delete(row)
