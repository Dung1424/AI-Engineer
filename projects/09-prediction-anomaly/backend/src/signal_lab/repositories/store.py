"""Mọi thao tác từ API đều kiểm owner; model không chạy trong transaction."""

import hashlib
import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from signal_lab.database import write_transaction
from signal_lab.domain.errors import AppError
from signal_lab.repositories.models import Dataset, Prediction, Review, Run

ACTIVE = ("queued", "running")


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def run_data(row):
    report = json.loads(row.result).get("report") if row.status == "ready" else None
    return {
        **{
            key: getattr(row, key)
            for key in (
                "id",
                "dataset_id",
                "tail_percent",
                "status",
                "artifact_hash",
                "error",
                "created_at",
                "finished_at",
                "duration_ms",
            )
        },
        "report": report,
    }


def dataset_data(row, include_rows=False):
    payload = json.loads(row.payload)
    if not include_rows:
        payload.pop("rows")
    return {**payload, "id": row.id, "created_at": row.created_at}


def prediction_data(row):
    return {
        "id": row.id,
        "run_id": row.run_id,
        "created_at": row.created_at,
        "features": json.loads(row.features),
        "result": json.loads(row.result),
    }


def review_data(row):
    return {
        key: getattr(row, key) for key in ("record", "revision", "status", "note", "updated_at")
    }


