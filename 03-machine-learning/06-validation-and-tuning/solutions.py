"""Đáp án chọn threshold trên các nhãn/score validation được truyền vào."""
import math
from sklearn.metrics import f1_score, precision_score

def choose_threshold(actual, probabilities, thresholds):
    """List cùng độ dài, actual 0/1; tối đa F1, rồi precision, rồi threshold cao; sai báo ValueError."""
    if not actual or len(actual) != len(probabilities) or not set(actual).issubset({0, 1}) or not thresholds:
        raise ValueError("Cần nhãn/score cùng độ dài và ít nhất một threshold.")
    if not all(math.isfinite(value) and 0 <= value <= 1 for value in [*probabilities, *thresholds]):
        raise ValueError("Score và threshold phải trong [0,1].")
    records = []
    for threshold in thresholds:
        predicted = [int(value >= threshold) for value in probabilities]
        records.append((f1_score(actual, predicted, zero_division=0), precision_score(actual, predicted, zero_division=0), threshold))
    return max(records)[2]
