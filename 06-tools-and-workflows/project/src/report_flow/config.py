"""Đường dẫn và ngân sách của bài học."""

from pathlib import Path

STAGE_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = STAGE_ROOT / "data"
OUTPUT_DIR = STAGE_ROOT / "outputs" / "report-capstone"
DATABASE_PATH = OUTPUT_DIR / "workflow.sqlite3"
DATASETS = {"sample-sales": "sample-sales.csv", "invalid-sales": "invalid-sales.csv"}
MAX_BYTES = 100_000
MAX_ROWS = 1000
MAX_STEPS = 8
WORKFLOW_VERSION = 1
