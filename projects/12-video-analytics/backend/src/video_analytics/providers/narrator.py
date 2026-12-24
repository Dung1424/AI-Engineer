"""Trình viết tóm tắt ca trực (Cloudflare Workers AI tùy chọn + bản xác định offline 100% bám đúng số thật)."""

import json
from typing import List, Tuple

import httpx

from video_analytics.domain.schemas import CLASS_LABELS_VI


class ShiftNarrator:
    """Chỉ nhận số liệu thật đã tổng hợp từ SQLite để tóm tắt ca giám sát, tuyệt đối không tự bịa số."""

    def __init__(self, settings, transport=None):
        self.settings = settings
        self.transport = transport

    def build_deterministic_summary(
        self, video: dict, metrics: dict, events: List[dict], engine_used: str
    ) -> str:
        total_in = metrics.get("total_in", 0)
        total_out = metrics.get("total_out", 0)
        intrusions = metrics.get("total_intrusions", 0)
        speed_over = metrics.get("total_speed_violations", 0)
        total_falls = metrics.get("total_falls", 0)
        avg_spd = metrics.get("avg_speed_kmh", 0.0)
        max_spd = metrics.get("max_speed_kmh", 0.0)
        unique_tracks = metrics.get("unique_tracks", 0)
        breakdown = metrics.get("class_breakdown") or {}
        breakdown_str = (
            ", ".join(
                f"{cnt} {CLASS_LABELS_VI.get(cls, cls).lower()}"
                for cls, cnt in sorted(breakdown.items())
            )
            if breakdown
            else "chưa phát hiện đối tượng mục tiêu"
        )
        engine_labels = {
            "yolo_hybrid": f"{self.settings.yolo_model} + Fast-Motion Hybrid",
            "yolo_hybrid_m": "yolo11m.pt + Fast-Motion Hybrid",
            "yolo_pose": "yolo11s-pose.pt (17 khớp xương)",
            "face_onnx": "YuNet + HSEmotion + Age/Gender ONNX",
            "yolo_bytetrack": f"{self.settings.yolo_model} + ByteTrack",
            "motion_tracker": "Motion Centroid Tracker",
        }
        engine_label = engine_labels.get(engine_used, engine_used)

        lines = [
            f"Báo cáo phân tích video '{video['title']}' ({video['duration_sec']:.1f}s, bộ bám vết {engine_label}):",
            f"- Tổng đối tượng bám vết duy nhất: {unique_tracks} ({breakdown_str}).",
            f"- Lưu lượng qua vạch đếm: {total_in} lượt vào, {total_out} lượt ra (chênh lệch ròng: {total_in - total_out:+d}).",
        ]
        if intrusions > 0:
            top_alerts = [e for e in events if e["event_type"] == "zone_intrusion"][:3]
            details = "; ".join(
                f"#{e['track_id']} tại '{e['rule_name']}' lúc {e['timestamp_sec']:.1f}s (lưu trú {e['dwell_sec']:.1f}s)"
                for e in top_alerts
            )
            lines.append(
                f"- Cảnh báo xâm nhập vùng cấm: phát hiện {intrusions} sự kiện ({details}). Khuyến nghị kiểm tra ảnh cắt bằng chứng và tua lại đúng mốc giây tương ứng."
            )
        else:
            lines.append(
                "- Cảnh báo xâm nhập vùng cấm: 0 vi phạm (mọi lượt đi lướt ngắn dưới ngưỡng Dwell Time đã được lọc bỏ)."
            )
        if total_falls > 0:
            lines.append(
                f"- CẢNH BÁO KHẨN CẤP TÉ NGÃ / BẤT ĐỘNG: phát hiện {total_falls} sự kiện té ngã bất động trên sàn (cần nhân sự kiểm tra thực tế ngay; cảnh báo AI không thay thế chẩn đoán y khoa)."
            )
        face_summary = metrics.get("face_summary")
        if isinstance(face_summary, dict) and face_summary.get("faces_analyzed"):
            sb = face_summary.get("sentiment_breakdown") or {}
            lines.append(
                f"- Phân tích đa khuôn mặt ẩn danh: {face_summary['faces_analyzed']} người, độ tuổi ước lượng trung bình ~{face_summary.get('avg_age', 0):.0f} tuổi "
                f"(Tích cực: {sb.get('positive', 0)}, Trung tính: {sb.get('neutral', 0)}, Tiêu cực: {sb.get('negative', 0)})."
            )
        if max_spd > 0:
            lines.append(
                f"- Tốc độ đo qua vùng Homography: trung bình {avg_spd:.1f} km/h, cao nhất {max_spd:.1f} km/h; ghi nhận {speed_over} lượt vượt tốc độ cho phép."
            )
        return "\n".join(lines)

    async def summarize(
        self,
        video: dict,
        metrics: dict,
        events: List[dict],
        engine_used: str,
        use_ai: bool = True,
    ) -> Tuple[str, str]:
        fallback = self.build_deterministic_summary(video, metrics, events, engine_used)
        if not use_ai or not self.settings.cloudflare_configured():
            return fallback, "deterministic"

        fact_payload = {
            "video_title": video["title"],
            "duration_sec": video["duration_sec"],
            "engine": engine_used,
            "unique_tracks": metrics.get("unique_tracks", 0),
            "total_in": metrics.get("total_in", 0),
            "total_out": metrics.get("total_out", 0),
            "total_intrusions": metrics.get("total_intrusions", 0),
            "total_speed_violations": metrics.get("total_speed_violations", 0),
            "total_falls": metrics.get("total_falls", 0),
            "total_emotion_alerts": metrics.get("total_emotion_alerts", 0),
            "face_summary": metrics.get("face_summary"),
            "avg_speed_kmh": metrics.get("avg_speed_kmh", 0.0),
            "max_speed_kmh": metrics.get("max_speed_kmh", 0.0),
            "class_breakdown": metrics.get("class_breakdown", {}),
            "sample_events": [
                {
                    "type": e["event_type"],
                    "rule": e["rule_name"],
                    "track_id": e["track_id"],
                    "class": e["object_class"],
                    "timestamp_sec": e["timestamp_sec"],
                    "dwell_sec": e["dwell_sec"],
                    "speed_kmh": e.get("speed_kmh", 0.0),
                }
                for e in events[:12]
            ],
        }
        url = (
            f"https://api.cloudflare.com/client/v4/accounts/{self.settings.cloudflare_account_id.strip()}"
            f"/ai/run/{self.settings.cloudflare_llm_model}"
        )
        headers = {
            "Authorization": f"Bearer {self.settings.cloudflare_api_token.strip()}",
            "Content-Type": "application/json",
        }
        body = {
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Bạn là chuyên viên vận hành an ninh CCTV. Hãy viết bản tóm tắt ca giám sát ngắn gọn "
                        "(3-4 gạch đầu dòng tiếng Việt, KHÔNG dùng Markdown đậm **, KHÔNG mở đầu bằng câu giới thiệu) "
                        "và BẮT BUỘC dùng CHÍNH XÁC các con số tổng hợp ở cấp gốc của JSON "
                        "(unique_tracks, total_in, total_out, total_intrusions) — KHÔNG đếm lại mảng sample_events vì mảng đó chỉ là mẫu đại diện."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(fact_payload, ensure_ascii=False),
                },
            ],
            "temperature": 0.1,
            "max_tokens": 320,
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.provider_timeout_seconds,
                transport=self.transport,
                follow_redirects=False,
            ) as client:
                resp = await client.post(url, headers=headers, json=body)
            if resp.status_code != 200:
                return fallback, "deterministic"
            data = resp.json()
            result = data.get("result") if isinstance(data, dict) else None
            text = str((result or {}).get("response", "")).strip()
            if len(text) < 20:
                return fallback, "deterministic"
            # Kiểm tra khớp số liệu bắt buộc với ground-truth từ SQLite (chống LLM đọc nhầm sample_events)
            must_have_intrusions = metrics.get("total_intrusions", 0)
            if must_have_intrusions > 0 and str(must_have_intrusions) not in text:
                return fallback, "deterministic"
            return text, "cloudflare_ai"
        except Exception:
            return fallback, "deterministic"
