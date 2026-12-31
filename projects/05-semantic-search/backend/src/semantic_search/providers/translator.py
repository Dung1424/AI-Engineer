"""Dịch truy vấn tìm ảnh tiếng Việt -> mô tả tiếng Anh ngắn cho OpenCLIP (Cloudflare LLM + fallback từ điển offline)."""

import json
import os
import re
import ssl
import time
from collections import OrderedDict
from urllib.parse import urlsplit

import httpx

OFFLINE_EXPANSIONS = {
    "cảnh đẹp": [
        "a photo of a tropical beach with turquoise ocean and blue sky",
        "a photo of a traditional pagoda tower overlooking a scenic lake",
        "a photo of colorful blooming flowers in a green garden",
    ],
    "phong cảnh": [
        "a photo of a tropical beach coastline and ocean waves",
        "a photo of a historic temple pavilion by a lake and mountains",
    ],
    "thư giãn": [
        "a photo of a calm tropical beach and ocean",
        "a photo of a warm cup of latte coffee on a table",
        "a photo of colorful flowers in a peaceful garden",
    ],
    "không gian thư giãn": [
        "a photo of a peaceful tropical beach and turquoise sea",
        "a photo of a cozy cup of latte art coffee",
    ],
    "phụ kiện": [
        "a photo of sunglasses",
        "a photo of a mechanical wristwatch",
        "a photo of a travel backpack",
    ],
    "phụ kiện đi chơi": [
        "a photo of sunglasses fashion portrait",
        "a photo of a travel backpack",
        "a photo of stylish sneakers shoes",
    ],
    "quà tặng công nghệ": [
        "a photo of over-ear headphones",
        "a photo of a vintage film camera",
        "a photo of a mechanical wristwatch",
    ],
}

OFFLINE_GLOSSARY = [
    ("phi hành gia", "astronaut"),
    ("bộ đồ vũ trụ", "spacesuit"),
    ("màu cam", "orange"),
    ("màu hồng", "pink"),
    ("màu đỏ", "red"),
    ("màu xanh lá", "green"),
    ("màu xanh dương", "blue"),
    ("màu vàng", "yellow"),
    ("màu trắng", "white"),
    ("màu đen", "black"),
    ("bông hoa", "flower"),
    ("hoa cúc", "daisy flower"),
    ("hoa hồng", "rose flower"),
    ("khu vườn", "garden"),
    ("vườn hoa", "flower garden"),
    ("kiến trúc truyền thống", "traditional architecture building"),
    ("kiến trúc", "architecture building"),
    ("tòa tháp", "pagoda tower"),
    ("cột đỏ", "red columns"),
    ("chân dung", "portrait"),
    ("phụ nữ", "woman female"),
    ("người đàn ông", "man"),
    ("con chó", "dog"),
    ("chú chó", "dog"),
    ("con mèo", "cat"),
    ("chú mèo", "cat"),
    ("ảnh mờ", "blurred photo"),
    ("làm mờ", "blurred"),
    ("bãi cỏ", "grass"),
    ("bãi biển", "tropical beach ocean"),
    ("biển", "beach ocean sea"),
    ("giày thể thao", "sneakers athletic shoes"),
    ("giày", "shoes sneakers"),
    ("balo", "backpack bag"),
    ("kính râm", "sunglasses"),
    ("kính mát", "sunglasses"),
    ("máy tính", "laptop computer"),
    ("bàn làm việc", "desk workspace laptop"),
    ("tai nghe", "headphones"),
    ("máy ảnh", "camera"),
    ("đồng hồ", "wristwatch"),
    ("cà phê", "coffee cup latte"),
    ("phở bò", "vietnamese pho noodle soup bowl"),
    ("phở", "pho noodle soup bowl"),
    ("bánh ngọt", "cake dessert pastry"),
    ("bánh", "cake pastry"),
    ("dâu tây", "strawberry"),
    ("hoa", "flower"),
    ("chó", "dog"),
    ("mèo", "cat"),
    ("nhà", "building house"),
    ("cây", "tree plant"),
    ("vườn", "garden"),
    ("cột", "columns"),
    ("cam", "orange"),
    ("hồng", "pink"),
    ("đỏ", "red"),
    ("xanh", "blue green"),
    ("mờ", "blurred"),
]


