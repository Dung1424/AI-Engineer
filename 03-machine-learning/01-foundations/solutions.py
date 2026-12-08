"""Đáp án đối chiếu sau khi tự làm."""

def make_xy(rows, feature_names, target_name):
    """Tách list bản ghi thành X,y đúng thứ tự; rỗng, trùng tên hoặc thiếu khóa báo ValueError."""
    if not rows or not feature_names or len(set(feature_names)) != len(feature_names) or target_name in feature_names:
        raise ValueError("Cần dữ liệu, đặc trưng không trùng và target tách khỏi đặc trưng.")
    try:
        return [[row[name] for name in feature_names] for row in rows], [row[target_name] for row in rows]
    except KeyError as exc:
        raise ValueError("Bản ghi thiếu cột đã khai báo.") from exc
