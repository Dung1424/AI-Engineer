"""Trình tạo 3 video mẫu CCTV chuẩn H.264 (Cửa hàng, Bãi xe, Kho hàng) để kiểm thử ngay không cần camera thật."""

import tempfile
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np

from video_analytics.providers.video_io import extract_poster_frame, transcode_to_h264_mp4

SAMPLE_SPECS = [
    {
        "id": "VID-RETAIL-01",
        "filename": "retail-store.mp4",
        "title": "Cửa hàng bán lẻ — Đếm khách ra/vào & Quầy thu ngân cấm",
        "description": "4 lượt khách ra vào qua cửa chính (3 vào, 1 ra); có 1 người dừng lại lâu trong khu vực quầy thu ngân hạn chế và 1 người chỉ đi lướt qua nhanh (kiểm chứng lọc báo động giả).",
        "scenario_type": "retail",
        "default_rules": [
            {
                "id": "RULE-RET-LINE",
                "name": "Cửa ra vào chính",
                "rule_type": "tripwire_line",
                "points": [[0.42, 0.16], [0.42, 0.88]],
                "target_classes": ["person"],
                "min_dwell_sec": 0.0,
                "cooldown_sec": 3.0,
                "color": "#38bdf8",
            },
            {
                "id": "RULE-RET-ZONE",
                "name": "Quầy thu ngân (Vùng hạn chế)",
                "rule_type": "polygon_intrusion",
                "points": [[0.64, 0.22], [0.92, 0.22], [0.92, 0.72], [0.64, 0.72]],
                "target_classes": ["person"],
                "min_dwell_sec": 1.6,
                "cooldown_sec": 5.0,
                "color": "#ef4444",
            },
        ],
    },
    {
        "id": "VID-PARKING-02",
        "filename": "parking-gate.mp4",
        "title": "Cổng bãi xe — Đếm ô tô & xe vào/ra theo làn",
        "description": "Luồng xe di chuyển 2 chiều qua barie cổng bãi xe kết hợp giám sát khu vực đỗ cấm góc phải.",
        "scenario_type": "parking",
        "default_rules": [
            {
                "id": "RULE-PRK-LINE",
                "name": "Barie cổng bãi xe",
                "rule_type": "tripwire_line",
                "points": [[0.50, 0.14], [0.50, 0.90]],
                "target_classes": ["car", "person"],
                "min_dwell_sec": 0.0,
                "cooldown_sec": 3.0,
                "color": "#22c55e",
            },
            {
                "id": "RULE-PRK-ZONE",
                "name": "Làn cứu hỏa cấm đỗ",
                "rule_type": "polygon_intrusion",
                "points": [[0.66, 0.56], [0.94, 0.56], [0.94, 0.90], [0.66, 0.90]],
                "target_classes": ["car", "person"],
                "min_dwell_sec": 1.5,
                "cooldown_sec": 5.0,
                "color": "#f97316",
            },
        ],
    },
    {
        "id": "VID-WAREHOUSE-03",
        "filename": "warehouse-rush.mp4",
        "title": "Kho hàng giờ cao điểm — Đa đối tượng cắt chéo & Khu vực xe nâng",
        "description": "Nhiều nhân sự đi ngược chiều nhau đồng thời kiểm chứng độ ổn định bám vết track_id và cảnh báo xâm nhập vùng nguy hiểm xe nâng.",
        "scenario_type": "warehouse",
        "default_rules": [
            {
                "id": "RULE-WH-LINE",
                "name": "Cổng xuất nhập kho",
                "rule_type": "tripwire_line",
                "points": [[0.36, 0.14], [0.36, 0.90]],
                "target_classes": ["person"],
                "min_dwell_sec": 0.0,
                "cooldown_sec": 3.0,
                "color": "#a855f7",
            },
            {
                "id": "RULE-WH-ZONE",
                "name": "Vùng nguy hiểm xe nâng",
                "rule_type": "polygon_intrusion",
                "points": [[0.55, 0.24], [0.88, 0.24], [0.88, 0.76], [0.55, 0.76]],
                "target_classes": ["person"],
                "min_dwell_sec": 1.4,
                "cooldown_sec": 4.5,
                "color": "#ef4444",
            },
        ],
    },
]


