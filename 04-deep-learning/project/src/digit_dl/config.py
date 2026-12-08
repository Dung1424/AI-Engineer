"""Giao ước cố định của model và dữ liệu minh họa."""
from pathlib import Path
STAGE_ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = STAGE_ROOT / "outputs" / "digit-capstone"
CLASSES = [str(index) for index in range(10)]
PREPROCESSING = {"version": 1, "mode": "L", "size": 32, "mean": [0.5], "std": [0.5], "interpolation": "bilinear", "alpha_background": "black"}
ARCHITECTURE = "tiny_cnn_v1"
MODEL_VERSION = "digit-cnn-v1"
SEED = 42
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_IMAGE_PIXELS = 1024 * 1024
