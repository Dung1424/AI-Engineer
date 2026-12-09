"""Một thao tác trong process riêng: giới hạn thời gian, RAM model được trả lại khi xong."""

import base64
import io
import json
import sys
import warnings
from pathlib import Path

from PIL import Image, ImageOps

from semantic_search.domain.errors import AppError
from semantic_search.providers.bundles import verify_bundle


def sanitize(data):
    if len(data) > 5 * 1024 * 1024:
        raise AppError("image_too_large", "Ảnh tối đa 5 MiB.", 413)
    Image.MAX_IMAGE_PIXELS = 20_000_000
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    try:
        with Image.open(io.BytesIO(data)) as original:
            if original.format not in {"JPEG", "PNG", "WEBP"}:
                raise AppError("unsupported_image", "Nhận JPEG, PNG hoặc WebP tĩnh.", 415)
            if getattr(original, "n_frames", 1) != 1:
                raise AppError("animated_image", "Chưa hỗ trợ ảnh động.", 422)
            if original.width * original.height > 20_000_000 or max(original.size) > 20000:
                raise AppError("image_too_large", "Ảnh tối đa 20 triệu điểm ảnh.", 413)
            original.load()
            image = ImageOps.exif_transpose(original).convert("RGBA")
            image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), image).convert(
                "RGB"
            )
            image.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=88)
            return base64.b64encode(output.getvalue()).decode()
    except AppError:
        raise
    except Exception as error:
        raise AppError(
            "invalid_image", "Không đọc được ảnh hoặc ảnh vượt giới hạn.", 422
        ) from error


def text_segments(model, text):
    tokens = model.tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)
    offsets = tokens["offset_mapping"]
    size = model.max_seq_length - model.tokenizer.num_special_tokens_to_add()
    if not offsets:
        raise AppError("empty_text", "Văn bản không tạo được token.", 422)
    segments = []
    start = 0
    while start < len(offsets):
        end = min(start + size, len(offsets))
        # Cắt giữa một từ có thể làm tokenizer tách lại token ở mép đoạn.
        # Thu nhỏ biên đến khi chuỗi thực sự đưa vào encode vừa cửa sổ model.
        while end > start:
            snippet = text[offsets[start][0] : offsets[end - 1][1]]
            if len(model.tokenizer.encode(snippet)) <= model.max_seq_length:
                break
            end -= 1
        if end <= start:
            raise AppError("chunk_too_long", "Không chia được văn bản trong cửa sổ token.", 422)
        segments.append(snippet)
        if end == len(offsets):
            break
        start = max(start + 1, end - 24)
    return segments


def execute(payload, directory):
    action = payload["action"]
    if action == "sanitize":
        return {"image": sanitize(base64.b64decode(payload["image"]))}
    kind = payload["kind"]
    if not verify_bundle(directory, kind, full=True):
        raise AppError("model_unavailable", "Model chưa sẵn sàng. Chạy bước chuẩn bị model.", 503)
    import torch

    torch.set_num_threads(2)
    if kind == "text":
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(
            str(directory / "text"),
            device="cpu",
            local_files_only=True,
            trust_remote_code=False,
            model_kwargs={"use_safetensors": True},
        )
        if action == "query":
            if len(model.tokenizer.encode(payload["query"])) > model.max_seq_length:
                raise AppError(
                    "query_too_long", "Câu tìm kiếm quá dài với model này. Hãy rút ngắn.", 422
                )
            return {"vector": model.encode(payload["query"], normalize_embeddings=True).tolist()}
        references = []
        for asset in payload["assets"]:
            for snippet in text_segments(model, asset["title"] + "\n" + asset["body"]):
                references.append({"asset_id": asset["id"], "snippet": snippet})
        if len(references) > 256:
            raise AppError(
                "too_many_chunks", "Chỉ mục local tối đa 256 đoạn. Bớt văn bản rồi thử lại.", 422
            )
        if references:
            vectors = model.encode(
                [item["snippet"] for item in references],
                batch_size=16,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            for entry, vector in zip(references, vectors):
                entry["vector"] = vector.tolist()
        return {"entries": references}
    import open_clip

    model, _, preprocess = open_clip.create_model_and_transforms(
        "ViT-B-32-quickgelu",
        pretrained=str(directory / "image/open_clip_model.safetensors"),
        device="cpu",
    )
    model.eval()
    with torch.inference_mode():
        if action == "query":
            tokenizer = open_clip.get_tokenizer("ViT-B-32-quickgelu")
            # Không âm thầm cắt phần cuối truy vấn vượt 77 token CLIP.
            if len(tokenizer.encode(payload["query"])) > 75:
                raise AppError("query_too_long", "Mô tả vượt 75 token CLIP. Hãy rút ngắn.", 422)
            vector = model.encode_text(tokenizer([payload["query"]]), normalize=True)[0]
            return {"vector": vector.cpu().tolist()}
        entries = []
        for asset in payload["assets"]:
            image = Image.open(io.BytesIO(base64.b64decode(asset["image"]))).convert("RGB")
            vector = model.encode_image(preprocess(image).unsqueeze(0), normalize=True)[0]
            entries.append(
                {"asset_id": asset["id"], "snippet": "", "vector": vector.cpu().tolist()}
            )
        return {"entries": entries}


def main():
    try:
        result = execute(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[3]))
    except AppError as error:
        result = {"error": {"code": error.code, "message": error.message, "status": error.status}}
    except Exception as error:
        result = {
            "error": {
                "code": "inference_failed",
                "message": "Chưa chạy được model. Kiểm tra môi trường/model rồi thử lại.",
                "status": 503,
            },
            "error_type": type(error).__name__,
        }
    Path(sys.argv[2]).write_text(json.dumps(result))


if __name__ == "__main__":
    main()
