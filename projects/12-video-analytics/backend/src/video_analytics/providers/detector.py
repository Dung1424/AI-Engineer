"""Bộ phát hiện & bám vết đối tượng: YOLO11s/m + VelocityHybridTracker (xe chạy nhanh), ByteTrack và Motion Tracker."""

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from video_analytics.domain.geometry import compute_iou
from video_analytics.domain.rules import TrackedDetection
from video_analytics.domain.schemas import ALLOWED_CLASSES, get_profile_spec

try:
    import lap
except Exception:
    lap = None

try:
    import torch
    from ultralytics import YOLO

    ULTRALYTICS_AVAILABLE = True
except Exception:
    torch = None
    YOLO = None
    ULTRALYTICS_AVAILABLE = False

# Map tên lớp COCO sang danh mục chuẩn của Mây Vision
COCO_CLASS_MAP = {
    "person": "person",
    "bicycle": "bicycle",
    "car": "car",
    "motorcycle": "motorcycle",
    "bus": "bus",
    "truck": "truck",
    "backpack": "backpack",
}

# Nhóm lớp tương thích khi bám vết (tránh đổi ID khi xe hơi/xe tải/xe buýt nhấp nháy giữa 2 khung)
CLASS_TRACK_GROUP = {
    "person": "person",
    "car": "four_wheeler",
    "truck": "four_wheeler",
    "bus": "four_wheeler",
    "motorcycle": "two_wheeler",
    "bicycle": "two_wheeler",
    "backpack": "backpack",
}

# Chỉ số lớp COCO tương ứng để lọc ngay ở tầng YOLO + Tracker
COCO_TARGET_CLASS_IDS = [0, 1, 2, 3, 5, 7, 24]
TRACKER_CONFIG_PATH = Path(__file__).resolve().parent / "bytetrack_cctv.yaml"


def detect_compute_device() -> str:
    """Tự động chọn GPU Apple Silicon (MPS) hoặc NVIDIA (CUDA) nếu có, fallback an toàn về CPU."""
    if torch is None:
        return "cpu"
    try:
        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


