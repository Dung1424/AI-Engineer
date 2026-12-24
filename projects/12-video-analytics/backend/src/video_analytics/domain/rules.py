"""Bộ đánh giá luật giám sát thuần Python: Dwell Time, Cooldown chống báo động giả, đếm Vào/Ra và đo tốc độ Homography (km/h)."""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from video_analytics.domain.geometry import (
    HomographyCalibrator,
    Point,
    bbox_footpoint,
    detect_line_crossing,
    normalize_point,
    point_in_polygon,
)
from video_analytics.domain.schemas import CLASS_LABELS_VI


@dataclass
class TrackedDetection:
    track_id: int
    object_class: str
    confidence: float
    bbox: Tuple[float, float, float, float]  # pixel [x1, y1, x2, y2]
    keypoints: Optional[List[Tuple[float, float, float]]] = None  # 17 khớp COCO [(x, y, conf), ...]
    face_attrs: Optional[dict] = None  # {age, gender, emotion, emotion_conf, sentiment}


def analyze_pose_posture(
    bbox: Tuple[float, float, float, float],
    keypoints: Optional[List[Tuple[float, float, float]]],
    frame_height: int = 540,
    peak_height_px: float = 0.0,
) -> Tuple[bool, float]:
    """
    Phân tích tư thế ngã nằm ngang dựa trên 17 khớp xương COCO (YOLO11-Pose) kết hợp tỉ lệ khung & độ sụp chiều cao:
    - Tính góc nghiêng trục thân (Vai → Hông) so với phương thẳng đứng (0° = đứng thẳng, 90° = nằm ngang).
    - Bắt cả trường hợp ngã ngang (góc thân ≥ 50°) lẫn ngã gục thẳng về phía ống kính (chiều cao sụp > 48% xuống sát sàn).
    - Chống báo động giả người đứng/ngồi thẳng trên ghế (góc < 45° & đầu/vai còn ở giữa khung hình).
    Trả về: (is_fallen, torso_angle_deg).
    """
    x1, y1, x2, y2 = bbox
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    aspect = w / h
    top_norm = y1 / max(1.0, float(frame_height))

    # Phát hiện ngã gục thẳng hướng ống kính (chiều cao cơ thể sụp đột ngột xuống sát đáy sàn)
    collapsed_to_floor = (
        peak_height_px >= 120.0
        and h <= peak_height_px * 0.54
        and top_norm >= 0.62
        and aspect >= 0.92
    )

    torso_angle: Optional[float] = None
    head_low = False

    if keypoints and len(keypoints) >= 17:
        def _mean_pair(i1: int, i2: int, min_c: float = 0.25) -> Optional[Tuple[float, float]]:
            pts = [
                (keypoints[i][0], keypoints[i][1])
                for i in (i1, i2)
                if keypoints[i][2] >= min_c and (keypoints[i][0] > 0 or keypoints[i][1] > 0)
            ]
            if not pts:
                return None
            return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

        sh = _mean_pair(5, 6)
        hip = _mean_pair(11, 12)
        knee = _mean_pair(13, 14)
        ankle = _mean_pair(15, 16)

        if sh is not None and hip is not None:
            dx = abs(sh[0] - hip[0])
            dy = abs(hip[1] - sh[1])
            torso_angle = math.degrees(math.atan2(dx, max(1e-3, dy)))
            # Kiểm tra đầu/vai tụt xuống gần ngang mức hông hoặc đầu gối/mắt cá
            ref_y = ankle[1] if ankle is not None else (knee[1] if knee is not None else y2)
            if (ref_y - sh[1]) <= max(18.0, 0.38 * max(w, h)):
                head_low = True

    if collapsed_to_floor:
        reported_deg = max(torso_angle or 0.0, min(85.0, math.degrees(math.atan2(w, h)) + 15.0))
        return True, round(reported_deg, 1)

    if torso_angle is not None:
        is_fallen = (
            (torso_angle >= 62.0)
            or (torso_angle >= 50.0 and (aspect >= 0.85 or head_low))
            or (aspect >= 1.28 and torso_angle >= 42.0)
        )
        return is_fallen, round(torso_angle, 1)

    # Fallback khi góc camera che khớp vai/hông: chỉ coi là ngã khi khung nằm ngang rõ rệt
    est_angle = min(88.0, math.degrees(math.atan2(w, max(1.0, h))))
    return aspect >= 1.25, round(est_angle, 1)


