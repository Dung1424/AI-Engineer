"""Toán hình học 2D chuẩn cho CCTV Video Analytics: điểm chân đế, Point-in-Polygon, cắt vạch In/Out và Homography đo tốc độ."""

from typing import List, Optional, Sequence, Tuple

import cv2
import numpy as np

Point = Tuple[float, float]


def bbox_footpoint(bbox: Tuple[float, float, float, float]) -> Point:
    """Lấy điểm chân đế (giữa cạnh đáy khung) — chuẩn gắn mặt sàn trong camera an ninh."""
    x1, _y1, x2, y2 = bbox
    return ((x1 + x2) / 2.0, y2)


def bbox_center(bbox: Tuple[float, float, float, float]) -> Point:
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def normalize_point(point: Point, width: int, height: int) -> Point:
    return (
        max(0.0, min(1.0, point[0] / max(1, width))),
        max(0.0, min(1.0, point[1] / max(1, height))),
    )


def denormalize_points(points: Sequence[Point], width: int, height: int) -> List[Tuple[int, int]]:
    return [(int(round(px * width)), int(round(py * height))) for px, py in points]


def point_in_polygon(point: Point, polygon: Sequence[Point]) -> bool:
    """Thuật toán Ray-Casting kiểm tra điểm (chuẩn hóa [0..1]) có nằm trong đa giác hay không."""
    if len(polygon) < 3:
        return False
    px, py = point
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        # Kiểm tra cạnh cắt tia ngang sang phải
        intersects = ((yi > py) != (yj > py)) and (
            px < (xj - xi) * (py - yi) / ((yj - yi) + 1e-12) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def _cross2d(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: Point, b: Point, p: Point) -> bool:
    return (
        min(a[0], b[0]) - 1e-9 <= p[0] <= max(a[0], b[0]) + 1e-9
        and min(a[1], b[1]) - 1e-9 <= p[1] <= max(a[1], b[1]) + 1e-9
    )


def segments_intersect(p1: Point, p2: Point, q1: Point, q2: Point) -> bool:
    """Kiểm tra hai đoạn thẳng p1-p2 và q1-q2 có cắt nhau hay không."""
    d1 = _cross2d(q1, q2, p1)
    d2 = _cross2d(q1, q2, p2)
    d3 = _cross2d(p1, p2, q1)
    d4 = _cross2d(p1, p2, q2)

    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and (
        (d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)
    ):
        return True
    if abs(d1) < 1e-9 and _on_segment(q1, q2, p1):
        return True
    if abs(d2) < 1e-9 and _on_segment(q1, q2, p2):
        return True
    if abs(d3) < 1e-9 and _on_segment(p1, p2, q1):
        return True
    if abs(d4) < 1e-9 and _on_segment(p1, p2, q2):
        return True
    return False


def tripwire_in_normal(line_start: Point, line_end: Point) -> Point:
    """
    Trả về vector pháp tuyến đơn vị chỉ đúng hướng 'in' của vạch đếm tripwire.
    Khớp toán học 100% với detect_line_crossing (side_curr > side_prev).
    """
    dx = line_end[0] - line_start[0]
    dy = line_end[1] - line_start[1]
    length = (dx * dx + dy * dy) ** 0.5
    if length < 1e-9:
        return (0.0, 1.0)
    return (-dy / length, dx / length)


def detect_line_crossing(
    prev_pt: Point,
    curr_pt: Point,
    line_start: Point,
    line_end: Point,
) -> Optional[str]:
    """
    Xác định hướng cắt qua vạch tripwire:
    - Trả về 'in' nếu đối tượng băng từ phía dương sang âm (hoặc trái -> phải theo pháp tuyến).
    - Trả về 'out' nếu băng theo chiều ngược lại.
    - Trả về None nếu không cắt đoạn thẳng vạch đếm.
    """
    if not segments_intersect(prev_pt, curr_pt, line_start, line_end):
        return None
    side_prev = _cross2d(line_start, line_end, prev_pt)
    side_curr = _cross2d(line_start, line_end, curr_pt)
    if abs(side_curr - side_prev) < 1e-9:
        return None
    return "in" if side_curr > side_prev else "out"


def compute_iou(
    box_a: Tuple[float, float, float, float],
    box_b: Tuple[float, float, float, float],
) -> float:
    """Tính chỉ số IoU giữa 2 bounding box [x1, y1, x2, y2]."""
    ix1 = max(box_a[0], box_b[0])
    iy1 = max(box_a[1], box_b[1])
    ix2 = min(box_a[2], box_b[2])
    iy2 = min(box_a[3], box_b[3])
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    denom = area_a + area_b - inter
    return inter / denom if denom > 0.0 else 0.0


class HomographyCalibrator:
    """
    Hiệu chuẩn phối cảnh mặt đường (Bird's-Eye View) từ 4 góc chuẩn hóa [0..1]
    sang hệ tọa độ mặt phẳng mét thực tế (real_width_m × real_length_m) để đo tốc độ km/h chính xác.
    """

    def __init__(
        self,
        quad_norm: Sequence[Point],
        real_width_m: float,
        real_length_m: float,
    ):
        if len(quad_norm) != 4:
            raise ValueError("HomographyCalibrator cần đúng 4 đỉnh tứ giác chuẩn hóa.")
        self.real_width_m = max(1.0, float(real_width_m))
        self.real_length_m = max(1.0, float(real_length_m))
        src = np.array([[float(x), float(y)] for x, y in quad_norm], dtype=np.float32)
        dst = np.array(
            [
                [0.0, 0.0],
                [self.real_width_m, 0.0],
                [self.real_width_m, self.real_length_m],
                [0.0, self.real_length_m],
            ],
            dtype=np.float32,
        )
        self._matrix = cv2.getPerspectiveTransform(src, dst)

    def to_world_meters(self, norm_pt: Point) -> Optional[Point]:
        """Chiếu điểm chân đế chuẩn hóa [0..1] xuống tọa độ mét thực tế (X_m, Y_m) trên mặt đường."""
        x, y = float(norm_pt[0]), float(norm_pt[1])
        m = self._matrix
        denom = m[2, 0] * x + m[2, 1] * y + m[2, 2]
        if abs(denom) < 1e-6:
            return None
        wx = (m[0, 0] * x + m[0, 1] * y + m[0, 2]) / denom
        wy = (m[1, 0] * x + m[1, 1] * y + m[1, 2]) / denom
        return (float(wx), float(wy))
