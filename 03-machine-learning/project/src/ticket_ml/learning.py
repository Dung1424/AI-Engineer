"""Hàm phụ cho các lab; project train/API dùng các lớp riêng."""

import pandas as pd
from sklearn.model_selection import train_test_split

from ticket_ml.config import DATA_PATH, STAGE_ROOT
from ticket_ml.data import load_dataset, split_dataset


def ticket_splits():
    return split_dataset(load_dataset(DATA_PATH))


def meal_splits():
    frame = pd.read_csv(STAGE_ROOT / "data" / "meals.csv")
    pool, test = train_test_split(frame, test_size=.2, random_state=42)
    train, validation = train_test_split(pool, test_size=.25, random_state=42)
    return train, validation, test
