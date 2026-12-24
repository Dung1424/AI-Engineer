"""Xử lý đọc/ghi video chuẩn trình duyệt (OpenCV + FFmpeg H.264), vẽ overlay AI và chụp ảnh cắt bằng chứng."""

import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Set, Tuple

import cv2
import numpy as np

from video_analytics.domain.geometry import denormalize_points, tripwire_in_normal
from video_analytics.domain.rules import TrackedDetection, TrackMemory

# 15 cặp xương kết nối chuẩn COCO-17 cho vẽ khung xương YOLO11-Pose
COCO_SKELETON_EDGES = (
    (0, 1), (0, 2), (1, 3), (2, 4),
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
    (5, 11), (6, 12), (11, 12),
    (11, 13), (13, 15), (12, 14), (14, 16),
)


def _draw_pose_skeleton(
    img: np.ndarray,
    keypoints: List[Tuple[float, float, float]],
    bone_bgr: Tuple[int, int, int],
    joint_bgr: Tuple[int, int, int],
    min_conf: float = 0.25,
) -> None:
    if len(keypoints) < 17:
        return
    for i1, i2 in COCO_SKELETON_EDGES:
        x1, y1, c1 = keypoints[i1]
        x2, y2, c2 = keypoints[i2]
        if c1 >= min_conf and c2 >= min_conf and (x1 > 0 or y1 > 0) and (x2 > 0 or y2 > 0):
            cv2.line(
                img,
                (int(round(x1)), int(round(y1))),
                (int(round(x2)), int(round(y2))),
                bone_bgr,
                2,
                cv2.LINE_AA,
            )
    for x, y, c in keypoints:
        if c >= min_conf and (x > 0 or y > 0):
            cv2.circle(img, (int(round(x)), int(round(y))), 3, joint_bgr, -1, cv2.LINE_AA)


def hex_to_bgr(hex_color: str) -> Tuple[int, int, int]:
    cleaned = hex_color.lstrip("#")
    if len(cleaned) != 6:
        return (68, 68, 239)
    r = int(cleaned[0:2], 16)
    g = int(cleaned[2:4], 16)
    b = int(cleaned[4:6], 16)
    return (b, g, r)


def probe_video_metadata(video_path: Path) -> dict:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Không mở được file video: {video_path.name}")
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 15.0)
    if fps <= 0.1 or fps > 120.0:
        fps = 15.0
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if frame_count <= 0:
        count = 0
        while True:
            ok, _ = cap.read()
            if not ok:
                break
            count += 1
        frame_count = count
    duration_sec = round(frame_count / fps, 2) if frame_count > 0 else 0.0
    cap.release()
    return {
        "width": width,
        "height": height,
        "fps": round(fps, 2),
        "frame_count": frame_count,
        "duration_sec": duration_sec,
    }


def extract_poster_frame(video_path: Path, output_jpg: Path) -> Path:
    """Trích ảnh đại diện (frame đầu sáng rõ) để làm nền Canvas vẽ Vùng cấm & Vạch đếm."""
    cap = cv2.VideoCapture(str(video_path))
    ok, frame = cap.read()
    # Thử tiến tới giây 0.5 để tránh khung hình đen đầu video thật
    for _ in range(5):
        ok2, f2 = cap.read()
        if ok2 and f2 is not None and float(np.mean(f2)) > 15.0:
            frame = f2
            ok = True
            break
    cap.release()
    output_jpg.parent.mkdir(parents=True, exist_ok=True)
    if ok and frame is not None:
        cv2.imwrite(str(output_jpg), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    return output_jpg


def save_event_snapshot(
    frame: np.ndarray,
    bbox: Tuple[float, float, float, float],
    output_jpg: Path,
    label: str,
    highlight_bgr: Tuple[int, int, int] = (68, 68, 239),
) -> Path:
    """Lưu ảnh bằng chứng có đóng khung nổi bật đối tượng vi phạm để nhân viên đối chiếu nhanh."""
    canvas = frame.copy()
    x1, y1, x2, y2 = [int(round(v)) for v in bbox]
    cv2.rectangle(canvas, (x1, y1), (x2, y2), highlight_bgr, 3)
    cv2.rectangle(
        canvas, (x1, max(0, y1 - 26)), (min(canvas.shape[1], x1 + 260), y1), highlight_bgr, -1
    )
    cv2.putText(
        canvas,
        label[:34],
        (x1 + 6, max(18, y1 - 7)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )
    output_jpg.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_jpg), canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 86])
    return output_jpg


