"""Chính sách trọng số hồ sơ có Recency Time-Decay; lượt xem tách biệt với yêu thích."""

from datetime import datetime, timezone

PRESETS = {
    "foundation": [
        {"item_id": "python-basics", "operation": "view"},
        {"item_id": "math-vectors", "operation": "like", "value": True},
    ],
    "backend": [
        {"item_id": "python-api", "operation": "like", "value": True},
        {"item_id": "python-env", "operation": "view"},
        {"item_id": "workflow-testing", "operation": "view"},
    ],
    "vision": [
        {"item_id": "vision-cnn", "operation": "like", "value": True},
        {"item_id": "vision-quality", "operation": "view"},
    ],
}


def signal_weight(state, now=None, half_life_days: float = 0.0):
    if state.get("hidden", False):
        return 0.0
    base = float(min(state.get("views", 0), 3) + 4 * bool(state.get("liked", False)))
    if base <= 0.0 or half_life_days <= 0.0:
        return base
    updated_raw = state.get("updated_at")
    if not updated_raw:
        return base
    try:
        updated_dt = datetime.fromisoformat(updated_raw)
        if updated_dt.tzinfo is None:
            updated_dt = updated_dt.replace(tzinfo=timezone.utc)
        ref = now or datetime.now(timezone.utc)
        age_days = max(0.0, (ref - updated_dt).total_seconds() / 86400.0)
        decay = max(0.35, 0.5 ** (age_days / half_life_days))
        return round(base * decay, 4)
    except ValueError:
        return base


def apply_change(state, change):
    """Trả trạng thái mới, không sửa object đầu vào."""
    updated = dict(state)
    operation = change["operation"]
    if operation == "view":
        updated["views"] = min(updated["views"] + 1, 3)
    elif operation == "like":
        updated["liked"] = change["value"]
    elif operation == "hide":
        updated["hidden"] = change["value"]
    else:
        raise ValueError("Thao tác chưa được hỗ trợ.")
    return updated