def compute_focus_crop(
    rules: List[dict], width: int, height: int
) -> Optional[Tuple[int, int, int, int]]:
    """
    Tính vùng cắt tập trung (Detection Focus Crop) bao quanh các luật ROI/Tripwire kèm biên tiếp cận rộng.
    Chỉ kích hoạt khi vùng cắt nhỏ hơn 78% diện tích khung hình để bỏ bầu trời/nhà thừa và phóng to xe/người cho YOLO.
    """
    pts: List[Tuple[float, float]] = []
    for r in rules:
        if not r.get("enabled", True):
            continue
        for p in r.get("points") or []:
            pts.append((float(p[0]), float(p[1])))
    if not pts or width < 320 or height < 220:
        return None

    min_x = min(p[0] for p in pts)
    max_x = max(p[0] for p in pts)
    min_y = min(p[1] for p in pts)
    max_y = max(p[1] for p in pts)

    # Biên tiếp cận rộng hơn ở phía trên để kịp bắt xe đang chạy từ xa tới vạch đếm
    nx1 = max(0.0, min_x - 0.16)
    nx2 = min(1.0, max_x + 0.16)
    ny1 = max(0.0, min_y - 0.28)
    ny2 = min(1.0, max_y + 0.24)

    cx1 = max(0, int(round(nx1 * width)) // 8 * 8)
    cy1 = max(0, int(round(ny1 * height)) // 8 * 8)
    cx2 = min(width, int(math.ceil((nx2 * width) / 8.0)) * 8)
    cy2 = min(height, int(math.ceil((ny2 * height) / 8.0)) * 8)

    cw, ch = cx2 - cx1, cy2 - cy1
    area_ratio = (cw * ch) / max(1.0, float(width * height))
    if cw < 320 or ch < 220 or area_ratio > 0.78:
        return None
    return (cx1, cy1, cx2, cy2)


@dataclass
class _HybridTrackState:
    track_id: int
    bbox: Tuple[float, float, float, float]
    object_class: str
    group: str
    confidence: float
    vx: float = 0.0
    vy: float = 0.0
    vw: float = 0.0
    vh: float = 0.0
    hits: int = 1
    missed: int = 0

    def predicted_bbox(self) -> Tuple[float, float, float, float]:
        x1, y1, x2, y2 = self.bbox
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        w, h = max(6.0, x2 - x1), max(6.0, y2 - y1)
        # Damping nhẹ nếu đang bị che khuất nhiều khung để hộp dự đoán không trôi ra ngoài khung
        damp = 0.85**self.missed
        steps = min(self.missed + 1, 4)
        pcx = cx + self.vx * steps * damp
        pcy = cy + self.vy * steps * damp
        pw = max(8.0, w + self.vw * min(steps, 2) * 0.45)
        ph = max(8.0, h + self.vh * min(steps, 2) * 0.45)
        return (pcx - pw / 2.0, pcy - ph / 2.0, pcx + pw / 2.0, pcy + ph / 2.0)

    def update(self, new_box: Tuple[float, float, float, float], obj_class: str, conf: float) -> None:
        ox1, oy1, ox2, oy2 = self.bbox
        ocx, ocy = (ox1 + ox2) / 2.0, (oy1 + oy2) / 2.0
        ow, oh = max(6.0, ox2 - ox1), max(6.0, oy2 - oy1)

        nx1, ny1, nx2, ny2 = new_box
        ncx, ncy = (nx1 + nx2) / 2.0, (ny1 + ny2) / 2.0
        nw, nh = max(6.0, nx2 - nx1), max(6.0, ny2 - ny1)

        dt = float(self.missed + 1)
        inst_vx = (ncx - ocx) / dt
        inst_vy = (ncy - ocy) / dt
        inst_vw = (nw - ow) / dt
        inst_vh = (nh - oh) / dt

        alpha = 0.55 if self.hits <= 2 else 0.42
        self.vx = (1.0 - alpha) * self.vx + alpha * inst_vx
        self.vy = (1.0 - alpha) * self.vy + alpha * inst_vy
        self.vw = (1.0 - alpha) * self.vw + alpha * inst_vw
        self.vh = (1.0 - alpha) * self.vh + alpha * inst_vh
        self.bbox = new_box
        self.object_class = obj_class
        self.confidence = conf
        self.hits += 1
        self.missed = 0


class VelocityHybridMatcher:
    """
    Bộ ghép vết 2 giai đoạn kết hợp IoU + Khoảng cách tâm theo vận tốc dự đoán (giải tối ưu Hungarian/lapjv).
    Khắc phục điểm yếu lớn nhất của ByteTrack thuần khi xe chạy rất nhanh (IoU = 0 giữa 2 khung liên tiếp).
    """

    def __init__(self, track_buffer: int = 36, max_dist_norm: float = 1.45):
        self.track_buffer = max(6, int(track_buffer))
        self.max_dist_norm = max(0.5, float(max_dist_norm))
        self._next_id = 1
        self._tracks: Dict[int, _HybridTrackState] = {}

    def reset(self) -> None:
        self._next_id = 1
        self._tracks.clear()

    @staticmethod
    def _solve_assignment(
        track_ids: List[int],
        dets: List[Tuple[Tuple[float, float, float, float], str, float]],
        tracks: Dict[int, _HybridTrackState],
        max_dist_norm: float,
        min_iou: float,
        max_area_ratio: float,
        cost_limit: float,
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        if not track_ids or not dets:
            return [], list(track_ids), list(range(len(dets)))

        n_t = len(track_ids)
        n_d = len(dets)
        large = 10.0
        cost = np.full((n_t, n_d), large, dtype=np.float64)

        for ti, tid in enumerate(track_ids):
            st = tracks[tid]
            pbox = st.predicted_bbox()
            pcx = (pbox[0] + pbox[2]) / 2.0
            pcy = (pbox[1] + pbox[3]) / 2.0
            pw = max(8.0, pbox[2] - pbox[0])
            ph = max(8.0, pbox[3] - pbox[1])
            pdiag = max(36.0, math.hypot(pw, ph))
            parea = max(1.0, pw * ph)

            for di, (dbox, dcls, _dconf) in enumerate(dets):
                if CLASS_TRACK_GROUP.get(dcls, dcls) != st.group:
                    continue
                iou = compute_iou(pbox, dbox)
                dcx = (dbox[0] + dbox[2]) / 2.0
                dcy = (dbox[1] + dbox[3]) / 2.0
                dw = max(6.0, dbox[2] - dbox[0])
                dh = max(6.0, dbox[3] - dbox[1])
                darea = max(1.0, dw * dh)
                dist_norm = math.hypot(dcx - pcx, dcy - pcy) / pdiag
                area_ratio = max(darea, parea) / max(1.0, min(darea, parea))

                if iou < min_iou and not (dist_norm <= max_dist_norm and area_ratio <= max_area_ratio):
                    continue

                c_val = (
                    0.48 * (1.0 - iou)
                    + 0.42 * min(1.0, dist_norm / max(0.5, max_dist_norm))
                    + 0.10 * min(1.0, (area_ratio - 1.0) / max(0.5, max_area_ratio - 1.0))
                )
                cost[ti, di] = c_val

        matches: List[Tuple[int, int]] = []
        matched_t = set()
        matched_d = set()

        if lap is not None:
            _, x_idx, _ = lap.lapjv(cost, extend_cost=True, cost_limit=cost_limit)
            for ti, di in enumerate(x_idx):
                if di >= 0 and cost[ti, di] <= cost_limit:
                    matches.append((track_ids[ti], int(di)))
                    matched_t.add(track_ids[ti])
                    matched_d.add(int(di))
        else:
            # Fallback tham lam nếu thiếu thư viện lap
            pairs = []
            for ti in range(n_t):
                for di in range(n_d):
                    if cost[ti, di] <= cost_limit:
                        pairs.append((cost[ti, di], ti, di))
            pairs.sort(key=lambda item: item[0])
            for _c, ti, di in pairs:
                tid = track_ids[ti]
                if tid in matched_t or di in matched_d:
                    continue
                matches.append((tid, di))
                matched_t.add(tid)
                matched_d.add(di)

        unmatched_t = [tid for tid in track_ids if tid not in matched_t]
        unmatched_d = [di for di in range(n_d) if di not in matched_d]
        return matches, unmatched_t, unmatched_d

    def update(
        self,
        raw_detections: List[Tuple[Tuple[float, float, float, float], str, float]],
        high_thresh: float = 0.28,
        low_thresh: float = 0.12,
    ) -> List[TrackedDetection]:
        high_dets = [d for d in raw_detections if d[2] >= high_thresh]
        low_dets = [d for d in raw_detections if low_thresh <= d[2] < high_thresh]

        active_ids = list(self._tracks.keys())
        matched_results: List[TrackedDetection] = []
        matched_track_ids = set()

        # Giai đoạn 1: Khớp hộp độ tin cậy cao với toàn bộ track đang sống (IoU + Vận tốc dự đoán)
        m1, unmatched_t1, unmatched_h = self._solve_assignment(
            track_ids=active_ids,
            dets=high_dets,
            tracks=self._tracks,
            max_dist_norm=self.max_dist_norm,
            min_iou=0.10,
            max_area_ratio=2.8,
            cost_limit=0.92,
        )
        for tid, di in m1:
            box, cls_name, conf = high_dets[di]
            self._tracks[tid].update(box, cls_name, conf)
            matched_track_ids.add(tid)
            matched_results.append(
                TrackedDetection(
                    track_id=tid,
                    object_class=cls_name,
                    confidence=round(conf, 3),
                    bbox=box,
                )
            )

        # Giai đoạn 2: Hồi phục các track vừa bị che khuất/bóng râm bằng hộp độ tin cậy thấp
        recoverable_t = [tid for tid in unmatched_t1 if self._tracks[tid].missed <= 8]
        m2, _unmatched_t2, _unmatched_l = self._solve_assignment(
            track_ids=recoverable_t,
            dets=low_dets,
            tracks=self._tracks,
            max_dist_norm=0.80,
            min_iou=0.18,
            max_area_ratio=2.2,
            cost_limit=0.85,
        )
        for tid, di in m2:
            box, cls_name, conf = low_dets[di]
            self._tracks[tid].update(box, cls_name, conf)
            matched_track_ids.add(tid)
            matched_results.append(
                TrackedDetection(
                    track_id=tid,
                    object_class=cls_name,
                    confidence=round(conf, 3),
                    bbox=box,
                )
            )

        # Tạo track mới ngay cho hộp độ tin cậy cao chưa khớp (không bị trễ 2 khung bỏ sót xe phóng nhanh)
        for di in unmatched_h:
            box, cls_name, conf = high_dets[di]
            tid = self._next_id
            self._next_id += 1
            self._tracks[tid] = _HybridTrackState(
                track_id=tid,
                bbox=box,
                object_class=cls_name,
                group=CLASS_TRACK_GROUP.get(cls_name, cls_name),
                confidence=conf,
            )
            matched_track_ids.add(tid)
            matched_results.append(
                TrackedDetection(
                    track_id=tid,
                    object_class=cls_name,
                    confidence=round(conf, 3),
                    bbox=box,
                )
            )

        # Cập nhật missed và dọn track quá hạn
        for tid in list(self._tracks.keys()):
            if tid not in matched_track_ids:
                self._tracks[tid].missed += 1
                if self._tracks[tid].missed > self.track_buffer:
                    del self._tracks[tid]

        return matched_results


class MotionCentroidTracker:
    """
    Bộ bám vết đa đối tượng tốc độ cao bằng so nền tham chiếu cố định + MOG2 + khớp IoU/Khoảng cách.
    Giữ ổn định cả đối tượng đứng yên lâu trong vùng cấm (không bị nuốt vào nền như MOG2 thuần).
    """

    def __init__(self, scenario_type: str = "retail"):
        self.scenario_type = scenario_type
        self._ref_bg: Optional[np.ndarray] = None
        self._next_id = 1
        self._active: Dict[int, dict] = {}
        self._frame_idx = 0

    def _infer_class(self, w: float, h: float) -> str:
        aspect = w / max(1.0, h)
        if self.scenario_type == "parking" and (aspect >= 1.25 or w * h >= 7200):
            return "car"
        if aspect >= 1.45 and w >= 70:
            return "car"
        return "person"

    def track_frame(
        self, frame: np.ndarray, confidence_threshold: float = 0.35
    ) -> List[TrackedDetection]:
        self._frame_idx += 1
        gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)
        if self._ref_bg is None:
            self._ref_bg = gray.copy()
            return []

        diff = cv2.absdiff(gray, self._ref_bg)
        _, fg = cv2.threshold(diff, 22, 255, cv2.THRESH_BINARY)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        cleaned = cv2.morphologyEx(fg, cv2.MORPH_OPEN, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel, iterations=2)
        contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        raw_boxes: List[Tuple[float, float, float, float, str, float]] = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < 650:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            if w < 18 or h < 22:
                continue
            cls_name = self._infer_class(float(w), float(h))
            conf = min(0.95, max(0.55, 0.62 + area / 18000.0))
            if conf >= confidence_threshold:
                raw_boxes.append((float(x), float(y), float(x + w), float(y + h), cls_name, conf))

        matched_tracks = set()
        results: List[TrackedDetection] = []

        # Ghép bằng IoU & khoảng cách tâm giữa các frame liên tiếp
        for x1, y1, x2, y2, cls_name, conf in raw_boxes:
            box = (x1, y1, x2, y2)
            cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            best_tid: Optional[int] = None
            best_score = -1.0

            for tid, state in self._active.items():
                if tid in matched_tracks:
                    continue
                iou = compute_iou(box, state["bbox"])
                px, py = state["center"]
                dist = ((cx - px) ** 2 + (cy - py) ** 2) ** 0.5
                if iou >= 0.12 or dist <= 88.0:
                    score = iou * 2.0 + max(0.0, 1.0 - dist / 120.0)
                    if score > best_score:
                        best_score = score
                        best_tid = tid

            if best_tid is None:
                best_tid = self._next_id
                self._next_id += 1

            matched_tracks.add(best_tid)
            self._active[best_tid] = {
                "bbox": box,
                "center": (cx, cy),
                "class": cls_name,
                "missed": 0,
            }
            results.append(
                TrackedDetection(
                    track_id=best_tid,
                    object_class=cls_name,
                    confidence=round(conf, 3),
                    bbox=box,
                )
            )

        # Tăng bộ đếm mất dấu và xóa track cũ quá 12 frame
        for tid in list(self._active.keys()):
            if tid not in matched_tracks:
                self._active[tid]["missed"] += 1
                if self._active[tid]["missed"] > 12:
                    del self._active[tid]

        return results


class YoloByteTrackProvider:
    """
    Bộ nhận diện & bám vết chuẩn thực tế dùng Ultralytics YOLO11s/m + VelocityHybridTracker / ByteTrack.
    Tự động tăng tốc GPU Apple Silicon (MPS) / CUDA khi khả dụng và cache weights vào runtime/models.
    """

    def __init__(self, settings):
        self.settings = settings
        self._models_dir = self.settings.runtime_path() / "models"
        self._models_dir.mkdir(parents=True, exist_ok=True)
        self._model_path = self._models_dir / self.settings.yolo_model
        self._device = detect_compute_device()

    def status(self) -> dict:
        return {
            "ultralytics_available": ULTRALYTICS_AVAILABLE,
            "yolo_model": self.settings.yolo_model,
            "available_models": [
                m
                for m in ("yolo11n.pt", "yolo11s.pt", "yolo11m.pt", "yolo11s-pose.pt")
                if (self._models_dir / m).is_file()
            ],
            "device": self._device,
            "weights_cached": self._model_path.is_file(),
            "engines": [
                "yolo_hybrid",
                "yolo_hybrid_m",
                "yolo_pose",
                "face_onnx",
                "yolo_bytetrack",
                "motion_tracker",
            ],
        }

    def create_live_face_session(self):
        """Khởi tạo phiên Webcam trực tiếp (YuNet + HSEmotion + Age/Gender ONNX trong RAM)."""
        from video_analytics.providers.face_analyzer import (
            FaceAnalyticsSession,
            LiveFaceStreamSession,
        )

        spec = get_profile_spec("face_analytics")
        face_dir = self._models_dir / "face"
        face_sess = FaceAnalyticsSession(
            models_dir=face_dir,
            matcher=VelocityHybridMatcher(
                track_buffer=int(spec["track_buffer"]),
                max_dist_norm=float(spec["max_dist_norm"]),
            ),
        )
        return LiveFaceStreamSession(face_sess)

    def create_session(
        self,
        engine: str,
        scenario_type: str = "custom",
        frame_width: int = 960,
        frame_height: int = 540,
        focus_crop_box: Optional[Tuple[int, int, int, int]] = None,
        profile_id: str = "mixed",
    ):
        if engine == "face_onnx":
            from video_analytics.providers.face_analyzer import FaceAnalyticsSession

            spec = get_profile_spec("face_analytics")
            face_dir = self._models_dir / "face"
            return (
                FaceAnalyticsSession(
                    models_dir=face_dir,
                    matcher=VelocityHybridMatcher(
                        track_buffer=int(spec["track_buffer"]),
                        max_dist_norm=float(spec["max_dist_norm"]),
                    ),
                ),
                "face_onnx",
            )

        if engine == "motion_tracker" or not ULTRALYTICS_AVAILABLE:
            return MotionCentroidTracker(scenario_type=scenario_type), "motion_tracker"

        try:
            spec = get_profile_spec(profile_id)
            if engine == "yolo_pose":
                pose_file = self._models_dir / "yolo11s-pose.pt"
                pose_model = YOLO(str(pose_file))
                return (
                    _YoloPoseSession(
                        model=pose_model,
                        device=self._device,
                        imgsz=640 if max(frame_width, frame_height) <= 760 else 960,
                        nms_iou=float(spec["nms_iou"]),
                        track_buffer=int(spec["track_buffer"]),
                        max_dist_norm=float(spec["max_dist_norm"]),
                    ),
                    "yolo_pose",
                )

            model_file = (
                self._models_dir / "yolo11m.pt" if engine == "yolo_hybrid_m" else self._model_path
            )
            model = YOLO(str(model_file))
            eff_w = (
                focus_crop_box[2] - focus_crop_box[0] if focus_crop_box else frame_width
            )
            eff_h = (
                focus_crop_box[3] - focus_crop_box[1] if focus_crop_box else frame_height
            )
            max_dim = max(eff_w, eff_h)
            if self._device in ("mps", "cuda"):
                use_hd = (max_dim >= 1200) or (spec.get("prefer_hd_imgsz") and max_dim >= 960)
                imgsz = 1280 if (use_hd and engine != "yolo_hybrid_m") else 960
            else:
                imgsz = 960

            coco_ids = list(spec["coco_class_ids"])
            allowed_set = set(spec["allowed_classes"])
            nms_iou = float(spec["nms_iou"])
            track_buffer = int(spec["track_buffer"])
            max_dist_norm = float(spec["max_dist_norm"])

            if engine in ("yolo_hybrid", "yolo_hybrid_m"):
                return (
                    _YoloHybridSession(
                        model=model,
                        device=self._device,
                        imgsz=imgsz,
                        crop_box=focus_crop_box,
                        coco_class_ids=coco_ids,
                        allowed_classes=allowed_set,
                        nms_iou=nms_iou,
                        track_buffer=track_buffer,
                        max_dist_norm=max_dist_norm,
                    ),
                    engine,
                )

            return (
                _YoloSession(
                    model=model,
                    device=self._device,
                    imgsz=imgsz,
                    tracker_cfg=str(TRACKER_CONFIG_PATH)
                    if TRACKER_CONFIG_PATH.is_file()
                    else "bytetrack.yaml",
                    crop_box=focus_crop_box,
                    coco_class_ids=coco_ids,
                    allowed_classes=allowed_set,
                    nms_iou=nms_iou,
                ),
                "yolo_bytetrack",
            )
        except Exception:
            # Fallback an toàn nếu máy đang mất mạng chưa tải được weights lần đầu
            return MotionCentroidTracker(scenario_type=scenario_type), "motion_tracker"


class _YoloHybridSession:
    """Phiên nhận diện YOLO + VelocityHybridMatcher tối ưu riêng theo từng chế độ (Giao thông / Con người / Hỗn hợp)."""

    def __init__(
        self,
        model,
        device: str = "cpu",
        imgsz: int = 960,
        crop_box: Optional[Tuple[int, int, int, int]] = None,
        coco_class_ids: Optional[List[int]] = None,
        allowed_classes: Optional[set] = None,
        nms_iou: float = 0.55,
        track_buffer: int = 36,
        max_dist_norm: float = 1.45,
    ):
        self.model = model
        self.device = device
        self.imgsz = imgsz
        self.crop_box = crop_box
        self.coco_class_ids = coco_class_ids or COCO_TARGET_CLASS_IDS
        self.allowed_classes = allowed_classes or set(ALLOWED_CLASSES)
        self.nms_iou = nms_iou
        self.matcher = VelocityHybridMatcher(
            track_buffer=track_buffer, max_dist_norm=max_dist_norm
        )

    def _predict(self, img: np.ndarray, infer_conf: float, device: str):
        return self.model.predict(
            img,
            conf=infer_conf,
            iou=self.nms_iou,
            imgsz=self.imgsz,
            classes=self.coco_class_ids,
            device=device,
            verbose=False,
        )

    def track_frame(
        self, frame: np.ndarray, confidence_threshold: float = 0.28
    ) -> List[TrackedDetection]:
        ox, oy = 0, 0
        infer_img = frame
        if self.crop_box is not None:
            cx1, cy1, cx2, cy2 = self.crop_box
            infer_img = frame[cy1:cy2, cx1:cx2]
            ox, oy = cx1, cy1

        low_thresh = max(0.12, min(0.16, confidence_threshold * 0.5))
        try:
            res_list = self._predict(infer_img, low_thresh, self.device)
        except Exception:
            if self.device != "cpu":
                self.device = "cpu"
                self.imgsz = min(self.imgsz, 960)
                res_list = self._predict(infer_img, low_thresh, "cpu")
            else:
                raise

        raw_dets: List[Tuple[Tuple[float, float, float, float], str, float]] = []
        if res_list and res_list[0].boxes is not None and len(res_list[0].boxes) > 0:
            res = res_list[0]
            names = res.names or {}
            xyxy = res.boxes.xyxy.cpu().numpy()
            confs = res.boxes.conf.cpu().numpy()
            clss = res.boxes.cls.cpu().numpy().astype(int)
            for box, conf, cls_idx in zip(xyxy, confs, clss):
                raw_name = str(names.get(int(cls_idx), "")).lower()
                mapped = COCO_CLASS_MAP.get(raw_name)
                if not mapped or mapped not in self.allowed_classes:
                    continue
                raw_dets.append(
                    (
                        (
                            float(box[0]) + ox,
                            float(box[1]) + oy,
                            float(box[2]) + ox,
                            float(box[3]) + oy,
                        ),
                        mapped,
                        float(conf),
                    )
                )

        return self.matcher.update(
            raw_detections=raw_dets,
            high_thresh=max(0.20, confidence_threshold),
            low_thresh=low_thresh,
        )


class _YoloPoseSession:
    """Phiên nhận diện khung xương 17 khớp (YOLO11s-Pose) + VelocityHybridMatcher cho giám sát té ngã & bất động."""

    def __init__(
        self,
        model,
        device: str = "cpu",
        imgsz: int = 640,
        nms_iou: float = 0.60,
        track_buffer: int = 60,
        max_dist_norm: float = 1.0,
    ):
        self.model = model
        self.device = device
        self.imgsz = imgsz
        self.nms_iou = nms_iou
        self.matcher = VelocityHybridMatcher(
            track_buffer=track_buffer, max_dist_norm=max_dist_norm
        )

    def _predict(self, img: np.ndarray, infer_conf: float, device: str):
        return self.model.predict(
            img,
            conf=infer_conf,
            iou=self.nms_iou,
            imgsz=self.imgsz,
            device=device,
            verbose=False,
        )

    def track_frame(
        self, frame: np.ndarray, confidence_threshold: float = 0.28
    ) -> List[TrackedDetection]:
        low_thresh = max(0.14, min(0.18, confidence_threshold * 0.55))
        try:
            res_list = self._predict(frame, low_thresh, self.device)
        except Exception:
            if self.device != "cpu":
                self.device = "cpu"
                res_list = self._predict(frame, low_thresh, "cpu")
            else:
                raise

        raw_dets: List[Tuple[Tuple[float, float, float, float], str, float]] = []
        raw_kps: List[Optional[List[Tuple[float, float, float]]]] = []

        if res_list and res_list[0].boxes is not None and len(res_list[0].boxes) > 0:
            res = res_list[0]
            xyxy = res.boxes.xyxy.cpu().numpy()
            confs = res.boxes.conf.cpu().numpy()
            kp_data = (
                res.keypoints.data.cpu().numpy()
                if (res.keypoints is not None and res.keypoints.data is not None)
                else None
            )
            for idx, (box, conf) in enumerate(zip(xyxy, confs)):
                b = (float(box[0]), float(box[1]), float(box[2]), float(box[3]))
                raw_dets.append((b, "person", float(conf)))
                if kp_data is not None and idx < len(kp_data):
                    pts = [(float(p[0]), float(p[1]), float(p[2])) for p in kp_data[idx]]
                    raw_kps.append(pts)
                else:
                    raw_kps.append(None)

        tracked = self.matcher.update(
            raw_detections=raw_dets,
            high_thresh=max(0.22, confidence_threshold),
            low_thresh=low_thresh,
        )
        # Gắn lại mảng 17 khớp xương cho đúng detection đã khớp bằng tọa độ bbox
        for td in tracked:
            best_kp = None
            best_iou = 0.5
            for (rbox, _rcls, _rconf), kp in zip(raw_dets, raw_kps):
                iou = compute_iou(td.bbox, rbox)
                if iou > best_iou:
                    best_iou = iou
                    best_kp = kp
            td.keypoints = best_kp
        return tracked


class _YoloSession:
    """Phiên ByteTrack độc lập cho 1 video job (lọc đúng lớp theo chế độ, giữ ID bền khi che khuất)."""

    def __init__(
        self,
        model,
        device: str = "cpu",
        imgsz: int = 960,
        tracker_cfg: str = "bytetrack.yaml",
        crop_box: Optional[Tuple[int, int, int, int]] = None,
        coco_class_ids: Optional[List[int]] = None,
        allowed_classes: Optional[set] = None,
        nms_iou: float = 0.55,
    ):
        self.model = model
        self.device = device
        self.imgsz = imgsz
        self.tracker_cfg = tracker_cfg
        self.crop_box = crop_box
        self.coco_class_ids = coco_class_ids or COCO_TARGET_CLASS_IDS
        self.allowed_classes = allowed_classes or set(ALLOWED_CLASSES)
        self.nms_iou = nms_iou

    def _run_track(self, frame: np.ndarray, confidence_threshold: float, device: str):
        # Cho ByteTrack nhận thêm hộp độ tin cậy thấp để ghép lại sau che khuất (giảm đứt ID)
        infer_conf = max(0.12, min(confidence_threshold, 0.25))
        return self.model.track(
            frame,
            persist=True,
            tracker=self.tracker_cfg,
            conf=infer_conf,
            iou=self.nms_iou,
            imgsz=self.imgsz,
            classes=self.coco_class_ids,
            device=device,
            verbose=False,
        )

    def track_frame(
        self, frame: np.ndarray, confidence_threshold: float = 0.28
    ) -> List[TrackedDetection]:
        ox, oy = 0, 0
        infer_img = frame
        if self.crop_box is not None:
            cx1, cy1, cx2, cy2 = self.crop_box
            infer_img = frame[cy1:cy2, cx1:cx2]
            ox, oy = cx1, cy1

        try:
            res_list = self._run_track(infer_img, confidence_threshold, self.device)
        except Exception:
            if self.device != "cpu":
                self.device = "cpu"
                self.imgsz = min(self.imgsz, 960)
                res_list = self._run_track(infer_img, confidence_threshold, "cpu")
            else:
                raise

        if not res_list:
            return []
        res = res_list[0]
        if res.boxes is None or len(res.boxes) == 0:
            return []

        names = res.names or {}
        xyxy = res.boxes.xyxy.cpu().numpy()
        confs = res.boxes.conf.cpu().numpy()
        clss = res.boxes.cls.cpu().numpy().astype(int)
        if res.boxes.id is None:
            return []
        ids = res.boxes.id.cpu().numpy().astype(int)

        detections: List[TrackedDetection] = []
        for box, conf, cls_idx, tid in zip(xyxy, confs, clss, ids):
            conf_f = float(conf)
            if conf_f < max(0.15, confidence_threshold * 0.72):
                continue
            raw_name = str(names.get(int(cls_idx), "")).lower()
            mapped = COCO_CLASS_MAP.get(raw_name)
            if not mapped or mapped not in self.allowed_classes:
                continue
            detections.append(
                TrackedDetection(
                    track_id=int(tid),
                    object_class=mapped,
                    confidence=round(conf_f, 3),
                    bbox=(
                        float(box[0]) + ox,
                        float(box[1]) + oy,
                        float(box[2]) + ox,
                        float(box[3]) + oy,
                    ),
                )
            )
        return detections
