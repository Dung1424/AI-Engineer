"""Worker cô lập cho embedding MiniLM & OpenCLIP: hỗ trợ chạy 1 lần và chế độ giữ nóng (persistent --serve)."""

import base64
import io
import json
import sys
import warnings
from pathlib import Path

from PIL import Image, ImageOps

from semantic_search.domain.errors import AppError
from semantic_search.domain.visual import crop_image
from semantic_search.providers.bundles import verify_bundle

_MODEL_CACHE = {}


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


def _load_text_model(directory: Path):
    cache_key = ("text", str(directory))
    if cache_key in _MODEL_CACHE:
        return _MODEL_CACHE[cache_key]
    if not verify_bundle(directory, "text", full=True):
        raise AppError("model_unavailable", "Model chưa sẵn sàng. Chạy bước chuẩn bị model.", 503)
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(2)
    model = SentenceTransformer(
        str(directory / "text"),
        device="cpu",
        local_files_only=True,
        trust_remote_code=False,
        model_kwargs={"use_safetensors": True},
    )
    _MODEL_CACHE[cache_key] = model
    return model


def _load_image_model(directory: Path):
    cache_key = ("image", str(directory))
    if cache_key in _MODEL_CACHE:
        return _MODEL_CACHE[cache_key]
    if not verify_bundle(directory, "image", full=True):
        raise AppError("model_unavailable", "Model chưa sẵn sàng. Chạy bước chuẩn bị model.", 503)
    import open_clip
    import torch

    torch.set_num_threads(2)
    model, _, preprocess = open_clip.create_model_and_transforms(
        "ViT-B-32-quickgelu",
        pretrained=str(directory / "image/open_clip_model.safetensors"),
        device="cpu",
    )
    model.eval()
    tokenizer = open_clip.get_tokenizer("ViT-B-32-quickgelu")
    bundle = (model, preprocess, tokenizer)
    _MODEL_CACHE[cache_key] = bundle
    return bundle


def execute(payload, directory):
    action = payload["action"]
    if action == "sanitize":
        return {"image": sanitize(base64.b64decode(payload["image"]))}
    if action == "ping":
        return {"ok": True}

    kind = payload.get("kind", "image" if action == "query_image" else "text")
    if kind == "text":
        model = _load_text_model(directory)
        if action == "query":
            if len(model.tokenizer.encode(payload["query"])) > model.max_seq_length:
                raise AppError(
                    "query_too_long", "Câu tìm kiếm quá dài với model này. Hãy rút ngắn.", 422
                )
            return {"vector": model.encode(payload["query"], normalize_embeddings=True).tolist()}
        if action == "encode_texts":
            texts = [str(t or "")[:600] for t in (payload.get("texts") or [])]
            if not texts:
                return {"vectors": []}
            vecs = model.encode(
                texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False
            )
            return {"vectors": [v.tolist() for v in vecs]}
        references = []
        for asset in payload["assets"]:
            tags_line = " ".join(asset.get("tags") or [])
            full_text = (
                asset["title"] + "\n" + asset["body"] + (f"\n{tags_line}" if tags_line else "")
            )
            for snippet in text_segments(model, full_text):
                references.append({"asset_id": asset["id"], "snippet": snippet})
        if len(references) > 512:
            raise AppError(
                "too_many_chunks", "Chỉ mục local tối đa 512 đoạn. Bớt văn bản rồi thử lại.", 422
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

    import torch

    model, preprocess, tokenizer = _load_image_model(directory)
    with torch.inference_mode():
        if action == "query":
            if len(tokenizer.encode(payload["query"])) > 75:
                raise AppError("query_too_long", "Mô tả vượt 75 token CLIP. Hãy rút ngắn.", 422)
            vector = model.encode_text(tokenizer([payload["query"]]), normalize=True)[0]
            return {"vector": vector.cpu().tolist()}
        if action == "query_multi":
            queries = [str(q or "").strip() for q in (payload.get("queries") or []) if str(q or "").strip()][:4]
            if not queries:
                raise AppError("query_required", "Nhập mô tả ảnh muốn tìm.", 422)
            vecs = model.encode_text(tokenizer(queries), normalize=True)
            return {"vectors": [v.cpu().tolist() for v in vecs]}
        if action == "query_image":
            canonical_b64 = sanitize(base64.b64decode(payload["image"]))
            image = Image.open(io.BytesIO(base64.b64decode(canonical_b64))).convert("RGB")
            crop_box = payload.get("crop_box")
            if crop_box:
                image = crop_image(image, crop_box)
            vector = model.encode_image(preprocess(image).unsqueeze(0), normalize=True)[0]
            return {"vector": vector.cpu().tolist()}
        entries = []
        for asset in payload["assets"]:
            image = Image.open(io.BytesIO(base64.b64decode(asset["image"]))).convert("RGB")
            regions = asset.get("regions") or [
                {"id": "full", "label": "Toàn ảnh", "box": [0.0, 0.0, 1.0, 1.0]}
            ]
            # Mã hóa tất cả vùng (toàn ảnh + vật thể nổi bật) trong 1 batch tensor duy nhất.
            crops = [preprocess(crop_image(image, reg.get("box"))) for reg in regions[:4]]
            batch = torch.stack(crops, dim=0)
            vectors = model.encode_image(batch, normalize=True).cpu().tolist()
            for reg, vec in zip(regions[:4], vectors):
                entries.append(
                    {
                        "asset_id": asset["id"],
                        "snippet": "",
                        "region": reg,
                        "vector": vec,
                    }
                )
        return {"entries": entries}


def _safe_execute(payload, directory: Path) -> dict:
    try:
        return execute(payload, directory)
    except AppError as error:
        return {"error": {"code": error.code, "message": error.message, "status": error.status}}
    except Exception as error:
        return {
            "error": {
                "code": "inference_failed",
                "message": "Chưa chạy được model. Kiểm tra môi trường/model rồi thử lại.",
                "status": 503,
            },
            "error_type": type(error).__name__,
        }


def serve_loop(directory: Path):
    """Chế độ persistent worker: nạp model 1 lần và phục vụ nhiều request qua stdin/stdout JSONL."""
    real_stdout = sys.stdout
    # Chuyển mọi log thư viện (torch/transformers/open_clip) sang stderr để không hỏng giao thức JSON.
    sys.stdout = sys.stderr
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            result = {
                "error": {
                    "code": "invalid_worker_payload",
                    "message": "Dữ liệu gửi worker không hợp lệ.",
                    "status": 503,
                }
            }
        else:
            if payload.get("action") == "shutdown":
                break
            result = _safe_execute(payload, directory)
        real_stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
        real_stdout.flush()


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--serve":
        serve_loop(Path(sys.argv[2]))
        return
    result = _safe_execute(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[3]))
    Path(sys.argv[2]).write_text(json.dumps(result))


if __name__ == "__main__":
    main()
