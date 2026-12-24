"""Pipeline phân tích video: đọc frame theo stride, chạy tracker, đánh giá luật ROI/Tripwire, chụp bằng chứng và xuất MP4 H.264."""

import math
import tempfile
import uuid
from pathlib import Path
from typing import Callable, List, Optional

import cv2

from video_analytics.domain.rules import RuleEvaluationEngine
from video_analytics.providers.detector import YoloByteTrackProvider, compute_focus_crop
from video_analytics.providers.video_io import (
    draw_analytics_overlay,
    save_event_snapshot,
    transcode_to_h264_mp4,
)


class VideoAnalysisPipeline:
    """Chạy phân tích từng khung hình lấy mẫu, lưu ảnh cắt bằng chứng và xuất video overlay chuẩn trình duyệt."""

    def __init__(self, detector_provider: YoloByteTrackProvider, runtime_dir: Path):
        self.detector_provider = detector_provider
        self.runtime_dir = runtime_dir

    def run(
        self,
        job_id: str,
        video: dict,
        engine: str,
        target_fps: float,
        confidence_threshold: float,
        on_progress: Optional[Callable[[int, int, int, str], None]] = None,
        focus_crop: bool = True,
    ) -> dict:
        source_path = Path(video["source_path"])
        cap = cv2.VideoCapture(str(source_path))
        if not cap.isOpened():
            raise RuntimeError(f"Không mở được file video nguồn: {source_path.name}")

        src_fps = float(video["fps"] or 15.0)
        width = int(video["width"] or 960)
        height = int(video["height"] or 540)
        total_frames = int(video["frame_count"] or 0)
        stride = max(1, int(round(src_fps / max(1.0, target_fps))))
        out_fps = max(2.0, src_fps / stride)
        estimated_sampled = max(1, math.ceil(max(1, total_frames) / stride))

        rules = video.get("rules") or []
        profile_id = str(video.get("analytics_profile") or "mixed")
        crop_box = (
            compute_focus_crop(rules=rules, width=width, height=height)
            if (focus_crop and engine not in ("motion_tracker", "face_onnx"))
            else None
        )
        tracker, engine_used = self.detector_provider.create_session(
            engine=engine,
            scenario_type=video.get("scenario_type", "custom"),
            frame_width=width,
            frame_height=height,
            focus_crop_box=crop_box,
            profile_id=profile_id,
        )
        rule_engine = RuleEvaluationEngine(
            rules=rules,
            width=width,
            height=height,
            min_confirm_frames=3,
            dwell_grace_sec=0.65,
        )

        snapshots_dir = self.runtime_dir / "snapshots" / job_id
        snapshots_dir.mkdir(parents=True, exist_ok=True)
        annotated_dir = self.runtime_dir / "annotated"
        annotated_dir.mkdir(parents=True, exist_ok=True)
        annotated_mp4 = annotated_dir / f"{job_id}.mp4"

        saved_events: List[dict] = []
        timeline_buckets: dict[int, dict] = {}
        sampled_count = 0
        raw_frame_idx = 0

        with tempfile.TemporaryDirectory() as tmpdir:
            raw_out = Path(tmpdir) / "overlay_raw.mp4"
            writer = cv2.VideoWriter(
                str(raw_out),
                cv2.VideoWriter_fourcc(*"mp4v"),
                out_fps,
                (width, height),
            )
            try:
                while True:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    if raw_frame_idx % stride != 0:
                        raw_frame_idx += 1
                        continue

                    timestamp_sec = raw_frame_idx / src_fps
                    detections = tracker.track_frame(
                        frame, confidence_threshold=confidence_threshold
                    )
                    triggered = rule_engine.process_frame(
                        detections=detections,
                        timestamp_sec=timestamp_sec,
                        frame_index=raw_frame_idx,
                    )

                    annotated = draw_analytics_overlay(
                        frame=frame,
                        rules=rules,
                        detections=detections,
                        tracks=rule_engine.tracks,
                        active_intruders=rule_engine.active_intruders,
                        active_speeders=rule_engine.active_speeders,
                        active_fallers=rule_engine.active_fallers,
                        line_counts=rule_engine.line_counts,
                        intrusion_counts=rule_engine.intrusion_counts,
                        speed_counts=rule_engine.speed_counts,
                        fall_counts=rule_engine.fall_counts,
                        emotion_alert_counts=rule_engine.emotion_alert_counts,
                        timestamp_sec=timestamp_sec,
                        confirmed_tracks_count=len(rule_engine.confirmed_tracks()),
                        focus_crop_box=crop_box,
                    )
                    writer.write(annotated)

                    for ev in triggered:
                        ev_id = f"EVT-{uuid.uuid4().hex[:8].upper()}"
                        snap_file = snapshots_dir / f"{ev_id}.jpg"
                        if ev.event_type == "fall_detected":
                            color = (48, 48, 248)
                            snap_label = f"FALL #{ev.track_id} {ev.dwell_sec:.1f}s ({ev.timestamp_sec:.1f}s)"
                        elif ev.event_type == "emotion_alert":
                            color = (40, 110, 245)
                            snap_label = f"EMO #{ev.track_id} {ev.dwell_sec:.1f}s ({ev.timestamp_sec:.1f}s)"
                        elif ev.event_type == "zone_intrusion":
                            color = (60, 60, 245)
                            snap_label = f"#{ev.track_id} intrusion {ev.timestamp_sec:.1f}s"
                        elif ev.event_type == "speed_violation":
                            color = (20, 140, 250)
                            snap_label = f"#{ev.track_id} {ev.speed_kmh:.0f} km/h ({ev.timestamp_sec:.1f}s)"
                        else:
                            color = (245, 180, 50)
                            snap_label = f"#{ev.track_id} {ev.event_type} {ev.timestamp_sec:.1f}s"
                        save_event_snapshot(
                            frame=annotated,
                            bbox=ev.bbox,
                            output_jpg=snap_file,
                            label=snap_label,
                            highlight_bgr=color,
                        )
                        saved_events.append(
                            {
                                "id": ev_id,
                                "rule_id": ev.rule_id,
                                "rule_name": ev.rule_name,
                                "event_type": ev.event_type,
                                "severity": ev.severity,
                                "track_id": ev.track_id,
                                "object_class": ev.object_class,
                                "confidence": ev.confidence,
                                "timestamp_sec": ev.timestamp_sec,
                                "frame_index": ev.frame_index,
                                "dwell_sec": ev.dwell_sec,
                                "speed_kmh": ev.speed_kmh,
                                "snapshot_path": str(snap_file),
                                "detail_text": ev.detail_text,
                            }
                        )

                    sec_bucket = int(timestamp_sec)
                    bucket = timeline_buckets.setdefault(
                        sec_bucket,
                        {
                            "second": sec_bucket,
                            "active_objects": 0,
                            "in": 0,
                            "out": 0,
                            "intrusions": 0,
                        },
                    )
                    bucket["active_objects"] = max(bucket["active_objects"], len(detections))
                    for ev in triggered:
                        if ev.event_type == "line_in":
                            bucket["in"] += 1
                        elif ev.event_type == "line_out":
                            bucket["out"] += 1
                        elif ev.event_type in (
                            "zone_intrusion",
                            "speed_violation",
                            "fall_detected",
                            "emotion_alert",
                        ):
                            bucket["intrusions"] += 1

                    sampled_count += 1
                    raw_frame_idx += 1

                    if on_progress and (sampled_count % 4 == 0 or sampled_count == 1):
                        pct = min(92, int(round((sampled_count / estimated_sampled) * 90)))
                        on_progress(pct, sampled_count, estimated_sampled, engine_used)
            finally:
                writer.release()
                cap.release()

            if on_progress:
                on_progress(95, sampled_count, max(sampled_count, estimated_sampled), engine_used)
            transcode_to_h264_mp4(raw_out, annotated_mp4)

        timeline = [timeline_buckets[k] for k in sorted(timeline_buckets.keys())]
        metrics = rule_engine.summary_metrics()
        metrics["frames_processed"] = sampled_count
        metrics["effective_fps"] = round(out_fps, 2)
        metrics["stride"] = stride
        metrics["analytics_profile"] = profile_id
        metrics["focus_crop_active"] = crop_box is not None
        if crop_box is not None:
            metrics["focus_crop_box"] = list(crop_box)

        return {
            "engine_used": engine_used,
            "annotated_video_path": str(annotated_mp4),
            "metrics": metrics,
            "timeline": timeline,
            "events": saved_events,
            "tracks": rule_engine.exported_tracks(),
            "frames_processed": sampled_count,
            "total_frames_sampled": sampled_count,
        }