@dataclass
class TriggeredEvent:
    rule_id: str
    rule_name: str
    event_type: str  # line_in | line_out | zone_intrusion | speed_violation | fall_detected | emotion_alert
    severity: str  # info | warning | high
    track_id: int
    object_class: str
    confidence: float
    timestamp_sec: float
    frame_index: int
    dwell_sec: float
    bbox: Tuple[float, float, float, float]
    detail_text: str
    speed_kmh: float = 0.0


@dataclass
class TrackMemory:
    track_id: int
    object_class: str
    first_seen_sec: float
    last_seen_sec: float
    frames_seen: int = 0
    peak_confidence: float = 0.0
    max_dwell_sec: float = 0.0
    current_speed_kmh: float = 0.0
    peak_speed_kmh: float = 0.0
    current_torso_angle: float = 0.0
    is_fallen_now: bool = False
    peak_height_px: float = 0.0
    speed_samples: List[float] = field(default_factory=list)
    age_samples: List[float] = field(default_factory=list)
    gender_scores: Dict[str, float] = field(default_factory=dict)
    emotion_scores: Dict[str, float] = field(default_factory=dict)
    current_emotion: str = ""
    current_sentiment: str = "neutral"
    last_norm_point: Optional[Point] = None
    trail_pixels: List[Tuple[int, int]] = field(default_factory=list)
    crossed_directions: List[str] = field(default_factory=list)
    class_scores: Dict[str, float] = field(default_factory=dict)

    def avg_speed_kmh(self) -> float:
        if not self.speed_samples:
            return 0.0
        return round(sum(self.speed_samples) / len(self.speed_samples), 1)

    def median_age(self) -> float:
        if not self.age_samples:
            return 0.0
        s = sorted(self.age_samples)
        mid = len(s) // 2
        val = s[mid] if len(s) % 2 == 1 else (s[mid - 1] + s[mid]) / 2.0
        return round(val, 1)

    def age_group(self) -> str:
        age = self.median_age()
        if age <= 0.0:
            return ""
        if age < 18.0:
            return "<18"
        if age <= 30.0:
            return "18-30"
        if age <= 45.0:
            return "31-45"
        if age <= 60.0:
            return "46-60"
        return ">60"

    def dominant_gender(self) -> str:
        if not self.gender_scores:
            return ""
        return max(self.gender_scores.items(), key=lambda kv: kv[1])[0]

    def dominant_emotion(self) -> str:
        if not self.emotion_scores:
            return ""
        return max(self.emotion_scores.items(), key=lambda kv: kv[1])[0]

    def face_meta(self) -> dict:
        if not self.age_samples and not self.emotion_scores:
            return {}
        dom = self.dominant_emotion()
        dom_sentiment = (
            "positive"
            if dom in ("happiness", "surprise")
            else ("neutral" if dom in ("neutral", "") else "negative")
        )
        return {
            "estimated_age": self.median_age(),
            "age_group": self.age_group(),
            "gender": self.dominant_gender(),
            "dominant_emotion": dom,
            "sentiment": dom_sentiment,
        }


