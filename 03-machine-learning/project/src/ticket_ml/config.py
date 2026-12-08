"""Giao ước đặc trưng và cấu hình dùng chung cho train và inference."""

from pathlib import Path

STAGE_ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = STAGE_ROOT / "data" / "tickets.csv"
OUTPUT_DIR = STAGE_ROOT / "outputs" / "ticket-capstone"
NUMERIC_FEATURES = ["message_length", "previous_contacts"]
CATEGORICAL_FEATURES = ["channel", "customer_tier"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "needs_follow_up"
MODEL_VERSION = "ticket-follow-up-v1"
RANDOM_STATE = 42