def _draw_pill_text(
    img: np.ndarray,
    text: str,
    org: Tuple[int, int],
    bg_bgr: Tuple[int, int, int],
    fg_bgr: Tuple[int, int, int] = (255, 255, 255),
    scale: float = 0.48,
    thickness: int = 1,
    pad_x: int = 5,
    pad_y: int = 4,
) -> None:
    (tw, th), baseline = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    h, w = img.shape[:2]
    x = max(2, min(w - tw - pad_x * 2 - 2, org[0]))
    y = max(th + pad_y + 2, min(h - baseline - pad_y - 2, org[1]))
    cv2.rectangle(
        img,
        (x - pad_x, y - th - pad_y),
        (x + tw + pad_x, y + baseline + pad_y - 1),
        bg_bgr,
        -1,
    )
    cv2.putText(
        img,
        text,
        (x, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        fg_bgr,
        thickness,
        cv2.LINE_AA,
    )


def draw_analytics_overlay(
    frame: np.ndarray,
    rules: List[dict],
    detections: List[TrackedDetection],
    tracks: Dict[int, TrackMemory],
    active_intruders: Set[int],
    line_counts: Dict[str, Dict[str, int]],
    intrusion_counts: Dict[str, int],
    timestamp_sec: float,
    confirmed_tracks_count: int = 0,
    focus_crop_box: Tuple[int, int, int, int] | None = None,
    active_speeders: Set[int] | None = None,
    speed_counts: Dict[str, int] | None = None,
    active_fallers: Set[int] | None = None,
    fall_counts: Dict[str, int] | None = None,
    emotion_alert_counts: Dict[str, int] | None = None,
) -> np.ndarray:
    """Vẽ vùng cấm mờ, vùng đo tốc độ Homography, vùng giám sát té ngã, khung xương 17 khớp và HUD góc trên."""
    out = frame.copy()
    h, w = out.shape[:2]
    compact_mode = len(detections) >= 12
    speeders = active_speeders or set()
    spd_counts = speed_counts or {}
    fallers = active_fallers or set()
    fl_counts = fall_counts or {}
    emo_counts = emotion_alert_counts or {}

    # Vẽ đường biên mờ nhẹ của vùng Detection Focus Crop (nếu đang bật zoom vùng luật)
    if focus_crop_box is not None:
        cx1, cy1, cx2, cy2 = focus_crop_box
        cv2.rectangle(out, (cx1, cy1), (cx2 - 1, cy2 - 1), (248, 189, 56), 1, cv2.LINE_AA)
        _draw_pill_text(
            out,
            "AI FOCUS ROI",
            (cx1 + 8, max(54, cy1 + 18)),
            bg_bgr=(15, 23, 42),
            fg_bgr=(186, 230, 253),
            scale=0.38,
            thickness=1,
            pad_x=4,
            pad_y=2,
        )

    # 1. Vẽ vùng cấm (polygon bán trong suốt) & vạch đếm (tripwire có mũi tên chỉ hướng IN)
    overlay = out.copy()
    for rule in rules:
        if not rule.get("enabled", True):
            continue
        bgr = hex_to_bgr(rule.get("color", "#ef4444"))
        pts = denormalize_points(rule["points"], w, h)
        if rule["rule_type"] == "polygon_intrusion" and len(pts) >= 3:
            poly = np.array(pts, dtype=np.int32)
            cv2.fillPoly(overlay, [poly], bgr)
            cv2.polylines(out, [poly], True, bgr, 2, cv2.LINE_AA)
            min_x = min(p[0] for p in pts)
            min_y = min(p[1] for p in pts)
            alerts = intrusion_counts.get(rule["id"], 0)
            _draw_pill_text(
                out,
                f"ZONE ({alerts})",
                (min_x + 10, min_y + 22),
                bg_bgr=(15, 23, 42),
                fg_bgr=(255, 255, 255),
                scale=0.50,
                thickness=1,
            )
        elif rule["rule_type"] == "speed_zone" and len(pts) == 4:
            poly = np.array(pts, dtype=np.int32)
            cv2.fillPoly(overlay, [poly], bgr)
            cv2.polylines(out, [poly], True, bgr, 2, cv2.LINE_AA)
            for idx_pt, pt in enumerate(pts):
                cv2.circle(out, pt, 4, bgr, -1)
                cv2.putText(
                    out,
                    str(idx_pt + 1),
                    (pt[0] + 5, max(16, pt[1] - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
            min_x = min(p[0] for p in pts)
            min_y = min(p[1] for p in pts)
            limit = int(round(float(rule.get("speed_limit_kmh", 60.0))))
            over_cnt = spd_counts.get(rule["id"], 0)
            _draw_pill_text(
                out,
                f"SPEED <= {limit} km/h (OVER:{over_cnt})",
                (min_x + 10, max(56, min_y + 22)),
                bg_bgr=(15, 23, 42),
                fg_bgr=(253, 230, 138),
                scale=0.46,
                thickness=1,
            )
        elif rule["rule_type"] == "fall_zone" and len(pts) >= 3:
            poly = np.array(pts, dtype=np.int32)
            cv2.fillPoly(overlay, [poly], bgr)
            cv2.polylines(out, [poly], True, bgr, 2, cv2.LINE_AA)
            min_x = min(p[0] for p in pts)
            min_y = min(p[1] for p in pts)
            fl_cnt = fl_counts.get(rule["id"], 0)
            _draw_pill_text(
                out,
                f"FALL MONITOR ({fl_cnt})",
                (min_x + 10, max(56, min_y + 22)),
                bg_bgr=(15, 23, 42),
                fg_bgr=(254, 205, 211),
                scale=0.46,
                thickness=1,
            )
        elif rule["rule_type"] == "face_zone" and len(pts) >= 3:
            poly = np.array(pts, dtype=np.int32)
            cv2.polylines(out, [poly], True, bgr, 2, cv2.LINE_AA)
            min_x = min(p[0] for p in pts)
            min_y = min(p[1] for p in pts)
            _draw_pill_text(
                out,
                "FACE EMOTION & AGE ZONE",
                (min_x + 10, max(56, min_y + 22)),
                bg_bgr=(15, 23, 42),
                fg_bgr=(233, 213, 255),
                scale=0.44,
                thickness=1,
            )
        elif rule["rule_type"] == "tripwire_line" and len(pts) == 2:
            cv2.line(out, pts[0], pts[1], bgr, 3, cv2.LINE_AA)
            cv2.circle(out, pts[0], 5, bgr, -1)
            cv2.circle(out, pts[1], 5, bgr, -1)
            mx = (pts[0][0] + pts[1][0]) // 2
            my = (pts[0][1] + pts[1][1]) // 2
            # Vẽ mũi tên pháp tuyến chỉ đúng chiều IN của vạch đếm
            nx, ny = tripwire_in_normal(
                (float(pts[0][0]), float(pts[0][1])),
                (float(pts[1][0]), float(pts[1][1])),
            )
            arrow_len = max(28, min(46, int(min(w, h) * 0.07)))
            in_tip = (int(round(mx + nx * arrow_len)), int(round(my + ny * arrow_len)))
            out_tip = (int(round(mx - nx * (arrow_len * 0.65))), int(round(my - ny * (arrow_len * 0.65))))
            cv2.arrowedLine(out, (mx, my), in_tip, (80, 230, 140), 2, cv2.LINE_AA, tipLength=0.35)
            _draw_pill_text(
                out,
                "IN",
                (in_tip[0] - 8, in_tip[1] + 4),
                bg_bgr=(20, 83, 45),
                fg_bgr=(187, 247, 208),
                scale=0.42,
                thickness=1,
                pad_x=3,
                pad_y=2,
            )
            _draw_pill_text(
                out,
                "OUT",
                (out_tip[0] - 12, out_tip[1] + 4),
                bg_bgr=(30, 41, 59),
                fg_bgr=(203, 213, 225),
                scale=0.38,
                thickness=1,
                pad_x=3,
                pad_y=2,
            )
            cnt = line_counts.get(rule["id"], {"in": 0, "out": 0})
            _draw_pill_text(
                out,
                f"IN:{cnt['in']}  OUT:{cnt['out']}",
                (mx - 58, my - 12),
                bg_bgr=(15, 23, 42),
                fg_bgr=(248, 250, 252),
                scale=0.52,
                thickness=1,
            )

    cv2.addWeighted(overlay, 0.20, out, 0.80, 0, out)

    # 2. Vẽ quỹ đạo (trails), khung xương 17 khớp (nếu có), khuôn mặt (tuổi + cảm xúc) & bounding box gọn
    emo_ascii_map = {
        "happiness": "Happy",
        "neutral": "Neutral",
        "surprise": "Surprise",
        "sadness": "Sad",
        "anger": "Angry",
        "fear": "Fear",
        "disgust": "Disgust",
        "contempt": "Upset",
    }
    for det in detections:
        mem = tracks.get(det.track_id)
        stable_cls = mem.object_class if mem else det.object_class
        cur_spd = mem.current_speed_kmh if mem else 0.0
        cur_angle = mem.current_torso_angle if mem else 0.0
        is_fallen_now = mem.is_fallen_now if mem else False
        is_faller = det.track_id in fallers
        is_intruder = det.track_id in active_intruders
        is_speeder = det.track_id in speeders
        is_alert = is_faller or is_intruder or is_speeder
        fmeta = mem.face_meta() if mem else {}
        is_face = bool(det.face_attrs)
        face_sent = (det.face_attrs or {}).get("sentiment", "neutral")

        if is_faller:
            box_bgr = (48, 48, 248)
        elif is_intruder:
            box_bgr = (60, 60, 245)
        elif is_speeder:
            box_bgr = (20, 125, 245)
        elif is_fallen_now:
            box_bgr = (30, 165, 245)
        elif is_face:
            if face_sent == "positive":
                box_bgr = (80, 215, 115)
            elif face_sent == "negative":
                box_bgr = (40, 110, 245)
            else:
                box_bgr = (240, 185, 65)
        else:
            box_bgr = (80, 210, 120)

        if det.keypoints:
            bone_bgr = (55, 55, 255) if (is_faller or is_fallen_now) else (245, 210, 65)
            joint_bgr = (255, 255, 255)
            _draw_pose_skeleton(out, det.keypoints, bone_bgr=bone_bgr, joint_bgr=joint_bgr)

        x1, y1, x2, y2 = [int(round(v)) for v in det.bbox]
        cv2.rectangle(out, (x1, y1), (x2, y2), box_bgr, 2)

        spd_suffix = f" {int(round(cur_spd))}km/h" if cur_spd >= 1.0 else ""
        if is_face:
            gen_code = (
                "M"
                if fmeta.get("gender") == "male"
                else ("F" if fmeta.get("gender") == "female" else "")
            )
            age_n = int(round(fmeta.get("estimated_age") or (det.face_attrs or {}).get("age") or 0))
            age_part = f"~{age_n}y" if age_n > 0 else ""
            emo_key = (det.face_attrs or {}).get("emotion") or fmeta.get("dominant_emotion") or "neutral"
            emo_txt = emo_ascii_map.get(emo_key, emo_key)
            tag = f"#{det.track_id} {gen_code} {age_part} {emo_txt}".replace("  ", " ").strip()
            font_scale = 0.43 if not compact_mode else 0.38
        elif compact_mode:
            tag = (
                f"!#{det.track_id}{spd_suffix}"
                if is_alert
                else f"#{det.track_id}{spd_suffix}"
            )
            font_scale = 0.40
        else:
            if is_faller:
                tag = f"FALL ALERT #{det.track_id} ({int(round(cur_angle))} deg)"
            elif det.keypoints and is_fallen_now:
                tag = f"LYING #{det.track_id} ({int(round(cur_angle))} deg)"
            elif det.keypoints:
                tag = f"#{det.track_id} upright {int(round(cur_angle))} deg"
            elif is_speeder:
                tag = f"FAST #{det.track_id} {int(round(cur_spd))} km/h"
            elif is_intruder:
                tag = f"ALERT #{det.track_id} {stable_cls}{spd_suffix}"
            elif spd_suffix:
                tag = f"#{det.track_id} {stable_cls} {int(round(cur_spd))} km/h"
            else:
                tag = f"#{det.track_id} {stable_cls} {det.confidence:.2f}"
            font_scale = 0.45

        _draw_pill_text(
            out,
            tag,
            (x1 + 2, max(16, y1 - 4)),
            bg_bgr=box_bgr,
            fg_bgr=(255, 255, 255)
            if (is_alert or is_fallen_now or (is_face and face_sent == "negative"))
            else (15, 23, 42),
            scale=font_scale,
            thickness=1,
            pad_x=3,
            pad_y=2,
        )

        if mem and len(mem.trail_pixels) >= 2:
            trail_arr = np.array(mem.trail_pixels, dtype=np.int32)
            cv2.polylines(out, [trail_arr], False, box_bgr, 2, cv2.LINE_AA)
            cv2.circle(out, mem.trail_pixels[-1], 3, (255, 255, 255), -1)

    # 3. Thanh HUD tóm tắt góc trên trái
    total_in = sum(v["in"] for v in line_counts.values())
    total_out = sum(v["out"] for v in line_counts.values())
    total_al = sum(intrusion_counts.values())
    total_spd_over = sum(spd_counts.values())
    total_fl = sum(fl_counts.values())
    total_emo_al = sum(emo_counts.values())
    shown_tracks = confirmed_tracks_count if confirmed_tracks_count > 0 else len(tracks)
    spd_part = f" | OVER_SPD:{total_spd_over}" if spd_counts else ""
    fall_part = f" | FALLS:{total_fl}" if fl_counts else ""
    emo_part = f" | EMO_ALERTS:{total_emo_al}" if emo_counts else ""
    hud_text = (
        f"MAY VISION | t={timestamp_sec:05.1f}s | Tracks:{shown_tracks} | "
        f"IN:{total_in} OUT:{total_out} | ALERTS:{total_al}{spd_part}{fall_part}{emo_part}"
    )
    _draw_pill_text(
        out,
        hud_text,
        (18, 30),
        bg_bgr=(15, 23, 42),
        fg_bgr=(241, 245, 249),
        scale=0.52,
        thickness=1,
        pad_x=8,
        pad_y=7,
    )
    return out


def transcode_to_h264_mp4(raw_mp4: Path, target_mp4: Path) -> Path:
    """Chuyển video OpenCV sang H.264 + yuv420p + faststart bằng FFmpeg để Chrome/Safari phát mượt 100%."""
    ffmpeg = shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").is_file() else None
    )
    target_mp4.parent.mkdir(parents=True, exist_ok=True)
    if not ffmpeg:
        shutil.copyfile(raw_mp4, target_mp4)
        return target_mp4
    proc = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(raw_mp4),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-crf",
            "24",
            "-movflags",
            "+faststart",
            str(target_mp4),
        ],
        capture_output=True,
    )
    if proc.returncode == 0 and target_mp4.is_file() and target_mp4.stat().st_size > 1000:
        return target_mp4
    shutil.copyfile(raw_mp4, target_mp4)
    return target_mp4
