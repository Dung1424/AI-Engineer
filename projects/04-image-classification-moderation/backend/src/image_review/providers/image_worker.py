"""Đọc ảnh, chuẩn hóa JPEG, tính dHash, quét mã QR và chạy kiểm tra an toàn local trong process cô lập."""

import io
import json
import sys
import time
import warnings
from pathlib import Path

from PIL import Image, ImageOps

from image_review.domain.errors import AppError
from image_review.domain.policy import compute_routing_lane, evaluate
from image_review.domain.schemas import Analysis, Policy, Quality
from image_review.providers.phash import compute_dhash
from image_review.providers.qr import detect_qr_codes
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
    safety_enabled,
    safety_directory,
    canonical_input=False,
    policy=None,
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
    perceptual_hash = compute_dhash(image)
    qr = detect_qr_codes(image)
    safety = assess_safety(image, safety_enabled, safety_directory)
    active_policy = policy or Policy()
    evaluated_policy, signals, recommendation, risk_score, priority, sensitive_blur = evaluate(
        quality, safety, policy=active_policy, qr=qr
    )
    routing_lane = compute_routing_lane(signals, risk_score, safety, None, policy=active_policy)
    return Analysis(
        quality=quality,
        safety=safety,
        qr=qr,
        perceptual_hash=perceptual_hash,
        signals=signals,
        recommendation=recommendation,
        routing_lane=routing_lane,
        risk_score=risk_score,
        priority=priority,
        sensitive_blur=sensitive_blur,
        policy=evaluated_policy,
        duration_ms=round((time.perf_counter() - started) * 1000),
    )


def main():
    try:
        policy_obj = (
            Policy.model_validate_json(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] else None
        )
        result = process(
            Path(sys.argv[1]),
            Path(sys.argv[2]),
            sys.argv[3] == "1",
            Path(sys.argv[4]),
            sys.argv[5] == "1",
            policy=policy_obj,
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
