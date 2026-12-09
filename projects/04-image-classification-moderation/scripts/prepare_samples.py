"""Tạo lại hai biến thể chất lượng từ ảnh hoa đã có giấy phép, không sinh nhãn model."""

from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1] / "backend/data/samples"


def main():
    with Image.open(ROOT / "flower.jpg") as image:
        ImageEnhance.Brightness(image).enhance(0.13).save(ROOT / "dark-flower.jpg", quality=90)
        image.filter(ImageFilter.GaussianBlur(radius=12)).save(
            ROOT / "blurred-flower.jpg", quality=90
        )
    print("Đã tạo lại hai ảnh biến thể cho bài học chất lượng.")


if __name__ == "__main__":
    main()
