"""Đọc, kiểm tra giao ước và chia dữ liệu; không fit tiền xử lý tại đây."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from ticket_ml.config import FEATURES, NUMERIC_FEATURES, RANDOM_STATE, TARGET


@dataclass
class DatasetSplits:
    train: pd.DataFrame
    validation: pd.DataFrame
    test: pd.DataFrame


def load_dataset(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    required = ["ticket_id", *FEATURES, TARGET]
    if set(frame.columns) != set(required):
        raise ValueError("CSV cần đúng các cột: " + ", ".join(required))
    if frame.empty or frame["ticket_id"].isna().any() or frame["ticket_id"].duplicated().any():
        raise ValueError("Dữ liệu không được rỗng; mã ticket phải có và duy nhất.")
    if frame[TARGET].isna().any() or set(frame[TARGET].unique()) != {0, 1}:
        raise ValueError("Nhãn phải có đủ hai lớp 0 và 1, không thiếu hoặc ngoài miền.")
    for name in NUMERIC_FEATURES:
        frame[name] = pd.to_numeric(frame[name], errors="raise")
        values = frame[name].dropna().to_numpy(dtype=float)
        lower, upper = (1, 10000) if name == "message_length" else (0, 20)
        if not np.isfinite(values).all() or np.any(values < lower) or np.any(values > upper) or np.any(values != np.floor(values)):
            raise ValueError(f"Cột {name} cần số nguyên hữu hạn trong [{lower}, {upper}] hoặc để trống.")
    for name, allowed in [("channel", {"email", "chat", "phone"}), ("customer_tier", {"standard", "premium"})]:
        if not set(frame[name].dropna().unique()).issubset(allowed):
            raise ValueError(f"Cột {name} có nhóm không thuộc giao ước.")
    frame[TARGET] = frame[TARGET].astype(int)
    return frame


def split_dataset(frame: pd.DataFrame, seed: int = RANDOM_STATE) -> DatasetSplits:
    """Dữ liệu giả lập là IID; dự án thật có nhóm/thời gian phải đổi cách chia."""
    training_pool, test = train_test_split(frame, test_size=.2, stratify=frame[TARGET], random_state=seed)
    train, validation = train_test_split(training_pool, test_size=.25, stratify=training_pool[TARGET], random_state=seed)
    return DatasetSplits(train.copy(), validation.copy(), test.copy())
