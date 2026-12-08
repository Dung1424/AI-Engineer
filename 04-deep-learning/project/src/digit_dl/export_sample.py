"""Xuất một ảnh từ tập test để thử giao ước API, không dùng để chọn model."""
import argparse
from pathlib import Path
from digit_dl.config import OUTPUT_DIR
from digit_dl.data import load_splits
from digit_dl.preprocessing import digit_to_image

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--position", type=int, default=0)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR / "sample.png")
    args = parser.parse_args()
    splits = load_splits()
    if not 0 <= args.position < len(splits.test):
        parser.error("Vị trí phải nằm trong tập test.")
    index = splits.test[args.position]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    digit_to_image(splits.images[index]).save(args.output, format="PNG")
    print("Ảnh mẫu:", args.output.resolve(), "; nhãn thật:", int(splits.labels[index]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
