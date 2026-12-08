"""Lưu/nạp bundle do chính project tạo, cùng giao ước và phiên bản thư viện."""

from pathlib import Path

import joblib
import sklearn

from ticket_ml.config import FEATURES


def save_bundle(path: Path, bundle: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path)


def load_bundle(path: Path) -> dict:
    # joblib dùng pickle: chỉ nạp artifact tin cậy, không nhận file model từ API.
    bundle = joblib.load(path)
    required = {"pipeline", "threshold", "model_version", "features", "sklearn_version"}
    if not isinstance(bundle, dict) or not required.issubset(bundle):
        raise ValueError("Bundle thiếu model hoặc thông tin giao ước.")
    if bundle["features"] != FEATURES:
        raise ValueError("Thứ tự/tên đặc trưng không khớp giao ước đang phục vụ.")
    if bundle["sklearn_version"] != sklearn.__version__:
        raise ValueError("Phiên bản scikit-learn khác lúc train; dùng môi trường đã lưu.")
    if not 0 <= bundle["threshold"] <= 1:
        raise ValueError("Ngưỡng trong bundle không hợp lệ.")
    return bundle
