"""Kiểm thử pipeline Visual Search chuẩn thực tế: Offline đa tín hiệu, Crop, Multisearch, Batch, VLM Re-rank, Feedback & SSRF."""

import io

import httpx
from conftest import FakeEncoder, vector
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from semantic_search.cli import initialize_database
from semantic_search.config import Settings
from semantic_search.domain.visual import (
    analyze_image_local,
    color_similarity,
    crop_image_bytes,
    dhash_similarity,
)
from semantic_search.main import create_app
from semantic_search.providers.vision import VisionEnricher


def _make_photo(bg_color, shape_color, size=(200, 160)) -> bytes:
    img = Image.new("RGB", size, bg_color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([50, 35, 150, 125], fill=shape_color)
    draw.ellipse([75, 55, 125, 105], fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def test_local_visual_signals_dhash_color_regions_and_crop():
    red_img = _make_photo((240, 240, 240), (220, 35, 35))
    blue_img = _make_photo((240, 240, 240), (30, 90, 225))

    meta_red = analyze_image_local(red_img)
    meta_blue = analyze_image_local(blue_img)

    assert len(meta_red["dhash"]) == 16
    assert dhash_similarity(meta_red["dhash"], meta_red["dhash"]) == 1.0
    assert len(meta_red["palette"]) >= 2
    assert "đỏ" in meta_red["color_names"]
    assert "xanh dương" in meta_blue["color_names"]
    assert color_similarity(meta_red["color_hist"], meta_red["color_hist"]) > 0.99
    assert color_similarity(meta_red["color_hist"], meta_blue["color_hist"]) < 0.95
    assert len(meta_red["regions"]) >= 2
    assert meta_red["regions"][0]["id"] == "full"

    cropped = crop_image_bytes(red_img, [0.25, 0.2, 0.5, 0.55])
    with Image.open(io.BytesIO(cropped)) as im:
        assert im.width < 150 and im.height < 130


def test_multipath_visual_search_crop_multisearch_rerank_feedback_and_batch(tmp_path):
    red_photo = _make_photo((245, 245, 245), (220, 35, 35))
    blue_photo = _make_photo((245, 245, 245), (30, 90, 225))

    class MultiRegionFakeEncoder(FakeEncoder):
        def index(self, kind, assets):
            dim = 384 if kind == "text" else 512
            out = []
            for idx, item in enumerate(assets):
                regions = (item.get("visual_meta_full") or {}).get("regions") or [
                    {"id": "full", "label": "Toàn ảnh", "box": [0.0, 0.0, 1.0, 1.0]}
                ]
                for r_idx, reg in enumerate(regions[:2]):
                    out.append(
                        {
                            "asset_id": item["id"],
                            "snippet": item.get("body", ""),
                            "region": reg,
                            "vector": vector(dim, (idx + r_idx) % 4),
                        }
                    )
            return out

    def mock_vlm_handler(request: httpx.Request):
        body = request.read().decode("utf-8", errors="ignore")
        if "ẢNH ỨNG VIÊN" in body:
            # Stage 3 VLM Re-rank response
            import json
            import re

            ids = re.findall(r"asset_id=([0-9a-f]{32})", body)
            items = [
                {
                    "asset_id": aid,
                    "score": 0.95 if i == len(ids) - 1 else 0.72,
                    "reason": f"VLM đối chiếu trực tiếp khớp chi tiết #{i + 1}.",
                }
                for i, aid in enumerate(ids)
            ]
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {"content": {"parts": [{"text": json.dumps({"items": items}, ensure_ascii=False)}]}}
                    ]
                },
            )
        # Offline Auto-Enrich response
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": '{"caption_vi":"Mẫu giày đỏ nổi bật","ocr_text":"RUN99","category":"thời trang","tags":["giày","màu đỏ"]}'
                                }
                            ]
                        }
                    }
                ]
            },
        )

    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "visual_v3.sqlite3",
        model_directory=tmp_path / "m",
        auto_index_on_write=True,
        translator_enabled=False,
        vision_enabled=True,
        gemini_api_key="test-key",
    )
    initialize_database(settings)
    vision = VisionEnricher(settings, transport=httpx.MockTransport(mock_vlm_handler))
    app = create_app(settings, encoder=MultiRegionFakeEncoder(), vision=vision)

    with TestClient(app, base_url="http://localhost") as client:
        # 1. Batch upload 2 ảnh (kèm auto_enrich)
        batch = client.post(
            "/api/images/upload-batch",
            data={"category": "", "auto_enrich": "true"},
            files=[
                ("files", ("giay-do.jpg", red_photo, "image/jpeg")),
                ("files", ("giay-xanh.jpg", blue_photo, "image/jpeg")),
            ],
        )
        assert batch.status_code == 201, batch.text
        assert batch.json()["added"] == 2
        assets = client.get("/api/workspace").json()["assets"]
        assert len(assets) == 2
        assert assets[0]["category"] == "thời trang"
        assert assets[0]["visual_meta"]["ocr_text"] == "RUN99"

        # 2. Stage-1 detect-regions preview
        det = client.post(
            "/api/visual/detect-regions",
            files={"file": ("query.jpg", red_photo, "image/jpeg")},
        )
        assert det.status_code == 200
        assert len(det.json()["regions"]) >= 2
        assert "đỏ" in det.json()["color_names"]

        # 3. Online 3-stage search với Crop + Multisearch + lọc màu + VLM Re-rank
        res = client.post(
            "/api/search/by-image",
            data={
                "top_k": "5",
                "min_score": "-1",
                "refine_text": "giày màu đỏ RUN99",
                "text_weight": "0.35",
                "color": "đỏ",
                "crop_x": "0.2",
                "crop_y": "0.2",
                "crop_w": "0.6",
                "crop_h": "0.6",
                "use_rerank": "true",
            },
            files={"file": ("query.jpg", red_photo, "image/jpeg")},
        )
        assert res.status_code == 200, res.text
        payload = res.json()
        assert payload["strategy"] == "multisearch_composed"
        assert len(payload["pipeline_trace"]) == 3
        assert len(payload["results"]) == 1
        top = payload["results"][0]
        assert top["title"] == "giay-do"
        assert "semantic" in top["signals"] and "color" in top["signals"]
        assert top["signals"]["rerank"] == 0.95
        assert top["reranked_by"] == "gemini_vision"
        assert "VLM đối chiếu" in top["explanation"]

        # 4. Feedback loop (Hard Positive / Negative)
        qsig = payload["query_signature"]
        fb = client.post(
            "/api/feedback",
            json={"query_signature": qsig, "asset_id": top["asset_id"], "verdict": "positive"},
        )
        assert fb.status_code == 201
        res2 = client.post(
            "/api/search/by-image",
            data={
                "top_k": "5",
                "min_score": "-1",
                "refine_text": "giày màu đỏ RUN99",
                "crop_x": "0.2",
                "crop_y": "0.2",
                "crop_w": "0.6",
                "crop_h": "0.6",
            },
            files={"file": ("query.jpg", red_photo, "image/jpeg")},
        )
        assert res2.status_code == 200
        assert res2.json()["results"][0]["feedback"] == "positive"

        # 5. SSRF Guard trên search/by-image-url
        ssrf1 = client.post(
            "/api/search/by-image-url",
            json={"url": "http://127.0.0.1:8014/api/workspace"},
        )
        assert ssrf1.status_code == 403
        ssrf2 = client.post(
            "/api/search/by-image-url",
            json={"url": "file:///etc/passwd"},
        )
        assert ssrf2.status_code == 422