def _draw_cctv_background(width: int, height: int, scenario: str) -> np.ndarray:
    bg = np.full((height, width, 3), (36, 41, 52), dtype=np.uint8)
    # Lưới sàn phối cảnh CCTV
    for x in range(0, width, 64):
        cv2.line(bg, (x, 0), (x, height), (46, 52, 66), 1)
    for y in range(0, height, 54):
        cv2.line(bg, (0, y), (width, y), (46, 52, 66), 1)

    if scenario == "retail":
        # Kệ hàng & sàn cửa hàng sáng rõ
        cv2.rectangle(bg, (30, 30), (240, 120), (62, 74, 94), -1)
        cv2.rectangle(bg, (30, 380), (240, 470), (62, 74, 94), -1)
        cv2.rectangle(bg, (630, 130), (860, 360), (54, 48, 68), -1)
        cv2.putText(
            bg,
            "SHOP ENTRANCE CAM-01",
            (20, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (180, 196, 220),
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            bg,
            "CASHIER AREA",
            (665, 160),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (200, 165, 175),
            1,
            cv2.LINE_AA,
        )
    elif scenario == "parking":
        # Hai làn đường nhựa bãi xe + vạch phân làn
        cv2.rectangle(bg, (0, 80), (width, 260), (50, 54, 62), -1)
        cv2.rectangle(bg, (0, 290), (width, 460), (45, 49, 57), -1)
        for x in range(20, width, 70):
            cv2.rectangle(bg, (x, 268), (x + 36, 278), (210, 210, 210), -1)
        cv2.putText(
            bg,
            "PARKING GATE CAM-02",
            (20, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (180, 220, 195),
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            bg,
            "NO PARKING",
            (665, 345),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (180, 180, 230),
            1,
            cv2.LINE_AA,
        )
    else:
        # Lối đi kho hàng
        cv2.rectangle(bg, (20, 24), (220, 96), (72, 64, 54), -1)
        cv2.rectangle(bg, (20, 410), (220, 485), (72, 64, 54), -1)
        cv2.rectangle(bg, (540, 135), (840, 395), (60, 52, 46), -1)
        cv2.putText(
            bg,
            "WAREHOUSE DOCK CAM-03",
            (20, 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (215, 200, 175),
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            bg,
            "FORKLIFT DANGER ZONE",
            (560, 165),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (195, 175, 235),
            1,
            cv2.LINE_AA,
        )
    return bg


def _draw_person(frame: np.ndarray, cx: int, cy: int, shirt_bgr: Tuple[int, int, int]):
    """Vẽ hình người rõ ràng có đầu, thân và chân để tracker bám ổn định."""
    # Bóng dưới chân
    cv2.ellipse(frame, (cx, cy + 44), (20, 8), 0, 0, 360, (22, 26, 32), -1)
    # Chân
    cv2.rectangle(frame, (cx - 12, cy + 12), (cx - 2, cy + 42), (40, 50, 70), -1)
    cv2.rectangle(frame, (cx + 2, cy + 12), (cx + 12, cy + 42), (40, 50, 70), -1)
    # Thân áo
    cv2.rectangle(frame, (cx - 17, cy - 20), (cx + 17, cy + 16), shirt_bgr, -1)
    cv2.rectangle(frame, (cx - 17, cy - 20), (cx + 17, cy + 16), (235, 240, 248), 1)
    # Đầu
    cv2.circle(frame, (cx, cy - 32), 11, (190, 210, 235), -1)


def _draw_car(frame: np.ndarray, cx: int, cy: int, body_bgr: Tuple[int, int, int]):
    """Vẽ ô tô nhìn từ camera trên cao."""
    cv2.rectangle(frame, (cx - 58, cy - 26), (cx + 58, cy + 26), body_bgr, -1)
    cv2.rectangle(frame, (cx - 58, cy - 26), (cx + 58, cy + 26), (240, 245, 255), 2)
    # Kính lái & kính sau
    cv2.rectangle(frame, (cx - 28, cy - 20), (cx + 24, cy + 20), (90, 115, 138), -1)
    # Đèn xe
    cv2.rectangle(frame, (cx + 50, cy - 20), (cx + 58, cy - 10), (180, 245, 255), -1)
    cv2.rectangle(frame, (cx + 50, cy + 10), (cx + 58, cy + 20), (180, 245, 255), -1)


def _interp_path(waypoints: List[Tuple[float, float, float]], t: float):
    """Nội suy vị trí (x, y) theo thời gian t (giây); trả None nếu đối tượng chưa xuất hiện hoặc đã rời khung."""
    if t < waypoints[0][0] or t > waypoints[-1][0]:
        return None
    for idx in range(len(waypoints) - 1):
        t0, x0, y0 = waypoints[idx]
        t1, x1, y1 = waypoints[idx + 1]
        if t0 <= t <= t1:
            ratio = (t - t0) / max(1e-6, t1 - t0)
            return (x0 + (x1 - x0) * ratio, y0 + (y1 - y0) * ratio)
    return None


def _scenario_actors(scenario: str) -> List[dict]:
    if scenario == "retail":
        return [
            # Người 1: đi vào qua vạch -> đứng lâu ở quầy thu ngân (xâm nhập thật ~2.8s) -> đi ra
            {
                "kind": "person",
                "color": (235, 165, 65),
                "path": [
                    (0.5, 90, 250),
                    (2.4, 480, 250),
                    (3.4, 710, 250),
                    (6.5, 725, 260),
                    (9.0, 220, 340),
                ],
            },
            # Người 2: đi vào qua cửa, mua hàng bên ngoài vùng cấm (không báo động)
            {
                "kind": "person",
                "color": (120, 215, 130),
                "path": [(1.6, 110, 410), (4.6, 520, 420), (7.8, 560, 445)],
            },
            # Người 3: đi lướt nhanh mép quầy (< 0.8s) để kiểm chứng Dwell Time lọc báo động giả
            {
                "kind": "person",
                "color": (195, 145, 245),
                "path": [(4.8, 120, 180), (6.6, 650, 175), (7.3, 720, 170), (9.6, 520, 460)],
            },
        ]
    if scenario == "parking":
        return [
            # Xe 1: đi vào qua barie
            {
                "kind": "car",
                "color": (220, 130, 60),
                "path": [(0.4, 90, 170), (4.8, 860, 170)],
            },
            # Xe 2: đi ra qua barie ngược chiều
            {
                "kind": "car",
                "color": (90, 195, 140),
                "path": [(2.2, 860, 375), (6.6, 90, 375)],
            },
            # Xe 3: đi vào rồi dừng đỗ sai ở làn cứu hỏa góc phải (~3s -> cảnh báo!)
            {
                "kind": "car",
                "color": (85, 110, 235),
                "path": [(3.2, 110, 375), (5.8, 760, 385), (9.5, 765, 388)],
            },
        ]
    # warehouse
    return [
        {
            "kind": "person",
            "color": (90, 190, 245),
            "path": [(0.4, 90, 240), (2.5, 650, 250), (5.6, 670, 265), (8.8, 860, 260)],
        },
        {
            "kind": "person",
            "color": (130, 230, 160),
            "path": [(1.2, 850, 360), (4.8, 120, 355)],
        },
        {
            "kind": "person",
            "color": (245, 135, 175),
            "path": [(4.0, 100, 440), (6.5, 580, 320), (9.4, 620, 310)],
        },
    ]


def ensure_sample_videos(samples_dir: Path) -> List[dict]:
    """Đảm bảo 3 video mẫu H.264 + ảnh poster đã sẵn sàng trên đĩa."""
    samples_dir.mkdir(parents=True, exist_ok=True)
    width, height, fps, duration = 960, 540, 15, 10.0
    total_frames = int(fps * duration)
    generated = []

    for spec in SAMPLE_SPECS:
        mp4_path = samples_dir / spec["filename"]
        poster_path = samples_dir / f"{spec['id']}_poster.jpg"
        if not mp4_path.is_file() or mp4_path.stat().st_size < 5000:
            bg = _draw_cctv_background(width, height, spec["scenario_type"])
            actors = _scenario_actors(spec["scenario_type"])
            with tempfile.TemporaryDirectory() as tmpdir:
                raw_path = Path(tmpdir) / "raw.mp4"
                writer = cv2.VideoWriter(
                    str(raw_path),
                    cv2.VideoWriter_fourcc(*"mp4v"),
                    float(fps),
                    (width, height),
                )
                for idx in range(total_frames):
                    t = idx / float(fps)
                    frame = bg.copy()
                    for actor in actors:
                        pos = _interp_path(actor["path"], t)
                        if pos is None:
                            continue
                        cx, cy = int(round(pos[0])), int(round(pos[1]))
                        if actor["kind"] == "car":
                            _draw_car(frame, cx, cy, actor["color"])
                        else:
                            _draw_person(frame, cx, cy, actor["color"])
                    writer.write(frame)
                writer.release()
                transcode_to_h264_mp4(raw_path, mp4_path)

        if not poster_path.is_file():
            extract_poster_frame(mp4_path, poster_path)

        generated.append(
            {
                **spec,
                "source_path": str(mp4_path),
                "poster_path": str(poster_path),
                "width": width,
                "height": height,
                "fps": float(fps),
                "duration_sec": duration,
                "frame_count": total_frames,
            }
        )
    return generated
