"""Mô hình ORM SQLAlchemy (5 bảng) cho Mây Vision."""

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class VideoAsset(Base):
    __tablename__ = "videos"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(40), default="custom", nullable=False)
    analytics_profile: Mapped[str] = mapped_column(String(24), default="mixed", nullable=False)
    source_path: Mapped[str] = mapped_column(Text, nullable=False)
    poster_path: Mapped[str] = mapped_column(Text, default="", nullable=False)
    width: Mapped[int] = mapped_column(Integer, default=960, nullable=False)
    height: Mapped[int] = mapped_column(Integer, default=540, nullable=False)
    fps: Mapped[float] = mapped_column(Float, default=15.0, nullable=False)
    duration_sec: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    frame_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_sample: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class ZoneRule(Base):
    __tablename__ = "zone_rules"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    video_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    rule_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # polygon_intrusion | tripwire_line | speed_zone
    points_json: Mapped[str] = mapped_column(Text, nullable=False)  # Tọa độ chuẩn hóa [0..1]
    target_classes_json: Mapped[str] = mapped_column(Text, nullable=False)  # ["person", "car", ...]
    min_dwell_sec: Mapped[float] = mapped_column(Float, default=1.5, nullable=False)
    cooldown_sec: Mapped[float] = mapped_column(Float, default=4.0, nullable=False)
    real_width_m: Mapped[float] = mapped_column(Float, default=12.0, nullable=False)
    real_length_m: Mapped[float] = mapped_column(Float, default=25.0, nullable=False)
    speed_limit_kmh: Mapped[float] = mapped_column(Float, default=60.0, nullable=False)
    color: Mapped[str] = mapped_column(String(24), default="#ef4444", nullable=False)
    enabled: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    video_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(24), default="queued", nullable=False)
    engine: Mapped[str] = mapped_column(String(40), default="yolo_bytetrack", nullable=False)
    target_fps: Mapped[float] = mapped_column(Float, default=6.0, nullable=False)
    confidence_threshold: Mapped[float] = mapped_column(Float, default=0.35, nullable=False)
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    frames_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_frames_sampled: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    annotated_video_path: Mapped[str] = mapped_column(Text, default="", nullable=False)
    metrics_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    timeline_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    summary_source: Mapped[str] = mapped_column(String(32), default="deterministic", nullable=False)
    error_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)
    completed_at: Mapped[str] = mapped_column(String(40), default="", nullable=False)


class DetectionEvent(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    video_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    rule_id: Mapped[str] = mapped_column(String(32), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(120), nullable=False)
    event_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # line_in | line_out | zone_intrusion | speed_violation
    severity: Mapped[str] = mapped_column(
        String(20), default="info", nullable=False
    )  # info | warning | high
    track_id: Mapped[int] = mapped_column(Integer, nullable=False)
    object_class: Mapped[str] = mapped_column(String(40), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    timestamp_sec: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    frame_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dwell_sec: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    speed_kmh: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    snapshot_path: Mapped[str] = mapped_column(Text, default="", nullable=False)
    detail_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class TrackSummary(Base):
    __tablename__ = "track_summaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    track_id: Mapped[int] = mapped_column(Integer, nullable=False)
    object_class: Mapped[str] = mapped_column(String(40), nullable=False)
    first_seen_sec: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_seen_sec: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_dwell_sec: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    frames_seen: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    peak_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    avg_speed_kmh: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    peak_speed_kmh: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    crossed_directions_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    face_meta_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
