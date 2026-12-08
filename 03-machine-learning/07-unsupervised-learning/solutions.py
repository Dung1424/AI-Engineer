"""Đáp án gán tâm gần nhất và chiếu vector sau khi center."""
import numpy as np

def assign_clusters(points, centers):
    """Hai ma trận hữu hạn không rỗng, cùng số cột; trả chỉ số tâm, hòa chọn chỉ số thấp."""
    points, centers = np.asarray(points, dtype=float), np.asarray(centers, dtype=float)
    if points.ndim != 2 or centers.ndim != 2 or not points.size or not centers.size or points.shape[1] != centers.shape[1]:
        raise ValueError("Cần hai bảng điểm cùng số chiều.")
    if not np.isfinite(points).all() or not np.isfinite(centers).all():
        raise ValueError("Điểm phải hữu hạn.")
    return np.argmin(np.sum((points[:, None, :] - centers[None, :, :]) ** 2, axis=2), axis=1)

def project_points(points, mean, direction):
    """Center bằng mean cho trước, chiếu lên direction đã chuẩn norm; sai shape/0/nan báo ValueError."""
    points, mean, direction = np.asarray(points, dtype=float), np.asarray(mean, dtype=float), np.asarray(direction, dtype=float)
    if points.ndim != 2 or mean.ndim != 1 or direction.ndim != 1 or not points.size or mean.shape != direction.shape or points.shape[1] != len(mean):
        raise ValueError("Shape điểm, mean và hướng không khớp.")
    if not all(np.isfinite(value).all() for value in [points, mean, direction]) or np.linalg.norm(direction) == 0:
        raise ValueError("Cần dữ liệu hữu hạn và hướng khác 0.")
    return (points - mean) @ (direction / np.linalg.norm(direction))
