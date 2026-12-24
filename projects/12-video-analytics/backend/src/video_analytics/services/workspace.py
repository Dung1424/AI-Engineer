"""Tầng nghiệp vụ WorkspaceService: quản lý video, upload MP4, luật ROI/Line, job và xuất báo cáo Markdown/CSV."""

import csv
import io
import shutil
import uuid
from pathlib import Path

from video_analytics.domain.errors import AppError
from video_analytics.domain.schemas import (
    ALLOWED_CLASSES,
    ANALYTICS_PROFILES,
    CLASS_LABELS_VI,
)
from video_analytics.providers.detector import YoloByteTrackProvider
from video_analytics.providers.video_io import extract_poster_frame, probe_video_metadata
from video_analytics.repositories.store import Store
from video_analytics.services.jobs import JobManager


class WorkspaceService:
    def __init__(
        self,
        settings,
        store: Store,
        detector: YoloByteTrackProvider,
        jobs: JobManager,
    ):
        self.settings = settings
        self.store = store
        self.detector = detector
        self.jobs = jobs

    def provider_status(self) -> dict:
        det = self.detector.status()
        device = det.get("device", "cpu")
        device_label = (
            "Apple MPS GPU" if device == "mps" else ("NVIDIA CUDA" if device == "cuda" else "CPU")
        )
        return {
            "engine": "may-vision-v2",
            "ultralytics_available": det["ultralytics_available"],
            "yolo_model": det["yolo_model"],
            "device": device,
            "weights_cached": det["weights_cached"],
            "engines": det["engines"],
            "cloudflare_available": self.settings.cloudflare_configured(),
            "llm_model": self.settings.cloudflare_llm_model,
            "allowed_classes": [
                {"id": cid, "label": CLASS_LABELS_VI[cid]} for cid in ALLOWED_CLASSES
            ],
            "message": (
                f"{det['yolo_model']} + ByteTrack ({device_label})"
                + (
                    " · Cloudflare AI tóm tắt ca trực bật"
                    if self.settings.cloudflare_configured()
                    else " · Tóm tắt offline"
                )
            ),
        }

    def workspace(self) -> dict:
        profiles = [
            {
                "id": spec["id"],
                "label": spec["label"],
                "description": spec["description"],
                "allowed_classes": list(spec["allowed_classes"]),
                "supported_rule_types": list(spec["supported_rule_types"]),
                "default_engine": spec["default_engine"],
                "default_fps": spec["default_fps"],
                "default_confidence": spec["default_confidence"],
                "default_focus_crop": spec["default_focus_crop"],
            }
            for spec in ANALYTICS_PROFILES.values()
        ]
        return {
            "scope": "local_workspace",
            "videos": self.store.list_videos(),
            "jobs": self.store.list_jobs(limit=25),
            "classes": [{"id": cid, "label": CLASS_LABELS_VI[cid]} for cid in ALLOWED_CLASSES],
            "profiles": profiles,
        }

    def _cleanup_job_files(self, job_id: str, annotated_path: str = "") -> None:
        if annotated_path:
            Path(annotated_path).unlink(missing_ok=True)
        snap_dir = self.settings.runtime_path() / "snapshots" / job_id
        if snap_dir.is_dir():
            shutil.rmtree(snap_dir, ignore_errors=True)

    def _safe_unlink_upload(self, path_str: str) -> None:
        if not path_str:
            return
        try:
            target = Path(path_str).resolve()
            uploads_root = (self.settings.runtime_path() / "uploads").resolve()
            if uploads_root in target.parents and target.is_file():
                target.unlink(missing_ok=True)
        except Exception:
            pass

    def reset_workspace(self) -> dict:
        self.jobs.cancel_all()
        cleanup = self.store.delete_all_videos()
        for src, poster in cleanup["uploaded_files"]:
            self._safe_unlink_upload(src)
            self._safe_unlink_upload(poster)
        for jid in cleanup["job_ids"]:
            self._cleanup_job_files(jid)
        for ann in cleanup["annotated_paths"]:
            Path(ann).unlink(missing_ok=True)
        self.store.seed_samples_if_empty()
        return self.workspace()

    def delete_video(self, video_id: str) -> dict:
        cleanup = self.store.delete_video(video_id)
        for jid in cleanup["job_ids"]:
            self.jobs.cancel_job(jid)
            self._cleanup_job_files(jid)
        for ann in cleanup["annotated_paths"]:
            Path(ann).unlink(missing_ok=True)
        if not cleanup["is_sample"]:
            self._safe_unlink_upload(cleanup["source_path"])
            self._safe_unlink_upload(cleanup["poster_path"])
        return {"deleted_video_id": video_id, "workspace": self.workspace()}

    def delete_all_videos(self) -> dict:
        self.jobs.cancel_all()
        cleanup = self.store.delete_all_videos()
        for src, poster in cleanup["uploaded_files"]:
            self._safe_unlink_upload(src)
            self._safe_unlink_upload(poster)
        for jid in cleanup["job_ids"]:
            self._cleanup_job_files(jid)
        for ann in cleanup["annotated_paths"]:
            Path(ann).unlink(missing_ok=True)
        return {
            "deleted_videos": cleanup["deleted_videos"],
            "deleted_jobs": cleanup["deleted_jobs"],
            "workspace": self.workspace(),
        }

    def delete_job(self, job_id: str) -> dict:
        self.jobs.cancel_job(job_id)
        cleanup = self.store.delete_job(job_id)
        self._cleanup_job_files(job_id, cleanup["annotated_path"])
        return {"deleted_job_id": job_id, "workspace": self.workspace()}

    def delete_all_jobs(self) -> dict:
        self.jobs.cancel_all()
        cleanup = self.store.delete_all_jobs()
        for jid in cleanup["job_ids"]:
            self._cleanup_job_files(jid)
        for ann in cleanup["annotated_paths"]:
            Path(ann).unlink(missing_ok=True)
        return {"deleted_jobs": cleanup["deleted_jobs"], "workspace": self.workspace()}

    def save_uploaded_video(
        self,
        filename: str,
        content: bytes,
        title: str = "",
        analytics_profile: str = "",
    ) -> dict:
        if not content or len(content) < 512:
            raise AppError("invalid_video", "File video quá nhỏ hoặc rỗng.", 400)
        if len(content) > self.settings.max_upload_bytes:
            raise AppError("video_too_large", "Video vượt quá giới hạn 80 MB.", 413)

        ext = Path(filename or "upload.mp4").suffix.lower()
        if ext not in (".mp4", ".mov", ".avi", ".mkv", ".webm"):
            raise AppError(
                "unsupported_format",
                "Chỉ hỗ trợ video định dạng .mp4, .mov, .avi, .mkv hoặc .webm.",
                400,
            )

        uploads_dir = self.settings.runtime_path() / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        uid = uuid.uuid4().hex[:10]
        dest = uploads_dir / f"{uid}{ext}"
        dest.write_bytes(content)

        try:
            meta = probe_video_metadata(dest)
        except Exception as exc:
            dest.unlink(missing_ok=True)
            raise AppError("invalid_video", f"Không đọc được video tải lên: {exc}", 400) from None

        if meta["width"] < 64 or meta["height"] < 64 or meta["frame_count"] < 2:
            dest.unlink(missing_ok=True)
            raise AppError("invalid_video", "Video không có đủ khung hình hợp lệ.", 400)

        poster = uploads_dir / f"{uid}_poster.jpg"
        extract_poster_frame(dest, poster)
        clean_title = title.strip() or Path(filename).stem[:120]
        return self.store.create_video(
            title=clean_title,
            description=f"Video tải lên ({meta['width']}×{meta['height']}, {meta['duration_sec']:.1f}s, {meta['fps']:.1f} FPS).",
            scenario_type="custom",
            source_path=str(dest),
            poster_path=str(poster),
            metadata=meta,
            analytics_profile=analytics_profile or None,
        )

    def update_video_profile(self, video_id: str, analytics_profile: str) -> dict:
        video = self.store.update_video_profile(video_id, analytics_profile)
        return {"video": video, "workspace": self.workspace()}

    def start_job(
        self,
        video_id: str,
        engine: str,
        target_fps: float,
        confidence_threshold: float,
        use_ai_summary: bool,
        focus_crop: bool = True,
    ) -> dict:
        job = self.store.create_job(
            video_id=video_id,
            engine=engine,
            target_fps=target_fps,
            confidence_threshold=confidence_threshold,
        )
        self.jobs.submit(
            job_id=job["id"],
            video_id=video_id,
            engine=engine,
            target_fps=target_fps,
            confidence_threshold=confidence_threshold,
            use_ai_summary=use_ai_summary,
            focus_crop=focus_crop,
        )
        return job

    def export_markdown(self, job_id: str) -> str:
        job = self.store.get_job(job_id)
        video = self.store.get_video(job["video_id"])
        metrics = job.get("metrics") or {}
        events = job.get("events") or []
        tracks = job.get("tracks") or []

        lines = [
            f"# Biên bản Phân tích Video — {job['id']}",
            "",
            f"- **Video:** {video['title']} (`{video['id']}`)",
            f"- **Kích thước / Thời lượng:** {video['width']}×{video['height']} · {video['duration_sec']:.1f}s · {video['fps']:.1f} FPS",
            f"- **Bộ nhận diện & bám vết:** `{job['engine']}` (ngưỡng tin cậy `{job['confidence_threshold']}`, lấy mẫu `{job['target_fps']} FPS`)",
            f"- **Tổng đối tượng bám vết duy nhất:** {metrics.get('unique_tracks', 0)}",
            f"- **Lưu lượng qua vạch:** {metrics.get('total_in', 0)} lượt vào · {metrics.get('total_out', 0)} lượt ra",
            f"- **Cảnh báo xâm nhập vùng cấm:** {metrics.get('total_intrusions', 0)}",
            f"- **Cảnh báo té ngã / bất động (Pose 17 khớp):** {metrics.get('total_falls', 0)}",
            f"- **Tốc độ (Homography):** TB {metrics.get('avg_speed_kmh', 0.0):.1f} km/h · Đỉnh {metrics.get('max_speed_kmh', 0.0):.1f} km/h · Vượt tốc độ: {metrics.get('total_speed_violations', 0)}",
            "",
            "## Tóm tắt ca trực",
            "",
            job.get("summary_text") or "Chưa có tóm tắt.",
            "",
            "## Dòng thời gian sự kiện",
            "",
            "| Thời điểm | Loại sự kiện | Mức độ | Luật | Đối tượng | Lưu trú | Chi tiết |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for ev in events:
            lines.append(
                f"| {ev['timestamp_sec']:.1f}s | `{ev['event_type']}` | `{ev['severity']}` | "
                f"{ev['rule_name']} | #{ev['track_id']} ({ev['object_class']}) | "
                f"{ev['dwell_sec']:.1f}s | {ev['detail_text']} |"
            )
        if not events:
            lines.append("| — | — | — | — | — | — | Không có sự kiện kích hoạt |")

        lines.extend(
            [
                "",
                "## Danh sách đối tượng bám vết (Tracks)",
                "",
                "| Track ID | Lớp | Xuất hiện | Rời khung | Lưu trú tối đa | Tốc độ TB / Đỉnh | Độ tin cậy đỉnh |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for tr in tracks:
            spd_txt = (
                f"{tr.get('avg_speed_kmh', 0.0):.1f} / {tr.get('peak_speed_kmh', 0.0):.1f} km/h"
                if tr.get("peak_speed_kmh", 0.0) > 0
                else "—"
            )
            lines.append(
                f"| #{tr['track_id']} | {tr['object_class']} | {tr['first_seen_sec']:.1f}s | "
                f"{tr['last_seen_sec']:.1f}s | {tr['max_dwell_sec']:.1f}s | {spd_txt} | {tr['peak_confidence'] * 100:.0f}% |"
            )
        return "\n".join(lines) + "\n"

    def export_csv(self, job_id: str) -> str:
        job = self.store.get_job(job_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "event_id",
                "timestamp_sec",
                "event_type",
                "severity",
                "rule_name",
                "track_id",
                "object_class",
                "confidence",
                "dwell_sec",
                "speed_kmh",
                "detail_text",
            ]
        )
        for ev in job.get("events") or []:
            writer.writerow(
                [
                    ev["id"],
                    ev["timestamp_sec"],
                    ev["event_type"],
                    ev["severity"],
                    ev["rule_name"],
                    ev["track_id"],
                    ev["object_class"],
                    ev["confidence"],
                    ev["dwell_sec"],
                    ev.get("speed_kmh", 0.0),
                    ev["detail_text"],
                ]
            )
        return buf.getvalue()
