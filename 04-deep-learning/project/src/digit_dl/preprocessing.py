"""Một luồng ảnh xác định dùng chung cho dataset, đánh giá và API."""
from io import BytesIO
import warnings
import numpy as np
import torch
from PIL import Image, ImageOps, UnidentifiedImageError
from torchvision.transforms import functional as vision_functional
from digit_dl.config import MAX_IMAGE_PIXELS, PREPROCESSING

class InvalidImageError(ValueError):
    pass

class UnsupportedImageError(ValueError):
    pass

class LargeImageError(ValueError):
    pass

def prepare_image(image):
    image = ImageOps.exif_transpose(image)
    if "A" in image.getbands() or "transparency" in image.info:
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (0, 0, 0, 255))
        image = Image.alpha_composite(background, rgba).convert("RGB")
    image = image.convert("L").resize((32, 32), Image.Resampling.BILINEAR)
    tensor = vision_functional.to_tensor(image)
    return vision_functional.normalize(tensor, PREPROCESSING["mean"], PREPROCESSING["std"])

def digit_to_image(array):
    pixels = np.rint(np.asarray(array) * (255.0 / 16.0)).clip(0, 255).astype(np.uint8)
    return Image.fromarray(pixels)

def decode_image(content):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as image:
                if image.format not in {"PNG", "JPEG"}:
                    raise UnsupportedImageError("Chỉ nhận nội dung PNG hoặc JPEG.")
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    raise LargeImageError("Ảnh vượt 1,048,576 pixel.")
                image.load()
                return prepare_image(image)
    except (Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
        raise LargeImageError("Ảnh quá lớn để giải mã trong API học tập.") from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        if isinstance(exc, (UnsupportedImageError, LargeImageError)):
            raise
        raise InvalidImageError("Không giải mã được ảnh hợp lệ.") from exc