def _resolve_proxy(settings):
    value = settings.cloudflare_proxy_url.get_secret_value().strip()
    if not value and settings.cloudflare_use_environment_proxy:
        value = next(
            (
                os.environ[k].strip()
                for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY")
                if os.environ.get(k, "").strip()
            ),
            "",
        )
    if not value:
        return None
    url = urlsplit(value)
    if url.scheme not in {"http", "https"} or not url.hostname or url.query or url.fragment:
        return None
    if url.path not in {"", "/"}:
        return None
    _ = url.port
    return value


def _resolve_tls(settings):
    if not settings.cloudflare_use_environment_proxy:
        return True
    for key in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"):
        path = os.environ.get(key, "").strip()
        if path and os.path.isfile(path):
            return ssl.create_default_context(cafile=path)
    return True


def needs_translation(query: str) -> bool:
    """Kiểm tra nhanh câu tìm kiếm có chứa dấu tiếng Việt hoặc từ tiếng Việt phổ biến hay không."""
    cleaned = (query or "").strip()
    if not cleaned:
        return False
    if any(ord(ch) > 127 for ch in cleaned):
        return True
    low = cleaned.lower()
    return any(
        re.search(rf"\b{re.escape(term)}\b", low)
        for term in ("bong hoa", "phi hanh gia", "kien truc", "mau hong", "con cho", "con meo")
    )


def offline_translate_vi_to_en(query: str) -> str:
    text = (query or "").strip().lower()
    matched = []
    for vi, en in OFFLINE_GLOSSARY:
        if vi in text:
            matched.append(en)
            text = text.replace(vi, " ")
    if matched:
        return "a photo of " + " ".join(dict.fromkeys(matched))
    return query.strip()


def offline_expand_vi(query: str) -> list[str]:
    low = (query or "").strip().lower()
    for phrase, variants in OFFLINE_EXPANSIONS.items():
        if phrase in low:
            return list(variants)
    return []


