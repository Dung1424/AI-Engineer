"""Đáp án kiểm tra tính nhất quán của phản hồi dự đoán."""
import math

def validate_prediction_response(payload):
    """Đúng bốn khóa, score/ngưỡng [0,1], nhãn theo p>=t, version không rỗng; sai báo ValueError."""
    required = {"needs_follow_up", "predicted_probability", "threshold", "model_version"}
    if not isinstance(payload, dict) or set(payload) != required:
        raise ValueError("Phản hồi sai cấu trúc.")
    probability, threshold = payload["predicted_probability"], payload["threshold"]
    if not all(type(value) in [int, float] and math.isfinite(value) and 0 <= value <= 1 for value in [probability, threshold]):
        raise ValueError("Score/ngưỡng không hợp lệ.")
    if type(payload["needs_follow_up"]) is not int or payload["needs_follow_up"] != int(probability >= threshold):
        raise ValueError("Nhãn không khớp quy tắc ngưỡng.")
    if not isinstance(payload["model_version"], str) or not payload["model_version"].strip():
        raise ValueError("Thiếu phiên bản model.")
    return dict(payload)
