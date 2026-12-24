"""Kho lưu trữ SQLite (5 bảng) với transaction BEGIN IMMEDIATE cho Mây Vision."""

import json
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from sqlalchemy import create_engine, delete, event, select, text
from sqlalchemy.orm import sessionmaker

from video_analytics.domain.errors import AppError
from video_analytics.domain.schemas import get_profile_spec, infer_analytics_profile
from video_analytics.providers.sample_generator import ensure_sample_videos
from video_analytics.repositories.models import (
    AnalysisJob,
    DetectionEvent,
    TrackSummary,
    VideoAsset,
    ZoneRule,
)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_engine(database_url: str):
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine = create_engine(database_url, future=True, connect_args=connect_args)

    @event.listens_for(engine, "connect")
    def _configure_sqlite(dbapi_conn, _conn_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.close()

    return engine


@contextmanager
def write_transaction(sessions):
    session = sessions()
    try:
        session.execute(text("BEGIN IMMEDIATE"))
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


class Store:
    """Quản lý video, luật vùng cấm/vạch đếm, job phân tích, sự kiện bằng chứng và track summaries."""

    def __init__(self, database_url: str, runtime_dir: Path):
        self.database_url = database_url
        self.runtime_dir = runtime_dir
        self.engine = make_engine(database_url)
        self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)

    def check_ready(self) -> None:
        with self.sessions() as session:
            session.execute(text("SELECT 1 FROM videos LIMIT 1"))

    def seed_samples_if_empty(self) -> None:
        samples = ensure_sample_videos(self.runtime_dir / "samples")
        with write_transaction(self.sessions) as session:
            existing = {row[0] for row in session.execute(select(VideoAsset.id)).all()}
            for item in samples:
                if item["id"] in existing:
                    continue
                session.add(
                    VideoAsset(
                        id=item["id"],
                        title=item["title"],
                        description=item["description"],
                        scenario_type=item["scenario_type"],
                        analytics_profile=infer_analytics_profile(
                            title=item["title"], scenario_type=item["scenario_type"]
                        ),
                        source_path=item["source_path"],
                        poster_path=item["poster_path"],
                        width=item["width"],
                        height=item["height"],
                        fps=item["fps"],
                        duration_sec=item["duration_sec"],
                        frame_count=item["frame_count"],
                        is_sample=1,
                        created_at=now_iso(),
                    )
                )
                for rule in item["default_rules"]:
                    session.add(
                        ZoneRule(
                            id=rule["id"],
                            video_id=item["id"],
                            name=rule["name"],
                            rule_type=rule["rule_type"],
                            points_json=json.dumps(rule["points"]),
                            target_classes_json=json.dumps(rule["target_classes"]),
                            min_dwell_sec=rule["min_dwell_sec"],
                            cooldown_sec=rule["cooldown_sec"],
                            color=rule["color"],
                            enabled=1,
                            created_at=now_iso(),
                        )
                    )

    def reset_workspace(self) -> None:
        with write_transaction(self.sessions) as session:
            session.execute(delete(TrackSummary))
            session.execute(delete(DetectionEvent))
            session.execute(delete(AnalysisJob))
            session.execute(delete(ZoneRule))
            session.execute(delete(VideoAsset))
        self.seed_samples_if_empty()

    def delete_video(self, video_id: str) -> dict:
        """Xóa 1 video cùng toàn bộ luật, job, sự kiện và track liên quan; trả về đường dẫn file để dọn đĩa."""
        with write_transaction(self.sessions) as session:
            video = session.get(VideoAsset, video_id)
            if video is None:
                raise AppError("video_not_found", f"Không tìm thấy video {video_id}.", 404)
            jobs = session.scalars(
                select(AnalysisJob).where(AnalysisJob.video_id == video_id)
            ).all()
            job_ids = [j.id for j in jobs]
            annotated_paths = [j.annotated_video_path for j in jobs if j.annotated_video_path]
            cleanup = {
                "video_id": video.id,
                "is_sample": bool(video.is_sample),
                "source_path": video.source_path,
                "poster_path": video.poster_path,
                "job_ids": job_ids,
                "annotated_paths": annotated_paths,
            }
            if job_ids:
                session.execute(delete(TrackSummary).where(TrackSummary.job_id.in_(job_ids)))
                session.execute(delete(DetectionEvent).where(DetectionEvent.job_id.in_(job_ids)))
                session.execute(delete(AnalysisJob).where(AnalysisJob.id.in_(job_ids)))
            session.execute(delete(ZoneRule).where(ZoneRule.video_id == video_id))
            session.execute(delete(VideoAsset).where(VideoAsset.id == video_id))
            return cleanup

    def delete_all_videos(self) -> dict:
        """Xóa toàn bộ kho video và toàn bộ lịch sử phân tích đi kèm."""
        with write_transaction(self.sessions) as session:
            videos = session.scalars(select(VideoAsset)).all()
            jobs = session.scalars(select(AnalysisJob)).all()
            cleanup = {
                "deleted_videos": len(videos),
                "deleted_jobs": len(jobs),
                "uploaded_files": [
                    (v.source_path, v.poster_path) for v in videos if not bool(v.is_sample)
                ],
                "job_ids": [j.id for j in jobs],
                "annotated_paths": [j.annotated_video_path for j in jobs if j.annotated_video_path],
            }
            session.execute(delete(TrackSummary))
            session.execute(delete(DetectionEvent))
            session.execute(delete(AnalysisJob))
            session.execute(delete(ZoneRule))
            session.execute(delete(VideoAsset))
            return cleanup

    def delete_job(self, job_id: str) -> dict:
        """Xóa 1 phiên phân tích cùng toàn bộ sự kiện & tracks của phiên đó."""
        with write_transaction(self.sessions) as session:
            job = session.get(AnalysisJob, job_id)
            if job is None:
                raise AppError("job_not_found", f"Không tìm thấy job {job_id}.", 404)
            cleanup = {
                "job_id": job.id,
                "annotated_path": job.annotated_video_path,
            }
            session.execute(delete(TrackSummary).where(TrackSummary.job_id == job_id))
            session.execute(delete(DetectionEvent).where(DetectionEvent.job_id == job_id))
            session.execute(delete(AnalysisJob).where(AnalysisJob.id == job_id))
            return cleanup

    def delete_all_jobs(self) -> dict:
        """Xóa sạch toàn bộ lịch sử phân tích (giữ nguyên kho video và luật ROI)."""
        with write_transaction(self.sessions) as session:
            jobs = session.scalars(select(AnalysisJob)).all()
            cleanup = {
                "deleted_jobs": len(jobs),
                "job_ids": [j.id for j in jobs],
                "annotated_paths": [j.annotated_video_path for j in jobs if j.annotated_video_path],
            }
            session.execute(delete(TrackSummary))
            session.execute(delete(DetectionEvent))
            session.execute(delete(AnalysisJob))
            return cleanup

    @staticmethod
    def _serialize_rule(row: ZoneRule) -> dict:
        return {
            "id": row.id,
            "video_id": row.video_id,
            "name": row.name,
            "rule_type": row.rule_type,
            "points": json.loads(row.points_json),
            "target_classes": json.loads(row.target_classes_json),
            "min_dwell_sec": row.min_dwell_sec,
            "cooldown_sec": row.cooldown_sec,
            "real_width_m": row.real_width_m,
            "real_length_m": row.real_length_m,
            "speed_limit_kmh": row.speed_limit_kmh,
            "color": row.color,
            "enabled": bool(row.enabled),
            "created_at": row.created_at,
        }

    @staticmethod
    def _serialize_video(row: VideoAsset, rules: List[dict]) -> dict:
        return {
            "id": row.id,
            "title": row.title,
            "description": row.description,
            "scenario_type": row.scenario_type,
            "analytics_profile": row.analytics_profile or "mixed",
            "source_path": row.source_path,
            "poster_path": row.poster_path,
            "poster_url": f"/api/videos/{row.id}/poster",
            "media_url": f"/api/videos/{row.id}/media",
            "width": row.width,
            "height": row.height,
            "fps": row.fps,
            "duration_sec": row.duration_sec,
            "frame_count": row.frame_count,
            "is_sample": bool(row.is_sample),
            "created_at": row.created_at,
            "rules": rules,
        }

    @staticmethod
    def _serialize_event(row: DetectionEvent) -> dict:
        return {
            "id": row.id,
            "job_id": row.job_id,
            "video_id": row.video_id,
            "rule_id": row.rule_id,
            "rule_name": row.rule_name,
            "event_type": row.event_type,
            "severity": row.severity,
            "track_id": row.track_id,
            "object_class": row.object_class,
            "confidence": row.confidence,
            "timestamp_sec": row.timestamp_sec,
            "frame_index": row.frame_index,
            "dwell_sec": row.dwell_sec,
            "speed_kmh": row.speed_kmh,
            "snapshot_path": row.snapshot_path,
            "snapshot_url": f"/api/events/{row.id}/snapshot" if row.snapshot_path else "",
            "detail_text": row.detail_text,
            "created_at": row.created_at,
        }

    @staticmethod
    def _serialize_job(
        row: AnalysisJob,
        events: Optional[List[dict]] = None,
        tracks: Optional[List[dict]] = None,
    ) -> dict:
        payload = {
            "id": row.id,
            "video_id": row.video_id,
            "status": row.status,
            "engine": row.engine,
            "target_fps": row.target_fps,
            "confidence_threshold": row.confidence_threshold,
            "progress_pct": row.progress_pct,
            "frames_processed": row.frames_processed,
            "total_frames_sampled": row.total_frames_sampled,
            "annotated_video_path": row.annotated_video_path,
            "annotated_media_url": (
                f"/api/jobs/{row.id}/media" if row.annotated_video_path else ""
            ),
            "metrics": json.loads(row.metrics_json or "{}"),
            "timeline": json.loads(row.timeline_json or "[]"),
            "summary_text": row.summary_text,
            "summary_source": row.summary_source,
            "error_message": row.error_message,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        if events is not None:
            payload["events"] = events
        if tracks is not None:
            payload["tracks"] = tracks
        return payload

    def list_videos(self) -> List[dict]:
        with self.sessions() as session:
            videos = session.scalars(
                select(VideoAsset).order_by(
                    VideoAsset.is_sample.desc(), VideoAsset.created_at.desc()
                )
            ).all()
            rules_all = session.scalars(select(ZoneRule).order_by(ZoneRule.created_at.asc())).all()
            by_vid: dict[str, List[dict]] = {}
            for r in rules_all:
                by_vid.setdefault(r.video_id, []).append(self._serialize_rule(r))
            return [self._serialize_video(v, by_vid.get(v.id, [])) for v in videos]

    def get_video(self, video_id: str) -> dict:
        with self.sessions() as session:
            v = session.get(VideoAsset, video_id)
            if v is None:
                raise AppError("video_not_found", f"Không tìm thấy video {video_id}.", 404)
            rules = session.scalars(
                select(ZoneRule)
                .where(ZoneRule.video_id == video_id)
                .order_by(ZoneRule.created_at.asc())
            ).all()
            return self._serialize_video(v, [self._serialize_rule(r) for r in rules])

    def create_video(
        self,
        title: str,
        description: str,
        scenario_type: str,
        source_path: str,
        poster_path: str,
        metadata: dict,
        analytics_profile: Optional[str] = None,
    ) -> dict:
        vid = f"VID-{uuid.uuid4().hex[:8].upper()}"
        profile_id = (
            analytics_profile
            if analytics_profile in ("traffic", "people", "fall_safety", "face_analytics", "mixed")
            else infer_analytics_profile(
                title=title, scenario_type=scenario_type, filename=source_path
            )
        )
        profile_spec = get_profile_spec(profile_id)
        default_classes = list(profile_spec["allowed_classes"])[:4]
        with write_transaction(self.sessions) as session:
            row = VideoAsset(
                id=vid,
                title=title,
                description=description,
                scenario_type=scenario_type,
                analytics_profile=profile_id,
                source_path=source_path,
                poster_path=poster_path,
                width=metadata["width"],
                height=metadata["height"],
                fps=metadata["fps"],
                duration_sec=metadata["duration_sec"],
                frame_count=metadata["frame_count"],
                is_sample=0,
                created_at=now_iso(),
            )
            session.add(row)
            # Tạo sẵn luật mặc định phù hợp chế độ để người dùng chạy thử ngay sau khi upload
            if profile_id == "fall_safety":
                default_rule = ZoneRule(
                    id=f"RULE-{uuid.uuid4().hex[:8].upper()}",
                    video_id=vid,
                    name="Khu vực giám sát té ngã & bất động",
                    rule_type="fall_zone",
                    points_json=json.dumps([[0.03, 0.08], [0.97, 0.08], [0.97, 0.97], [0.03, 0.97]]),
                    target_classes_json=json.dumps(["person"]),
                    min_dwell_sec=1.2,
                    cooldown_sec=6.0,
                    color="#f43f5e",
                    enabled=1,
                    created_at=now_iso(),
                )
            elif profile_id == "face_analytics":
                default_rule = ZoneRule(
                    id=f"RULE-{uuid.uuid4().hex[:8].upper()}",
                    video_id=vid,
                    name="Vùng đo cảm xúc & độ tuổi khách",
                    rule_type="face_zone",
                    points_json=json.dumps([[0.03, 0.05], [0.97, 0.05], [0.97, 0.95], [0.03, 0.95]]),
                    target_classes_json=json.dumps(["person"]),
                    min_dwell_sec=1.5,
                    cooldown_sec=6.0,
                    color="#a855f7",
                    enabled=1,
                    created_at=now_iso(),
                )
            else:
                default_rule = ZoneRule(
                    id=f"RULE-{uuid.uuid4().hex[:8].upper()}",
                    video_id=vid,
                    name="Vạch đếm làn xe" if profile_id == "traffic" else "Vạch đếm trung tâm",
                    rule_type="tripwire_line",
                    points_json=json.dumps(
                        [[0.08, 0.68], [0.92, 0.68]]
                        if profile_id == "traffic"
                        else [[0.5, 0.15], [0.5, 0.85]]
                    ),
                    target_classes_json=json.dumps(default_classes),
                    min_dwell_sec=0.0,
                    cooldown_sec=3.0,
                    color="#38bdf8",
                    enabled=1,
                    created_at=now_iso(),
                )
            session.add(default_rule)
        return self.get_video(vid)

    def update_video_profile(self, video_id: str, analytics_profile: str) -> dict:
        with write_transaction(self.sessions) as session:
            row = session.get(VideoAsset, video_id)
            if row is None:
                raise AppError("video_not_found", f"Không tìm thấy video {video_id}.", 404)
            row.analytics_profile = analytics_profile
        return self.get_video(video_id)

    def add_rule(self, video_id: str, data: dict) -> dict:
        self.get_video(video_id)
        rid = f"RULE-{uuid.uuid4().hex[:8].upper()}"
        with write_transaction(self.sessions) as session:
            row = ZoneRule(
                id=rid,
                video_id=video_id,
                name=data["name"],
                rule_type=data["rule_type"],
                points_json=json.dumps(data["points"]),
                target_classes_json=json.dumps(data["target_classes"]),
                min_dwell_sec=float(data.get("min_dwell_sec", 1.5)),
                cooldown_sec=float(data.get("cooldown_sec", 4.0)),
                real_width_m=float(data.get("real_width_m", 12.0)),
                real_length_m=float(data.get("real_length_m", 25.0)),
                speed_limit_kmh=float(data.get("speed_limit_kmh", 60.0)),
                color=data["color"],
                enabled=1 if data.get("enabled", True) else 0,
                created_at=now_iso(),
            )
            session.add(row)
            return self._serialize_rule(row)

    def delete_rule(self, video_id: str, rule_id: str) -> None:
        with write_transaction(self.sessions) as session:
            row = session.get(ZoneRule, rule_id)
            if row is None or row.video_id != video_id:
                raise AppError("rule_not_found", f"Không tìm thấy luật {rule_id}.", 404)
            session.delete(row)

    def create_job(
        self, video_id: str, engine: str, target_fps: float, confidence_threshold: float
    ) -> dict:
        self.get_video(video_id)
        jid = f"JOB-{uuid.uuid4().hex[:8].upper()}"
        with write_transaction(self.sessions) as session:
            row = AnalysisJob(
                id=jid,
                video_id=video_id,
                status="queued",
                engine=engine,
                target_fps=target_fps,
                confidence_threshold=confidence_threshold,
                progress_pct=0,
                created_at=now_iso(),
            )
            session.add(row)
            return self._serialize_job(row, events=[], tracks=[])

    def update_job_progress(
        self,
        job_id: str,
        status: str,
        progress_pct: int,
        frames_processed: int,
        total_frames_sampled: int,
        engine_used: Optional[str] = None,
    ) -> None:
        with write_transaction(self.sessions) as session:
            row = session.get(AnalysisJob, job_id)
            if row is None:
                return
            row.status = status
            row.progress_pct = max(0, min(100, progress_pct))
            row.frames_processed = frames_processed
            row.total_frames_sampled = total_frames_sampled
            if engine_used:
                row.engine = engine_used

    def complete_job(
        self,
        job_id: str,
        video_id: str,
        engine_used: str,
        annotated_video_path: str,
        metrics: dict,
        timeline: List[dict],
        events: List[dict],
        tracks: List[dict],
        summary_text: str,
        summary_source: str,
    ) -> dict:
        with write_transaction(self.sessions) as session:
            row = session.get(AnalysisJob, job_id)
            if row is None:
                raise AppError("job_not_found", f"Không tìm thấy job {job_id}.", 404)
            row.status = "completed"
            row.engine = engine_used
            row.progress_pct = 100
            row.annotated_video_path = annotated_video_path
            row.metrics_json = json.dumps(metrics, ensure_ascii=False)
            row.timeline_json = json.dumps(timeline, ensure_ascii=False)
            row.summary_text = summary_text
            row.summary_source = summary_source
            row.completed_at = now_iso()

            for ev in events:
                session.add(
                    DetectionEvent(
                        id=ev["id"],
                        job_id=job_id,
                        video_id=video_id,
                        rule_id=ev["rule_id"],
                        rule_name=ev["rule_name"],
                        event_type=ev["event_type"],
                        severity=ev["severity"],
                        track_id=ev["track_id"],
                        object_class=ev["object_class"],
                        confidence=ev["confidence"],
                        timestamp_sec=ev["timestamp_sec"],
                        frame_index=ev["frame_index"],
                        dwell_sec=ev["dwell_sec"],
                        speed_kmh=float(ev.get("speed_kmh", 0.0)),
                        snapshot_path=ev.get("snapshot_path", ""),
                        detail_text=ev["detail_text"],
                        created_at=now_iso(),
                    )
                )

            for tr in tracks:
                session.add(
                    TrackSummary(
                        job_id=job_id,
                        track_id=tr["track_id"],
                        object_class=tr["object_class"],
                        first_seen_sec=tr["first_seen_sec"],
                        last_seen_sec=tr["last_seen_sec"],
                        max_dwell_sec=tr["max_dwell_sec"],
                        frames_seen=tr["frames_seen"],
                        peak_confidence=tr["peak_confidence"],
                        avg_speed_kmh=float(tr.get("avg_speed_kmh", 0.0)),
                        peak_speed_kmh=float(tr.get("peak_speed_kmh", 0.0)),
                        crossed_directions_json=json.dumps(
                            tr["crossed_directions"], ensure_ascii=False
                        ),
                        face_meta_json=json.dumps(
                            tr.get("face_meta") or {}, ensure_ascii=False
                        ),
                    )
                )
        return self.get_job(job_id)

    def fail_job(self, job_id: str, error_message: str) -> None:
        with write_transaction(self.sessions) as session:
            row = session.get(AnalysisJob, job_id)
            if row is None:
                return
            row.status = "failed"
            row.error_message = error_message[:500]
            row.completed_at = now_iso()

    def get_job(self, job_id: str) -> dict:
        with self.sessions() as session:
            row = session.get(AnalysisJob, job_id)
            if row is None:
                raise AppError("job_not_found", f"Không tìm thấy job {job_id}.", 404)
            evs = session.scalars(
                select(DetectionEvent)
                .where(DetectionEvent.job_id == job_id)
                .order_by(DetectionEvent.timestamp_sec.asc(), DetectionEvent.id.asc())
            ).all()
            trs = session.scalars(
                select(TrackSummary)
                .where(TrackSummary.job_id == job_id)
                .order_by(TrackSummary.track_id.asc())
            ).all()
            return self._serialize_job(
                row,
                events=[self._serialize_event(e) for e in evs],
                tracks=[
                    {
                        "track_id": t.track_id,
                        "object_class": t.object_class,
                        "first_seen_sec": t.first_seen_sec,
                        "last_seen_sec": t.last_seen_sec,
                        "max_dwell_sec": t.max_dwell_sec,
                        "frames_seen": t.frames_seen,
                        "peak_confidence": t.peak_confidence,
                        "avg_speed_kmh": t.avg_speed_kmh,
                        "peak_speed_kmh": t.peak_speed_kmh,
                        "crossed_directions": json.loads(t.crossed_directions_json or "[]"),
                        "face_meta": json.loads(t.face_meta_json or "{}"),
                    }
                    for t in trs
                ],
            )

    def list_jobs(self, limit: int = 20) -> List[dict]:
        with self.sessions() as session:
            rows = session.scalars(
                select(AnalysisJob).order_by(AnalysisJob.created_at.desc()).limit(limit)
            ).all()
            return [self._serialize_job(r) for r in rows]

    def get_event(self, event_id: str) -> dict:
        with self.sessions() as session:
            row = session.get(DetectionEvent, event_id)
            if row is None:
                raise AppError("event_not_found", f"Không tìm thấy sự kiện {event_id}.", 404)
            return self._serialize_event(row)