def _parse_translation_json(raw: str) -> tuple[str, list[str]]:
    text = (raw or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(text[start : end + 1])
            if isinstance(obj, dict):
                primary = re.sub(r'["`\n]+', " ", str(obj.get("primary") or "")).strip()[:160]
                variants = []
                for v in obj.get("variants") or []:
                    cleaned = re.sub(r'["`\n]+', " ", str(v or "")).strip()[:160]
                    if cleaned and cleaned.lower() != primary.lower():
                        variants.append(cleaned)
                if primary:
                    return primary, variants[:3]
        except ValueError:
            pass
    cleaned = re.sub(r'["`\n]+', " ", text).strip()[:160]
    return cleaned, []


class QueryTranslator:
    """Dịch và mở rộng ý định truy vấn (Query Expansion) tiếng Việt sang tiếng Anh cho OpenCLIP."""

    def __init__(self, settings, transport=None):
        self.settings = settings
        self._cache = OrderedDict()
        self.client = httpx.Client(
            base_url=(
                "https://api.cloudflare.com/client/v4/accounts/"
                f"{settings.cloudflare_account_id}/ai/v1/"
            ),
            headers={
                "Authorization": f"Bearer {settings.cloudflare_api_token.get_secret_value()}",
            },
            timeout=settings.translator_timeout_seconds,
            transport=transport,
            proxy=_resolve_proxy(settings) if transport is None else None,
            verify=_resolve_tls(settings) if transport is None else True,
            trust_env=False,
            follow_redirects=False,
        )

    def close(self):
        self.client.close()

    def is_configured(self) -> bool:
        return bool(
            self.settings.translator_enabled
            and self.settings.cloudflare_account_id.strip()
            and self.settings.cloudflare_api_token.get_secret_value().strip()
        )

    def status(self) -> dict:
        if not self.settings.translator_enabled:
            return {"state": "disabled", "message": "Dịch truy vấn Việt → Anh đang tắt."}
        if not self.is_configured():
            return {
                "state": "offline_glossary",
                "message": "Chưa cấu hình Cloudflare; dùng từ điển offline + khớp tiêu đề/tag tiếng Việt.",
            }
        return {
            "state": "configured",
            "model": self.settings.cloudflare_translation_model,
            "message": "Đã bật dịch tự động truy vấn tiếng Việt sang tiếng Anh cho OpenCLIP.",
        }

    def translate_for_clip(self, query: str) -> dict:
        original = (query or "").strip()
        if not original or not needs_translation(original):
            return {
                "original": original,
                "translated": original,
                "used": False,
                "provider": "passthrough",
                "latency_ms": 0,
            }
        cached = self._cache.get(original.lower())
        if cached is not None:
            return {**cached, "cached": True}

        if not self.is_configured():
            translated = offline_translate_vi_to_en(original)
            expansions = offline_expand_vi(original)
            result = {
                "original": original,
                "translated": translated,
                "expansions": expansions,
                "used": translated.lower() != original.lower() or bool(expansions),
                "provider": "offline_glossary",
                "latency_ms": 0,
            }
            self._remember(original.lower(), result)
            return result

        started = time.perf_counter()
        try:
            response = self.client.post(
                "chat/completions",
                json={
                    "model": self.settings.cloudflare_translation_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You translate Vietnamese image search queries into English OpenCLIP prompts. "
                                "Return ONLY valid JSON: {\"primary\": \"a photo of ...\", \"variants\": [...]}.\n"
                                "Rules:\n"
                                "1. 'primary': faithful English CLIP prompt starting with 'a photo of ' (max 15 words). "
                                "NEVER invent unmentioned colors, materials, or brands (e.g. 'giày' -> 'a photo of shoes or sneakers').\n"
                                "2. 'variants': ONLY if the query is a BROAD or ABSTRACT concept (like 'cảnh đẹp', 'thư giãn', "
                                "'đồ ăn ngon', 'phụ kiện đi chơi', 'quà tặng công nghệ'), provide 2-3 concrete visual scenes "
                                "that represent that concept (e.g. 'cảnh đẹp' -> ['a photo of a tropical beach and turquoise sea', "
                                "'a photo of a scenic historic pagoda by a lake', 'a photo of colorful flowers in a garden']). "
                                "If the query is ALREADY a specific concrete object (e.g. 'con mèo', 'giày', 'tàu ngầm vàng', "
                                "'xe hơi màu đỏ'), return \"variants\": []."
                            ),
                        },
                        {"role": "user", "content": original},
                    ],
                    "temperature": 0.0,
                    "max_tokens": 140,
                },
            )
            elapsed = round((time.perf_counter() - started) * 1000)
            if response.status_code != 200:
                raise httpx.HTTPStatusError("Non-200", request=response.request, response=response)
            content = response.json()["choices"][0]["message"].get("content", "").strip()
            cleaned, variants = _parse_translation_json(content)
            if not cleaned:
                raise ValueError("Empty translation")
            result = {
                "original": original,
                "translated": cleaned,
                "expansions": variants,
                "used": True,
                "provider": "cloudflare_llm",
                "latency_ms": elapsed,
            }
            self._remember(original.lower(), result)
            return result
        except Exception:
            translated = offline_translate_vi_to_en(original)
            expansions = offline_expand_vi(original)
            return {
                "original": original,
                "translated": translated,
                "expansions": expansions,
                "used": translated.lower() != original.lower() or bool(expansions),
                "provider": "offline_fallback",
                "latency_ms": round((time.perf_counter() - started) * 1000),
            }

    def _remember(self, key: str, value: dict):
        self._cache[key] = value
        if len(self._cache) > 256:
            self._cache.popitem(last=False)
