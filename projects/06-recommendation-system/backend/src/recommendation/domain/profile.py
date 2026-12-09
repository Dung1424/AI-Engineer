"""Trọng số là chính sách của baseline; lượt xem không phải đánh giá yêu thích."""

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


def signal_weight(state):
    if state.get("hidden", False):
        return 0.0
    return float(min(state.get("views", 0), 3) + 4 * bool(state.get("liked", False)))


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
