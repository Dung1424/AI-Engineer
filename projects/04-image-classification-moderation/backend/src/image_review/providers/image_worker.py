"""Đọc ảnh và inference trong process có timeout do process cha quản lý."""

import io
import json
import sys
import time
import warnings
from pathlib import Path

from PIL import Image, ImageOps

from image_review.domain.errors import AppError
from image_review.domain.policy import evaluate
from image_review.domain.schemas import Analysis, Quality
from image_review.providers.classifier import classify
from image_review.providers.safety import assess_safety

MAX_PIXELS = 20000000


def sanitize(data):
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    try:
        with Image.open(io.BytesIO(data)) as original:
            if original.format not in {"JPEG", "PNG", "WEBP"}:
                raise AppError("unsupported_image", "Chỉ nhận ảnh JPEG, PNG hoặc WebP tĩnh.", 415)
            if getattr(original, "n_frames", 1) != 1:
                raise AppError("animated_image", "Chưa nhận ảnh động hoặc nhiều frame.", 422)
            if original.width * original.height > MAX_PIXELS or max(original.size) > 20000:
                raise AppError(
                    "image_too_large",
                    "Nhận tối đa 20 triệu điểm ảnh, mỗi cạnh không quá 20.000px.",
                    413,
                )
            original.load()
            image = ImageOps.exif_transpose(original).convert("RGBA")
            background = Image.new("RGBA", image.size, "white")
            image = Image.alpha_composite(background, image).convert("RGB")
            image.thumbnail((2560, 2560), Image.Resampling.LANCZOS)
    except AppError:
        raise
    except Exception as error:
        raise AppError(
            "invalid_image", "Không giải mã được ảnh hoặc ảnh vượt giới hạn.", 422
        ) from error
    output = io.BytesIO()
    image.save(output, format="JPEG", quality=92, optimize=True)
    # Phân tích chính ảnh JPEG sẽ lưu và hiển thị, không phải một phiên bản khác.
    canonical = output.getvalue()
    return Image.open(io.BytesIO(canonical)).convert("RGB"), canonical


def measure_quality(image):
    import numpy as np

    width, height = image.size
    gray = image.convert("L")
    gray.thumbnail((512, 512))
    values = np.asarray(gray, dtype=np.float64)
    if min(values.shape) >= 3:
        laplacian = (
            -4 * values[1:-1, 1:-1]
            + values[:-2, 1:-1]
            + values[2:, 1:-1]
            + values[1:-1, :-2]
            + values[1:-1, 2:]
        )
        sharpness = float(laplacian.var())
    else:
        sharpness = 0.0
    return Quality(
        width=width,
        height=height,
        brightness=float(values.mean()),
        contrast=float(values.std()),
        sharpness=sharpness,
        dark_fraction=float((values <= 10).mean()),
        bright_fraction=float((values >= 245).mean()),
    )


def process(
    input_path,
    output_path,
    model_directory,
    safety_enabled,
    safety_directory,
    canonical_input=False,
):
    started = time.perf_counter()
    data = input_path.read_bytes()
    if canonical_input:
        canonical = data
        image = Image.open(io.BytesIO(data)).convert("RGB")
    else:
        image, canonical = sanitize(data)
    output_path.write_bytes(canonical)
    quality = measure_quality(image)
    classification = classify(image, model_directory)
    safety = assess_safety(image, safety_enabled, safety_directory)
    policy, signals, recommendation = evaluate(quality, classification, safety)
    return Analysis(
        quality=quality,
        classification=classification,
        safety=safety,
        policy=policy,
        signals=signals,
        recommendation=recommendation,
        duration_ms=round((time.perf_counter() - started) * 1000),
    )


def main():
    try:
        result = process(
            Path(sys.argv[1]),
            Path(sys.argv[2]),
            Path(sys.argv[3]),
            sys.argv[4] == "1",
            Path(sys.argv[5]),
            sys.argv[6] == "1",
        )
        payload = {"analysis": result.model_dump()}
    except AppError as error:
        payload = {"error": {"code": error.code, "message": error.message, "status": error.status}}
    except Exception:
        payload = {
            "error": {
                "code": "analysis_failed",
                "message": "Chưa phân tích được ảnh. Kiểm môi trường và thử lại.",
                "status": 422,
            }
        }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
