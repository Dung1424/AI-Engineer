"""Đáp án đối chiếu cách chia IID có stratify."""
import numpy as np
from sklearn.model_selection import train_test_split

def split_indices(labels, seed=42):
    """Nhãn 0/1, đủ mẫu mỗi lớp; trả train/validation/test theo tỷ lệ 60/20/20."""
    labels = np.asarray(labels)
    if labels.ndim != 1 or len(labels) < 10 or set(labels.tolist()) != {0, 1}:
        raise ValueError("Cần nhãn nhị phân 1D và đủ mẫu để chia.")
    indices = np.arange(len(labels))
    pool, test = train_test_split(indices, test_size=.2, stratify=labels, random_state=seed)
    train, validation = train_test_split(pool, test_size=.25, stratify=labels[pool], random_state=seed)
    return {"train": train.tolist(), "validation": validation.tolist(), "test": test.tolist()}
