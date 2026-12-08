"""Đáp án đếm bốn ô, metric và ngưỡng; lớp dương luôn là 1."""
import math

def confusion_counts(actual, predicted):
    """Hai list nhãn 0/1 cùng độ dài >0; trả tp,fp,fn,tn, sai báo ValueError."""
    if not actual or len(actual) != len(predicted) or not set([*actual, *predicted]).issubset({0, 1}):
        raise ValueError("Cần hai list nhãn 0/1 cùng độ dài không rỗng.")
    counts = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    for truth, estimate in zip(actual, predicted):
        key = "tp" if truth == 1 and estimate == 1 else "fn" if truth == 1 else "fp" if estimate == 1 else "tn"
        counts[key] += 1
    return counts

def binary_metrics(counts):
    """Dict đúng bốn số đếm nguyên không âm; mẫu số 0 cho metric 0 theo quy ước."""
    if set(counts) != {"tp", "fp", "fn", "tn"} or any(type(value) is not int or value < 0 for value in counts.values()):
        raise ValueError("Cần đúng bốn số đếm nguyên không âm.")
    tp, fp, fn, tn = [counts[key] for key in ["tp", "fp", "fn", "tn"]]
    def divide(left, right):
        return left / right if right else 0.
    return {"accuracy": divide(tp + tn, tp + fp + fn + tn), "precision": divide(tp, tp + fp),
            "recall": divide(tp, tp + fn), "f1": divide(2 * tp, 2 * tp + fp + fn)}

def apply_threshold(probabilities, threshold):
    """List score không rỗng và threshold hữu hạn trong [0,1]; quy tắc p>=t, sai báo ValueError."""
    if not probabilities or not all(math.isfinite(value) and 0 <= value <= 1 for value in [*probabilities, threshold]):
        raise ValueError("Cần xác suất và ngưỡng hợp lệ.")
    return [int(value >= threshold) for value in probabilities]
