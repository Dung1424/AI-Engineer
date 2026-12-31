"""Dịch vụ Vision LLM tùy chọn cho Offline Enrichment (Auto-Caption + OCR + Tags) và Online Stage-3 VLM Re-rank."""

import base64
import io
import json
import re
import time
from typing import Optional

import httpx
from PIL import Image

from semantic_search.domain.visual import open_rgb

DEFAULT_CATEGORIES = [
    "thời trang",
    "công nghệ",
    "ẩm thực",
    "thú cưng",
    "thiên nhiên",
    "kiến trúc",
    "chân dung",
    "nội thất",
    "tài liệu",
    "khác",
]


def _shrink_for_vlm(raw_bytes: bytes, max_side: int = 512) -> str:
    img = open_rgb(raw_bytes)
    img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=78)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _extract_json(text: str) -> Optional[dict]:
    if not text:
        return None
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except ValueError:
        return None


class VisionEnricher:
    """Hỗ trợ Gemini Vision (ưu tiên) hoặc Cloudflare Llama 4 Scout Vision; luôn fallback an toàn offline."""

    def __init__(self, settings, transport=None):
        self.settings = settings
        self.client = httpx.Client(
            timeout=getattr(settings, "vision_timeout_seconds", 20.0),
            transport=transport,
            trust_env=False,
            follow_redirects=False,
        )

    def close(self):
        self.client.close()

    def _gemini_key(self) -> str:
        secret = getattr(self.settings, "gemini_api_key", None)
        return secret.get_secret_value().strip() if secret is not None else ""

    def _cf_creds(self) -> tuple[str, str]:
        acc = (getattr(self.settings, "cloudflare_account_id", "") or "").strip()
        tok_obj = getattr(self.settings, "cloudflare_api_token", None)
        tok = tok_obj.get_secret_value().strip() if tok_obj is not None else ""
        return acc, tok

    def active_provider(self) -> str:
        if not getattr(self.settings, "vision_enabled", True):
            return "offline"
        if self._gemini_key():
            return "gemini_vision"
        acc, tok = self._cf_creds()
        if acc and tok:
            return "cloudflare_vision"
        return "offline"

    def status(self) -> dict:
        provider = self.active_provider()
        if provider == "gemini_vision":
            return {
                "state": "configured",
                "provider": provider,
                "model": self.settings.gemini_vision_model,
                "message": "Sẵn sàng Auto-Caption, OCR & VLM Re-rank bằng Gemini Vision.",
            }
        if provider == "cloudflare_vision":
            return {
                "state": "configured",
                "provider": provider,
                "model": self.settings.cloudflare_vision_model,
                "message": "Sẵn sàng Auto-Caption, OCR & VLM Re-rank bằng Cloudflare Llama 4 Scout Vision.",
            }
        return {
            "state": "offline_local",
            "provider": "local_cv",
            "message": "Đang chạy phân tích thị giác cục bộ (dHash, màu sắc, Multi-Region CLIP).",
        }

    def _call_vlm(self, prompt: str, images_b64: list[str], max_tokens: int = 320) -> tuple[str, str]:
        provider = self.active_provider()
        if provider == "gemini_vision":
            model = self.settings.gemini_vision_model
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={self._gemini_key()}"
            )
            parts = [{"text": prompt}]
            for b64 in images_b64:
                parts.append({"inlineData": {"mimeType": "image/jpeg", "data": b64}})
            res = self.client.post(
                url,
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {"temperature": 0.1, "maxOutputTokens": max_tokens},
                },
            )
            if res.status_code == 200:
                cands = res.json().get("candidates") or []
                if cands:
                    text = "".join(
                        p.get("text", "") for p in cands[0].get("content", {}).get("parts", [])
                    )
                    if text.strip():
                        return text.strip(), "gemini_vision"

        acc, tok = self._cf_creds()
        if acc and tok and getattr(self.settings, "vision_enabled", True):
            url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/v1/chat/completions"
            content = [{"type": "text", "text": prompt}]
            for b64 in images_b64:
                content.append(
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                )
            res = self.client.post(
                url,
                headers={"Authorization": f"Bearer {tok}"},
                json={
                    "model": self.settings.cloudflare_vision_model,
                    "messages": [{"role": "user", "content": content}],
                    "temperature": 0.1,
                    "max_tokens": max_tokens,
                },
            )
            if res.status_code == 200:
                text = (
                    res.json().get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if text:
                    return text, "cloudflare_vision"

        return "", "local_cv"

    def enrich_image(self, image_bytes: bytes, title: str = "") -> dict:
        """Offline Enrichment: tự động sinh caption tiếng Việt, OCR chữ trong ảnh, category và tags."""
        started = time.perf_counter()
        if self.active_provider() == "offline":
            return {
                "caption_vi": "",
                "ocr_text": "",
                "category": "",
                "tags": [],
                "provider": "local_cv",
                "latency_ms": 0,
            }
        prompt = (
            "Phân tích ảnh này cho hệ thống tìm kiếm thị giác tiếng Việt. "
            f"Tiêu đề người dùng đặt (nếu có): '{title}'. "
            "Trả về DUY NHẤT 1 JSON hợp lệ (không markdown, không giải thích thêm) với khóa:\n"
            '{"caption_vi": "mô tả ngắn 1 câu bằng tiếng Việt nêu rõ vật thể, màu sắc, bối cảnh", '
            '"ocr_text": "chữ/số/nhãn hiệu nhìn thấy rõ trong ảnh hoặc chuỗi rỗng", '
            f'"category": "chọn 1 trong: {", ".join(DEFAULT_CATEGORIES)}", '
            '"tags": ["3 đến 5 thẻ tiếng Việt ngắn không dấu #"]}'
        )
        try:
            b64 = _shrink_for_vlm(image_bytes, max_side=512)
            raw_text, used_provider = self._call_vlm(prompt, [b64], max_tokens=260)
            parsed = _extract_json(raw_text)
            if parsed:
                cat = str(parsed.get("category") or "").strip().lower()
                if cat not in DEFAULT_CATEGORIES:
                    cat = "khác" if cat else ""
                tags = [
                    str(t).strip().lstrip("#")[:28]
                    for t in (parsed.get("tags") or [])
                    if str(t).strip()
                ][:6]
                return {
                    "caption_vi": str(parsed.get("caption_vi") or "").strip()[:300],
                    "ocr_text": str(parsed.get("ocr_text") or "").strip()[:300],
                    "category": cat,
                    "tags": tags,
                    "provider": used_provider,
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                }
        except Exception:
            pass
        return {
            "caption_vi": "",
            "ocr_text": "",
            "category": "",
            "tags": [],
            "provider": "local_cv",
            "latency_ms": round((time.perf_counter() - started) * 1000),
        }

    def rerank_candidates(
        self,
        query_image_bytes: bytes,
        refine_text: str,
        candidates: list[dict],
    ) -> tuple[dict[str, dict], str, int]:
        """Online Stage 3: VLM nhìn trực tiếp ảnh truy vấn + top ứng viên để chấm lại điểm & giải thích."""
        started = time.perf_counter()
        if not candidates or self.active_provider() == "offline":
            return {}, "local_cv", 0

        top_cands = candidates[:5]
        images_b64 = [_shrink_for_vlm(query_image_bytes, max_side=384)]
        cand_lines = []
        for idx, cand in enumerate(top_cands, start=1):
            raw = cand.get("image")
            if not raw:
                continue
            images_b64.append(_shrink_for_vlm(raw, max_side=320))
            cand_lines.append(
                f"Ảnh {idx}: asset_id={cand['asset_id']} | tiêu đề='{cand['title']}' | danh mục='{cand.get('category','')}'"
            )
        if len(images_b64) < 2:
            return {}, "local_cv", 0

        refine_note = (
            f"Điều kiện tinh chỉnh bằng chữ của người dùng: '{refine_text}'. "
            if refine_text.strip()
            else ""
        )
        prompt = (
            "Ảnh đầu tiên là ẢNH TRUY VẤN của người dùng. "
            f"Các ảnh tiếp theo là {len(cand_lines)} ẢNH ỨNG VIÊN theo thứ tự:\n"
            + "\n".join(cand_lines)
            + "\n"
            + refine_note
            + "Hãy chấm mức độ phù hợp thực tế (score từ 0.0 đến 1.0) và giải thích 1 câu ngắn tiếng Việt "
            "nêu rõ giống/khác ở điểm nào (chủ thể, màu sắc, kiểu dáng, bối cảnh). "
            'Trả về DUY NHẤT JSON: {"items": [{"asset_id": "...", "score": 0.92, "reason": "..."}]}'
        )
        try:
            raw_text, used_provider = self._call_vlm(prompt, images_b64, max_tokens=420)
            parsed = _extract_json(raw_text)
            if parsed and isinstance(parsed.get("items"), list):
                out = {}
                for row in parsed["items"]:
                    aid = str(row.get("asset_id") or "").strip()
                    if not aid:
                        continue
                    try:
                        sc = max(0.0, min(1.0, float(row.get("score", 0.5))))
                    except (TypeError, ValueError):
                        sc = 0.5
                    reason = str(row.get("reason") or "").strip()[:200]
                    out[aid] = {"rerank_score": round(sc, 4), "explanation": reason}
                return out, used_provider, round((time.perf_counter() - started) * 1000)
        except Exception:
            pass
        return {}, "local_cv", round((time.perf_counter() - started) * 1000)