class RuleEvaluationEngine:
    """
    Đánh giá tập luật ROI Polygon & Tripwire Line theo từng khung hình:
    - Bỏ phiếu lớp đối tượng theo trọng số độ tin cậy (chống nhảy nhãn car/truck/bus từ khung đầu mờ).
    - Lọc track nhiễu xuất hiện quá ngắn (min_confirm_frames) khỏi thống kê tổng hợp.
    - Mỗi (track_id, tripwire_rule) chỉ đếm tối đa 1 lần cho mỗi chiều để chống rung quanh vạch.
    - Mỗi (track_id, polygon_rule) đo Dwell Time tích lũy có cửa sổ chịu che khuất ngắn (grace window)
      và áp dụng Cooldown chống spam cảnh báo.
    """

    def __init__(
        self,
        rules: List[dict],
        width: int,
        height: int,
        min_confirm_frames: int = 1,
        dwell_grace_sec: float = 0.65,
    ):
        self.rules = [r for r in rules if r.get("enabled", True)]
        self.width = max(1, width)
        self.height = max(1, height)
        self.min_confirm_frames = max(1, int(min_confirm_frames))
        self.dwell_grace_sec = max(0.0, float(dwell_grace_sec))

        self.tracks: Dict[int, TrackMemory] = {}
        # (track_id, rule_id) -> thời điểm bắt đầu đi vào vùng cấm
        self._zone_enter_sec: Dict[Tuple[int, str], float] = {}
        # (track_id, rule_id) -> thời điểm cuối cùng còn nằm trong vùng cấm (dùng cho grace window)
        self._zone_last_inside_sec: Dict[Tuple[int, str], float] = {}
        # (track_id, rule_id) -> thời điểm báo động gần nhất
        self._last_alert_sec: Dict[Tuple[int, str], float] = {}
        # (track_id, rule_id) -> tập hướng đã băng qua ("in" / "out")
        self._crossed_pairs: Dict[Tuple[int, str], Set[str]] = {}

        # Bộ đếm trực tiếp cho HUD vẽ trên video & KPI cuối kỳ
        self.line_counts: Dict[str, Dict[str, int]] = {
            r["id"]: {"in": 0, "out": 0} for r in self.rules if r["rule_type"] == "tripwire_line"
        }
        self.intrusion_counts: Dict[str, int] = {
            r["id"]: 0 for r in self.rules if r["rule_type"] == "polygon_intrusion"
        }
        self.speed_counts: Dict[str, int] = {
            r["id"]: 0 for r in self.rules if r["rule_type"] == "speed_zone"
        }
        self.fall_counts: Dict[str, int] = {
            r["id"]: 0 for r in self.rules if r["rule_type"] == "fall_zone"
        }
        self.emotion_alert_counts: Dict[str, int] = {
            r["id"]: 0 for r in self.rules if r["rule_type"] == "face_zone"
        }
        self._fall_start_sec: Dict[Tuple[int, str], float] = {}
        self._fall_last_seen_sec: Dict[Tuple[int, str], float] = {}
        self._neg_emo_start_sec: Dict[Tuple[int, str], float] = {}
        self._neg_emo_last_sec: Dict[Tuple[int, str], float] = {}
        self._speed_calibrators: Dict[str, HomographyCalibrator] = {}
        for r in self.rules:
            if r["rule_type"] == "speed_zone" and len(r.get("points") or []) == 4:
                try:
                    self._speed_calibrators[r["id"]] = HomographyCalibrator(
                        quad_norm=[(p[0], p[1]) for p in r["points"]],
                        real_width_m=float(r.get("real_width_m", 12.0)),
                        real_length_m=float(r.get("real_length_m", 25.0)),
                    )
                except Exception:
                    pass
        # (track_id, rule_id) -> lịch sử tọa độ mét thực [(t_sec, x_m, y_m), ...]
        self._speed_history: Dict[Tuple[int, str], List[Tuple[float, float, float]]] = {}
        self._speed_ema: Dict[Tuple[int, str], float] = {}
        self._speed_valid_hits: Dict[Tuple[int, str], int] = {}
        self.active_intruders: Set[int] = set()
        self.active_speeders: Set[int] = set()
        self.active_fallers: Set[int] = set()

    def confirmed_tracks(self) -> List[TrackMemory]:
        """Chỉ trả về các track đã ổn định (đủ min_confirm_frames hoặc đã kích hoạt sự kiện)."""
        return [
            mem
            for mem in self.tracks.values()
            if mem.frames_seen >= self.min_confirm_frames
            or bool(mem.crossed_directions)
            or mem.max_dwell_sec > 0.0
            or mem.peak_speed_kmh > 0.0
        ]

    def process_frame(
        self,
        detections: List[TrackedDetection],
        timestamp_sec: float,
        frame_index: int,
    ) -> List[TriggeredEvent]:
        events: List[TriggeredEvent] = []
        self.active_intruders.clear()
        self.active_speeders.clear()
        self.active_fallers.clear()
        seen_in_frame: Set[int] = set()

        for det in detections:
            seen_in_frame.add(det.track_id)
            foot_px = bbox_footpoint(det.bbox)
            foot_norm = normalize_point(foot_px, self.width, self.height)

            mem = self.tracks.get(det.track_id)
            if mem is None:
                mem = TrackMemory(
                    track_id=det.track_id,
                    object_class=det.object_class,
                    first_seen_sec=timestamp_sec,
                    last_seen_sec=timestamp_sec,
                )
                self.tracks[det.track_id] = mem

            # Bỏ phiếu lớp đối tượng theo trọng số độ tin cậy để ổn định nhãn (car/truck/bus)
            mem.class_scores[det.object_class] = (
                mem.class_scores.get(det.object_class, 0.0) + max(0.05, det.confidence)
            )
            stable_class = max(mem.class_scores.items(), key=lambda kv: kv[1])[0]
            mem.object_class = stable_class

            prev_norm = mem.last_norm_point
            mem.last_seen_sec = timestamp_sec
            mem.frames_seen += 1
            mem.peak_confidence = max(mem.peak_confidence, det.confidence)
            mem.last_norm_point = foot_norm
            mem.trail_pixels.append((int(round(foot_px[0])), int(round(foot_px[1]))))
            if len(mem.trail_pixels) > 36:
                mem.trail_pixels = mem.trail_pixels[-36:]

            # Cập nhật tư thế khung xương nếu có keypoints hoặc luật fall_zone
            box_h = max(1.0, det.bbox[3] - det.bbox[1])
            mem.peak_height_px = max(mem.peak_height_px, box_h)
            if det.keypoints is not None or self.fall_counts:
                is_fallen_now, torso_deg = analyze_pose_posture(
                    det.bbox,
                    det.keypoints,
                    frame_height=self.height,
                    peak_height_px=mem.peak_height_px,
                )
                mem.current_torso_angle = torso_deg
                mem.is_fallen_now = is_fallen_now
            else:
                is_fallen_now, torso_deg = False, 0.0

            # Cập nhật thống kê khuôn mặt (trung vị tuổi, giới tính & cảm xúc chủ đạo theo track_id)
            if det.face_attrs:
                age_val = float(det.face_attrs.get("age", 0.0) or 0.0)
                if age_val > 0.0:
                    mem.age_samples.append(age_val)
                    if len(mem.age_samples) > 80:
                        mem.age_samples = mem.age_samples[-80:]
                gen_val = str(det.face_attrs.get("gender") or "")
                if gen_val in ("male", "female"):
                    mem.gender_scores[gen_val] = mem.gender_scores.get(gen_val, 0.0) + max(
                        0.1, det.confidence
                    )
                emo_val = str(det.face_attrs.get("emotion") or "")
                emo_conf = float(det.face_attrs.get("emotion_conf", 0.5) or 0.5)
                if emo_val:
                    mem.emotion_scores[emo_val] = mem.emotion_scores.get(emo_val, 0.0) + max(
                        0.1, emo_conf
                    )
                    mem.current_emotion = emo_val
                    mem.current_sentiment = str(det.face_attrs.get("sentiment") or "neutral")

            vi_label = CLASS_LABELS_VI.get(stable_class, stable_class)

            for rule in self.rules:
                if stable_class not in rule["target_classes"]:
                    continue

                rid = rule["id"]
                key = (det.track_id, rid)

                if rule["rule_type"] == "tripwire_line" and prev_norm is not None:
                    pts = rule["points"]
                    direction = detect_line_crossing(
                        prev_norm, foot_norm, (pts[0][0], pts[0][1]), (pts[1][0], pts[1][1])
                    )
                    if direction:
                        crossed_set = self._crossed_pairs.setdefault(key, set())
                        if direction not in crossed_set:
                            crossed_set.add(direction)
                            self.line_counts[rid][direction] += 1
                            mem.crossed_directions.append(f"{rule['name']}:{direction}")
                            dir_vn = "đi vào" if direction == "in" else "đi ra"
                            events.append(
                                TriggeredEvent(
                                    rule_id=rid,
                                    rule_name=rule["name"],
                                    event_type=f"line_{direction}",
                                    severity="info",
                                    track_id=det.track_id,
                                    object_class=stable_class,
                                    confidence=round(det.confidence, 3),
                                    timestamp_sec=round(timestamp_sec, 2),
                                    frame_index=frame_index,
                                    dwell_sec=0.0,
                                    bbox=det.bbox,
                                    detail_text=(
                                        f"{vi_label} #{det.track_id} {dir_vn} qua '{rule['name']}' "
                                        f"lúc {timestamp_sec:.1f}s (độ tin cậy {det.confidence * 100:.0f}%)."
                                    ),
                                )
                            )

                elif rule["rule_type"] == "polygon_intrusion":
                    polygon = [(p[0], p[1]) for p in rule["points"]]
                    inside = point_in_polygon(foot_norm, polygon)
                    if inside:
                        enter_at = self._zone_enter_sec.setdefault(key, timestamp_sec)
                        self._zone_last_inside_sec[key] = timestamp_sec
                        dwell = max(0.0, timestamp_sec - enter_at)
                        mem.max_dwell_sec = max(mem.max_dwell_sec, dwell)
                        min_dwell = float(rule.get("min_dwell_sec", 1.5))
                        cooldown = float(rule.get("cooldown_sec", 4.0))
                        if dwell >= min_dwell:
                            self.active_intruders.add(det.track_id)
                            last_alert = self._last_alert_sec.get(key)
                            if last_alert is None or (timestamp_sec - last_alert) >= cooldown:
                                self._last_alert_sec[key] = timestamp_sec
                                self.intrusion_counts[rid] += 1
                                sev = "high" if dwell >= max(3.0, min_dwell * 1.8) else "warning"
                                events.append(
                                    TriggeredEvent(
                                        rule_id=rid,
                                        rule_name=rule["name"],
                                        event_type="zone_intrusion",
                                        severity=sev,
                                        track_id=det.track_id,
                                        object_class=stable_class,
                                        confidence=round(det.confidence, 3),
                                        timestamp_sec=round(timestamp_sec, 2),
                                        frame_index=frame_index,
                                        dwell_sec=round(dwell, 2),
                                        bbox=det.bbox,
                                        detail_text=(
                                            f"Cảnh báo xâm nhập '{rule['name']}': {vi_label} #{det.track_id} "
                                            f"lưu trú {dwell:.1f}s (vượt ngưỡng {min_dwell:.1f}s)."
                                        ),
                                    )
                                )
                    else:
                        # Giữ bộ đếm Dwell Time nếu chỉ rung ranh giới ngắn hơn dwell_grace_sec
                        last_in = self._zone_last_inside_sec.get(key)
                        if last_in is None or (timestamp_sec - last_in) > self.dwell_grace_sec:
                            self._zone_enter_sec.pop(key, None)
                            self._zone_last_inside_sec.pop(key, None)

                elif rule["rule_type"] == "speed_zone":
                    cal = self._speed_calibrators.get(rid)
                    polygon = [(p[0], p[1]) for p in rule["points"]]
                    if cal is not None and point_in_polygon(foot_norm, polygon):
                        world_pt = cal.to_world_meters(foot_norm)
                        if world_pt is not None:
                            hist = self._speed_history.setdefault(key, [])
                            hist.append((timestamp_sec, world_pt[0], world_pt[1]))
                            # Giữ cửa sổ trượt tối đa 1.2 giây để tính vận tốc mượt
                            cutoff = timestamp_sec - 1.2
                            if len(hist) > 2:
                                hist[:] = [item for item in hist if item[0] >= cutoff]

                            # Chọn mốc tham chiếu cách hiện tại 0.22s..0.85s (ưu tiên gần 0.45s nhất)
                            candidates = [
                                item
                                for item in hist[:-1]
                                if 0.22 <= (timestamp_sec - item[0]) <= 0.85
                            ]
                            if candidates:
                                anchor = min(
                                    candidates,
                                    key=lambda item: abs((timestamp_sec - item[0]) - 0.45),
                                )
                                dt = timestamp_sec - anchor[0]
                                dist_m = math.hypot(
                                    world_pt[0] - anchor[1], world_pt[1] - anchor[2]
                                )
                                raw_kmh = (dist_m / dt) * 3.6
                                max_phys = 38.0 if stable_class == "person" else 220.0
                                if 0.0 <= raw_kmh <= max_phys:
                                    prev_ema = self._speed_ema.get(key)
                                    smoothed = (
                                        raw_kmh
                                        if prev_ema is None
                                        else (0.62 * prev_ema + 0.38 * raw_kmh)
                                    )
                                    self._speed_ema[key] = smoothed
                                    hits = self._speed_valid_hits.get(key, 0) + 1
                                    self._speed_valid_hits[key] = hits

                                    mem.current_speed_kmh = round(smoothed, 1)
                                    mem.peak_speed_kmh = max(mem.peak_speed_kmh, round(smoothed, 1))
                                    mem.speed_samples.append(smoothed)
                                    if len(mem.speed_samples) > 120:
                                        mem.speed_samples = mem.speed_samples[-120:]

                                    limit = float(rule.get("speed_limit_kmh", 60.0))
                                    cooldown = float(rule.get("cooldown_sec", 4.0))
                                    if smoothed >= limit and hits >= 2:
                                        self.active_speeders.add(det.track_id)
                                        last_alert = self._last_alert_sec.get(key)
                                        if (
                                            last_alert is None
                                            or (timestamp_sec - last_alert) >= cooldown
                                        ):
                                            self._last_alert_sec[key] = timestamp_sec
                                            self.speed_counts[rid] += 1
                                            sev = "high" if smoothed >= limit * 1.25 else "warning"
                                            events.append(
                                                TriggeredEvent(
                                                    rule_id=rid,
                                                    rule_name=rule["name"],
                                                    event_type="speed_violation",
                                                    severity=sev,
                                                    track_id=det.track_id,
                                                    object_class=stable_class,
                                                    confidence=round(det.confidence, 3),
                                                    timestamp_sec=round(timestamp_sec, 2),
                                                    frame_index=frame_index,
                                                    dwell_sec=0.0,
                                                    speed_kmh=round(smoothed, 1),
                                                    bbox=det.bbox,
                                                    detail_text=(
                                                        f"Vượt tốc độ '{rule['name']}': {vi_label} #{det.track_id} "
                                                        f"đạt {smoothed:.0f} km/h (giới hạn {limit:.0f} km/h)."
                                                    ),
                                                )
                                            )
                    else:
                        # Khi đối tượng rời vùng đo tốc độ, dọn lịch sử cũ để không nối sai nếu quay lại
                        self._speed_history.pop(key, None)

                elif rule["rule_type"] == "fall_zone":
                    polygon = [(p[0], p[1]) for p in rule["points"]]
                    # Kiểm tra tâm thân người (hoặc chân đế) nằm trong khu vực giám sát té ngã
                    cx_norm = ((det.bbox[0] + det.bbox[2]) / 2.0) / self.width
                    cy_norm = ((det.bbox[1] + det.bbox[3]) / 2.0) / self.height
                    in_zone = point_in_polygon((cx_norm, cy_norm), polygon) or point_in_polygon(
                        foot_norm, polygon
                    )
                    if in_zone and is_fallen_now:
                        fall_start = self._fall_start_sec.setdefault(key, timestamp_sec)
                        self._fall_last_seen_sec[key] = timestamp_sec
                        fall_dwell = max(0.0, timestamp_sec - fall_start)
                        mem.max_dwell_sec = max(mem.max_dwell_sec, fall_dwell)
                        min_immob = float(rule.get("min_dwell_sec", 1.5))
                        cooldown = float(rule.get("cooldown_sec", 6.0))
                        if fall_dwell >= min_immob:
                            self.active_fallers.add(det.track_id)
                            last_alert = self._last_alert_sec.get(key)
                            if last_alert is None or (timestamp_sec - last_alert) >= cooldown:
                                self._last_alert_sec[key] = timestamp_sec
                                self.fall_counts[rid] += 1
                                events.append(
                                    TriggeredEvent(
                                        rule_id=rid,
                                        rule_name=rule["name"],
                                        event_type="fall_detected",
                                        severity="high",
                                        track_id=det.track_id,
                                        object_class=stable_class,
                                        confidence=round(det.confidence, 3),
                                        timestamp_sec=round(timestamp_sec, 2),
                                        frame_index=frame_index,
                                        dwell_sec=round(fall_dwell, 2),
                                        bbox=det.bbox,
                                        detail_text=(
                                            f"Cảnh báo té ngã / bất động '{rule['name']}': "
                                            f"{vi_label} #{det.track_id} ngã nằm ngang (góc thân {torso_deg:.0f}°) "
                                            f"và bất động {fall_dwell:.1f}s — cần kiểm tra khẩn cấp."
                                        ),
                                    )
                                )
                    else:
                        last_f = self._fall_last_seen_sec.get(key)
                        if last_f is None or (timestamp_sec - last_f) > self.dwell_grace_sec:
                            self._fall_start_sec.pop(key, None)
                            self._fall_last_seen_sec.pop(key, None)

                elif rule["rule_type"] == "face_zone" and det.face_attrs:
                    polygon = [(p[0], p[1]) for p in rule["points"]]
                    cx_norm = ((det.bbox[0] + det.bbox[2]) / 2.0) / self.width
                    cy_norm = ((det.bbox[1] + det.bbox[3]) / 2.0) / self.height
                    in_zone = point_in_polygon((cx_norm, cy_norm), polygon)
                    emo_conf_now = float(det.face_attrs.get("emotion_conf", 0.5) or 0.5)
                    is_neg = mem.current_sentiment == "negative" and emo_conf_now >= 0.48
                    if in_zone and is_neg:
                        neg_start = self._neg_emo_start_sec.setdefault(key, timestamp_sec)
                        self._neg_emo_last_sec[key] = timestamp_sec
                        neg_dwell = max(0.0, timestamp_sec - neg_start)
                        min_neg = float(rule.get("min_dwell_sec", 1.5))
                        cooldown = float(rule.get("cooldown_sec", 6.0))
                        if neg_dwell >= min_neg:
                            last_alert = self._last_alert_sec.get(key)
                            if last_alert is None or (timestamp_sec - last_alert) >= cooldown:
                                self._last_alert_sec[key] = timestamp_sec
                                self.emotion_alert_counts[rid] += 1
                                emo_map_vi = {
                                    "anger": "Tức giận",
                                    "sadness": "Buồn",
                                    "fear": "Lo lắng",
                                    "disgust": "Khó chịu",
                                    "contempt": "Khó chịu",
                                }
                                emo_vi = emo_map_vi.get(mem.current_emotion, "Tiêu cực")
                                gen_vi = (
                                    "Nam"
                                    if mem.dominant_gender() == "male"
                                    else ("Nữ" if mem.dominant_gender() == "female" else "Khách")
                                )
                                age_est = int(round(mem.median_age()))
                                age_str = f"~{age_est} tuổi" if age_est > 0 else ""
                                events.append(
                                    TriggeredEvent(
                                        rule_id=rid,
                                        rule_name=rule["name"],
                                        event_type="emotion_alert",
                                        severity="warning",
                                        track_id=det.track_id,
                                        object_class="person",
                                        confidence=round(det.confidence, 3),
                                        timestamp_sec=round(timestamp_sec, 2),
                                        frame_index=frame_index,
                                        dwell_sec=round(neg_dwell, 2),
                                        bbox=det.bbox,
                                        detail_text=(
                                            f"Cảm xúc tiêu cực tại '{rule['name']}': "
                                            f"#{det.track_id} ({gen_vi} {age_str}) biểu hiện {emo_vi} "
                                            f"liên tục {neg_dwell:.1f}s."
                                        ),
                                    )
                                )
                    else:
                        last_n = self._neg_emo_last_sec.get(key)
                        if last_n is None or (timestamp_sec - last_n) > self.dwell_grace_sec:
                            self._neg_emo_start_sec.pop(key, None)
                            self._neg_emo_last_sec.pop(key, None)

        # Dọn các track đã biến mất quá dwell_grace_sec khỏi bộ đếm vùng cấm, té ngã & cảm xúc
        for key, last_in in list(self._zone_last_inside_sec.items()):
            tid, _rid = key
            if tid not in seen_in_frame and (timestamp_sec - last_in) > self.dwell_grace_sec:
                self._zone_enter_sec.pop(key, None)
                self._zone_last_inside_sec.pop(key, None)
        for key, last_f in list(self._fall_last_seen_sec.items()):
            tid, _rid = key
            if tid not in seen_in_frame and (timestamp_sec - last_f) > self.dwell_grace_sec:
                self._fall_start_sec.pop(key, None)
                self._fall_last_seen_sec.pop(key, None)
        for key, last_n in list(self._neg_emo_last_sec.items()):
            tid, _rid = key
            if tid not in seen_in_frame and (timestamp_sec - last_n) > self.dwell_grace_sec:
                self._neg_emo_start_sec.pop(key, None)
                self._neg_emo_last_sec.pop(key, None)

        return events

    def summary_metrics(self) -> dict:
        total_in = sum(v["in"] for v in self.line_counts.values())
        total_out = sum(v["out"] for v in self.line_counts.values())
        total_intrusions = sum(self.intrusion_counts.values())
        total_speed_violations = sum(self.speed_counts.values())
        total_falls = sum(self.fall_counts.values())
        total_emotion_alerts = sum(self.emotion_alert_counts.values())
        confirmed = self.confirmed_tracks()
        class_breakdown: Dict[str, int] = {}
        speed_avgs: List[float] = []
        max_speed = 0.0
        face_ages: List[float] = []
        emotion_breakdown: Dict[str, int] = {}
        sentiment_breakdown: Dict[str, int] = {"positive": 0, "neutral": 0, "negative": 0}
        age_group_breakdown: Dict[str, int] = {}
        gender_breakdown: Dict[str, int] = {}

        for mem in confirmed:
            class_breakdown[mem.object_class] = class_breakdown.get(mem.object_class, 0) + 1
            if mem.peak_speed_kmh > 0.0:
                speed_avgs.append(mem.avg_speed_kmh())
                max_speed = max(max_speed, mem.peak_speed_kmh)
            fmeta = mem.face_meta()
            if fmeta:
                if fmeta["estimated_age"] > 0:
                    face_ages.append(fmeta["estimated_age"])
                if fmeta["age_group"]:
                    ag = fmeta["age_group"]
                    age_group_breakdown[ag] = age_group_breakdown.get(ag, 0) + 1
                if fmeta["gender"]:
                    g = fmeta["gender"]
                    gender_breakdown[g] = gender_breakdown.get(g, 0) + 1
                if fmeta["dominant_emotion"]:
                    em = fmeta["dominant_emotion"]
                    emotion_breakdown[em] = emotion_breakdown.get(em, 0) + 1
                    sent = (
                        "positive"
                        if em in ("happiness", "surprise")
                        else ("neutral" if em == "neutral" else "negative")
                    )
                    sentiment_breakdown[sent] = sentiment_breakdown.get(sent, 0) + 1

        avg_speed = round(sum(speed_avgs) / len(speed_avgs), 1) if speed_avgs else 0.0
        face_summary = (
            {
                "faces_analyzed": len(face_ages) or sum(emotion_breakdown.values()),
                "avg_age": round(sum(face_ages) / len(face_ages), 1) if face_ages else 0.0,
                "emotion_breakdown": emotion_breakdown,
                "sentiment_breakdown": sentiment_breakdown,
                "age_group_breakdown": age_group_breakdown,
                "gender_breakdown": gender_breakdown,
            }
            if (face_ages or emotion_breakdown)
            else None
        )
        return {
            "unique_tracks": len(confirmed),
            "raw_tracks": len(self.tracks),
            "filtered_short_tracks": max(0, len(self.tracks) - len(confirmed)),
            "total_in": total_in,
            "total_out": total_out,
            "net_occupancy_delta": total_in - total_out,
            "total_intrusions": total_intrusions,
            "total_speed_violations": total_speed_violations,
            "total_falls": total_falls,
            "total_emotion_alerts": total_emotion_alerts,
            "avg_speed_kmh": avg_speed,
            "max_speed_kmh": round(max_speed, 1),
            "measured_speed_tracks": len(speed_avgs),
            "line_counts": self.line_counts,
            "intrusion_counts": self.intrusion_counts,
            "speed_counts": self.speed_counts,
            "fall_counts": self.fall_counts,
            "face_summary": face_summary,
            "class_breakdown": class_breakdown,
        }

    def exported_tracks(self) -> List[dict]:
        rows = []
        for mem in sorted(self.confirmed_tracks(), key=lambda m: m.track_id):
            rows.append(
                {
                    "track_id": mem.track_id,
                    "object_class": mem.object_class,
                    "first_seen_sec": round(mem.first_seen_sec, 2),
                    "last_seen_sec": round(mem.last_seen_sec, 2),
                    "max_dwell_sec": round(mem.max_dwell_sec, 2),
                    "frames_seen": mem.frames_seen,
                    "peak_confidence": round(mem.peak_confidence, 3),
                    "avg_speed_kmh": mem.avg_speed_kmh(),
                    "peak_speed_kmh": round(mem.peak_speed_kmh, 1),
                    "crossed_directions": mem.crossed_directions,
                    "face_meta": mem.face_meta(),
                }
            )
        return rows