class Store:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    @staticmethod
    def require_dataset(session, owner, dataset_id):
        row = session.scalar(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.owner == owner)
        )
        if row is None:
            raise AppError("not_found", "Không có dữ liệu trong phiên này.", 404)
        return row

    @staticmethod
    def require_run(session, owner, run_id, ready=False):
        row = session.scalar(
            select(Run).join(Dataset).where(Run.id == run_id, Dataset.owner == owner)
        )
        if row is None:
            raise AppError("not_found", "Không có lần huấn luyện trong phiên này.", 404)
        if ready and row.status != "ready":
            raise AppError("run_not_ready", "Lần huấn luyện chưa có model sẵn sàng.", 409)
        return row

    def list(self, owner):
        with self.session_factory() as session:
            rows = session.scalars(
                select(Dataset).where(Dataset.owner == owner).order_by(Dataset.created_at.desc())
            ).all()
            return [dataset_data(row) for row in rows]

    def add(self, owner, payload):
        with write_transaction(self.session_factory) as session:
            prior = session.scalar(
                select(Dataset).where(Dataset.owner == owner, Dataset.hash == payload["hash"])
            )
            if prior:
                return {"dataset": dataset_data(prior), "duplicate": True}
            if (
                session.scalar(
                    select(func.count()).select_from(Dataset).where(Dataset.owner == owner)
                )
                >= 8
            ):
                raise AppError("dataset_limit", "Phiên local nhận tối đa 8 bộ dữ liệu.", 409)
            row = Dataset(
                id=uuid.uuid4().hex,
                owner=owner,
                hash=payload["hash"],
                title=payload["title"],
                payload=encode(payload),
                created_at=now(),
            )
            session.add(row)
            return {"dataset": dataset_data(row), "duplicate": False}

    def dataset(self, owner, dataset_id):
        with self.session_factory() as session:
            row = self.require_dataset(session, owner, dataset_id)
            return dataset_data(row, include_rows=True)

    def runs(self, owner, dataset_id):
        with self.session_factory() as session:
            self.require_dataset(session, owner, dataset_id)
            return [
                run_data(row)
                for row in session.scalars(
                    select(Run).where(Run.dataset_id == dataset_id).order_by(Run.created_at.desc())
                )
            ]

    def detail(self, owner, run_id, include_rows=False):
        with write_transaction(self.session_factory) as session:
            row = self.require_run(session, owner, run_id)
            reviews = [
                review_data(item)
                for item in session.scalars(
                    select(Review).where(Review.run_id == run_id).order_by(Review.record)
                )
            ]
            predictions = [
                prediction_data(item)
                for item in session.scalars(
                    select(Prediction)
                    .where(Prediction.run_id == run_id)
                    .order_by(Prediction.created_at.desc())
                )
            ]
            result = {**run_data(row), "reviews": reviews, "predictions": predictions}
            if include_rows:
                result["rows"] = json.loads(row.result).get("rows", [])
            return result

    def prior_run(self, owner, dataset_id, data):
        with self.session_factory() as session:
            self.require_dataset(session, owner, dataset_id)
            row = session.scalar(
                select(Run).where(Run.dataset_id == dataset_id, Run.request_id == data.request_id)
            )
            if row and row.payload_hash != digest({"tail_percent": data.tail_percent}):
                raise AppError("idempotency_conflict", "Mã yêu cầu đã dùng với ngưỡng khác.", 409)
            return row.id if row else None

    def reserve(self, owner, dataset_id, data):
        with write_transaction(self.session_factory) as session:
            self.require_dataset(session, owner, dataset_id)
            prior = session.scalar(
                select(Run).where(Run.dataset_id == dataset_id, Run.request_id == data.request_id)
            )
            payload_hash = digest({"tail_percent": data.tail_percent})
            if prior:
                if prior.payload_hash != payload_hash:
                    raise AppError(
                        "idempotency_conflict", "Mã yêu cầu đã dùng với ngưỡng khác.", 409
                    )
                return prior.id, False
            if session.scalar(
                select(Run.id).where(Run.dataset_id == dataset_id, Run.status.in_(ACTIVE))
            ):
                raise AppError(
                    "training_active", "Dữ liệu đang có tác vụ huấn luyện; đợi hoàn tất.", 409
                )
            if (
                session.scalar(select(func.count()).select_from(Run).where(Run.status.in_(ACTIVE)))
                >= 8
            ):
                raise AppError("queue_full", "Hàng đợi local đã đầy.", 429)
            if (
                session.scalar(
                    select(func.count()).select_from(Run).where(Run.dataset_id == dataset_id)
                )
                >= 5
            ):
                raise AppError("run_limit", "Mỗi bộ dữ liệu tối đa 5 lần huấn luyện local.", 409)
            row = Run(
                id=uuid.uuid4().hex,
                dataset_id=dataset_id,
                request_id=data.request_id,
                payload_hash=payload_hash,
                tail_percent=data.tail_percent,
                status="queued",
                result="{}",
                artifact=b"",
                artifact_hash="",
                error="",
                created_at=now(),
                finished_at="",
                duration_ms=0,
            )
            session.add(row)
            return row.id, True

    def claim(self, run_id):
        with write_transaction(self.session_factory) as session:
            row = session.get(Run, run_id)
            if not row or row.status != "queued":
                return None
            row.status = "running"
            return {
                "id": row.id,
                "tail_percent": row.tail_percent,
                "dataset": dataset_data(session.get(Dataset, row.dataset_id), True),
            }

    def finish(self, run_id, result, artifact, elapsed):
        with write_transaction(self.session_factory) as session:
            row = session.get(Run, run_id)
            if not row or row.status != "running":
                raise AppError(
                    "training_interrupted", "Tác vụ không còn chạy; không ghi kết quả muộn.", 409
                )
            source = session.get(Dataset, row.dataset_id)
            if (
                result["report"]["dataset_hash"] != source.hash
                or result["report"]["tail_percent"] != row.tail_percent
            ):
                raise AppError(
                    "source_mismatch", "Kết quả huấn luyện không khớp nguồn hoặc ngưỡng.", 409
                )
            row.result, row.artifact = encode(result), artifact
            row.artifact_hash = hashlib.sha256(artifact).hexdigest()
            row.status, row.finished_at, row.duration_ms = "ready", now(), elapsed

    def fail(self, run_id, message, interrupted=False):
        with write_transaction(self.session_factory) as session:
            row = session.get(Run, run_id)
            if row and row.status in ACTIVE:
                row.status = "interrupted" if interrupted else "failed"
                row.error, row.finished_at = message, now()

    def interrupt(self):
        with write_transaction(self.session_factory) as session:
            for row in session.scalars(select(Run).where(Run.status.in_(ACTIVE))):
                row.status, row.error, row.finished_at = (
                    "interrupted",
                    "Server đã dừng; có thể huấn luyện lại, các lần đã xong vẫn giữ.",
                    now(),
                )

    def artifact(self, owner, run_id):
        with self.session_factory() as session:
            row = self.require_run(session, owner, run_id, ready=True)
            return row.artifact, row.artifact_hash, json.loads(row.result)["report"]

    def prior_prediction(self, owner, run_id, data):
        with self.session_factory() as session:
            self.require_run(session, owner, run_id, ready=True)
            row = session.scalar(
                select(Prediction).where(
                    Prediction.run_id == run_id, Prediction.request_id == data.request_id
                )
            )
            if row and row.payload_hash != digest(data.features.model_dump()):
                raise AppError("idempotency_conflict", "Mã dự đoán đã dùng với đầu vào khác.", 409)
            return prediction_data(row) if row else None

    def add_prediction(self, owner, run_id, data, result):
        with write_transaction(self.session_factory) as session:
            self.require_run(session, owner, run_id, ready=True)
            prior = session.scalar(
                select(Prediction).where(
                    Prediction.run_id == run_id, Prediction.request_id == data.request_id
                )
            )
            payload_hash = digest(data.features.model_dump())
            if prior:
                if prior.payload_hash != payload_hash:
                    raise AppError(
                        "idempotency_conflict", "Mã dự đoán đã dùng với đầu vào khác.", 409
                    )
                return {"prediction": prediction_data(prior), "duplicate": True}
            if (
                session.scalar(
                    select(func.count()).select_from(Prediction).where(Prediction.run_id == run_id)
                )
                >= 50
            ):
                raise AppError(
                    "prediction_limit", "Mỗi model nhận tối đa 50 lần dự đoán đã lưu.", 409
                )
            row = Prediction(
                id=uuid.uuid4().hex,
                run_id=run_id,
                request_id=data.request_id,
                payload_hash=payload_hash,
                features=encode(data.features.model_dump()),
                result=encode(result),
                created_at=now(),
            )
            session.add(row)
            return {"prediction": prediction_data(row), "duplicate": False}

    def review(self, owner, run_id, record, data):
        with write_transaction(self.session_factory) as session:
            run = self.require_run(session, owner, run_id, ready=True)
            source = next(
                (row for row in json.loads(run.result)["rows"] if row["record"] == record), None
            )
            if source is None or not source["is_alert"]:
                raise AppError(
                    "not_alert",
                    "Chỉ đối chiếu những dòng được model cảnh báo trong lần chạy này.",
                    422,
                )
            row = session.get(Review, (run_id, record))
            revision = row.revision if row else 0
            if revision != data.revision:
                raise AppError(
                    "revision_conflict", "Ghi chú đã thay đổi; tải bản mới trước khi lưu.", 409
                )
            if row is None:
                row = Review(run_id=run_id, record=record)
                session.add(row)
            row.revision, row.status, row.note, row.updated_at = (
                revision + 1,
                data.status,
                data.note,
                now(),
            )
            return review_data(row)

    def remove(self, owner, dataset_id):
        with write_transaction(self.session_factory) as session:
            row = self.require_dataset(session, owner, dataset_id)
            if session.scalar(
                select(Run.id).where(Run.dataset_id == dataset_id, Run.status.in_(ACTIVE))
            ):
                raise AppError(
                    "training_active", "Đợi huấn luyện hoàn tất trước khi xóa dữ liệu.", 409
                )
            session.delete(row)
