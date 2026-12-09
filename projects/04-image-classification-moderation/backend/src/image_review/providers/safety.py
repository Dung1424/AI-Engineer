"""Adapter NSFW tùy chọn. Thiếu model luôn trả chưa đánh giá, không coi là an toàn."""

import hashlib
import json
import re

from image_review.domain.schemas import Safety
from image_review.providers.bundles import file_sha256

MODEL_NAME = "Falconsai/nsfw_image_detection"


def assess_safety(image, enabled, directory):
    if not enabled:
        return Safety(
            status="not_configured",
            model=MODEL_NAME,
            message="Model nội dung nhạy cảm chưa bật. Cần người duyệt đánh giá bằng mắt.",
        )
    if not (directory / "model.safetensors").is_file():
        return Safety(
            status="unavailable",
            model=MODEL_NAME,
            message="Chưa có bundle NSFW safetensors local. Không tự tải trong request.",
        )
    try:
        manifest = json.loads((directory / "manifest.json").read_text())
        if manifest["model_id"] != MODEL_NAME or not re.fullmatch(
            r"[a-f0-9]{40}", manifest["revision"]
        ):
            raise ValueError("Manifest model không hợp lệ.")
        hashes = {}
        for filename in ["config.json", "preprocessor_config.json", "model.safetensors"]:
            digest = file_sha256(directory / filename)
            if digest != manifest["files"][filename]:
                raise ValueError("Model bundle đã thay đổi sau khi chuẩn bị.")
            hashes[filename] = digest
        fingerprint = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
        import torch
        from transformers import AutoImageProcessor, AutoModelForImageClassification

        processor = AutoImageProcessor.from_pretrained(
            directory, local_files_only=True, trust_remote_code=False
        )
        model = AutoModelForImageClassification.from_pretrained(
            directory, local_files_only=True, trust_remote_code=False, use_safetensors=True
        )
        labels = {int(index): str(label).lower() for index, label in model.config.id2label.items()}
        if set(labels) != {0, 1} or set(labels.values()) != {"normal", "nsfw"}:
            raise ValueError("Bundle không có đúng schema normal/nsfw.")
        model.eval()
        with torch.inference_mode():
            probabilities = model(**processor(images=image, return_tensors="pt")).logits.softmax(
                dim=-1
            )[0]
        nsfw_index = next(index for index, label in labels.items() if label == "nsfw")
        return Safety(
            status="ready",
            model=MODEL_NAME,
            fingerprint=fingerprint,
            revision=manifest["revision"],
            nsfw_score=float(probabilities[nsfw_index]),
            message="Model hai lớp normal/nsfw; chưa đánh giá các chính sách khác, chưa được hiệu chỉnh trên dữ liệu của bạn.",
        )
    except Exception:
        return Safety(
            status="error",
            model=MODEL_NAME,
            message="Model NSFW chưa chạy được. Không suy ra nội dung an toàn từ lỗi này.",
        )
