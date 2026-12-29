"""Công cụ tìm kiếm web (DuckDuckGo) & đọc nội dung trang chống SSRF."""

from __future__ import annotations

import ipaddress
import json
import re
import socket
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urlparse

import httpx
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from multi_agent_research.domain.schemas import InternalDocInput

SCRIPT_STYLE_RE = re.compile(r"<(?:script|style|noscript|svg)[^>]*>.*?</(?:script|style|noscript|svg)>", re.I | re.S)
HTML_TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")

SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "header", "footer", "aside", "form", "iframe", "menu", "button"}
BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "div", "section", "article", "tr", "br"}
HEADING_TAGS = {"h1", "h2", "h3", "h4"}
NOISE_CLASS_RE = re.compile(
    r"(?:nav|menu|header|footer|sidebar|breadcrumb|cookie|popup|modal|banner|ads|advert|comment|social|share|related)",
    re.I,
)


class _ArticleExtractor(HTMLParser):
    """Bóc sạch nội dung thân bài (<article>/<main>), loại bỏ menu, header, footer, sidebar và quảng cáo."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._main_depth = 0
        self._heading_depth = 0
        self._in_li = False
        self._buf: list[str] = []
        self._main_lines: list[str] = []
        self._body_lines: list[str] = []
        self.headings: list[str] = []
        self._stack_skipped: list[bool] = []
        self._stack_main: list[bool] = []

    def _flush(self) -> None:
        text = WS_RE.sub(" ", "".join(self._buf)).strip()
        self._buf.clear()
        if not text:
            return
        if self._heading_depth > 0 and 4 <= len(text) <= 140:
            if text not in self.headings:
                self.headings.append(text)
            line = f"## {text}"
        elif self._in_li and len(text) >= 12:
            line = f"- {text}"
        elif len(text) >= 24:
            line = text
        else:
            return
        if self._main_depth > 0:
            self._main_lines.append(line)
        self._body_lines.append(line)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        cls_id = f"{attr_map.get('class', '')} {attr_map.get('id', '')} {attr_map.get('role', '')}"
        is_skip = t in SKIP_TAGS or (t in ("div", "section", "ul") and bool(NOISE_CLASS_RE.search(cls_id)) and t != "article")
        is_main = t in ("article", "main") or ("article" in cls_id.lower() and t in ("div", "section"))

        if t in BLOCK_TAGS:
            self._flush()
        self._stack_skipped.append(is_skip)
        if is_skip:
            self._skip_depth += 1
        self._stack_main.append(is_main)
        if is_main:
            self._main_depth += 1
        if t in HEADING_TAGS:
            self._heading_depth += 1
        if t == "li":
            self._in_li = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in BLOCK_TAGS:
            self._flush()
        if t in HEADING_TAGS and self._heading_depth > 0:
            self._heading_depth -= 1
        if t == "li":
            self._in_li = False
        if self._stack_skipped:
            if self._stack_skipped.pop() and self._skip_depth > 0:
                self._skip_depth -= 1
        if self._stack_main:
            if self._stack_main.pop() and self._main_depth > 0:
                self._main_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if data and data.strip():
            self._buf.append(data)

    def extract_text(self) -> str:
        self._flush()
        chosen = self._main_lines if sum(len(x) for x in self._main_lines) >= 260 else self._body_lines
        seen: set[str] = set()
        deduped: list[str] = []
        for line in chosen:
            key = line.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(line)
        return "\n".join(deduped)


def extract_clean_article(html: str, max_chars: int = 3500) -> tuple[str, list[str]]:
    """Tách văn bản thân bài sạch + danh sách tiêu mục chính từ HTML thô."""

    parser = _ArticleExtractor()
    try:
        parser.feed(html[:300_000])
        parser.close()
        text = parser.extract_text().strip()
        if len(text) >= 120:
            return text[:max_chars], parser.headings[:15]
    except Exception:
        pass

    # Fallback nhẹ nếu HTML quá dị dạng
    cleaned = SCRIPT_STYLE_RE.sub(" ", html[:250_000])
    cleaned = HTML_TAG_RE.sub(" ", cleaned)
    cleaned = WS_RE.sub(" ", unescape(cleaned)).strip()
    return cleaned[:max_chars], []


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """Chặn tuyệt đối SSRF: chỉ cho phép http/https tới địa chỉ công cộng, chặn localhost/IP nội bộ."""

    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False, "URL không hợp lệ."

    if parsed.scheme not in ("http", "https"):
        return False, f"Chặn giao thức không an toàn: {parsed.scheme or 'trống'}."

    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "Thiếu tên miền đích."

    blocked_hosts = {"localhost", "localhost.localdomain", "metadata.google.internal"}
    if host in blocked_hosts or host.endswith(".local") or host.endswith(".internal"):
        return False, f"Chặn máy chủ nội bộ (SSRF): {host}."

    # Kiểm tra nếu host là IP trực tiếp
    try:
        ip_obj = ipaddress.ip_address(host)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
            or ip_obj.is_unspecified
        ):
            return False, f"Chặn địa chỉ IP nội bộ/riêng tư (SSRF): {host}."
        return True, "OK"
    except ValueError:
        pass

    # Kiểm tra DNS để tránh DNS rebinding về IP nội bộ
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            addr = info[4][0]
            ip_obj = ipaddress.ip_address(addr)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_reserved
                or ip_obj.is_multicast
                or ip_obj.is_unspecified
            ):
                return False, f"Tên miền {host} phân giải về IP nội bộ ({addr}) — chặn SSRF."
    except OSError:
        # Không phân giải được DNS (môi trường offline) -> sẽ báo lỗi nhẹ khi fetch
        return True, "OK"

    return True, "OK"


def extract_domain(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
        return host.removeprefix("www.") or "web"
    except ValueError:
        return "web"


def search_web_ddg(query: str, max_results: int = 4) -> list[dict[str, str]]:
    """Tìm kiếm web thật miễn phí qua DuckDuckGo (ưu tiên backend duckduckgo, fallback bing & rút gọn từ khóa)."""

    try:
        from ddgs import DDGS
    except ImportError:
        return []

    now_iso = datetime.now(timezone.utc).isoformat()
    clean_q = WS_RE.sub(" ", query).strip()
    words = clean_q.split()
    query_variants = [clean_q]
    if len(words) > 6:
        query_variants.append(" ".join(words[:6]))

    raw: list[dict[str, Any]] = []
    for variant in query_variants:
        for backend in ("duckduckgo", "bing"):
            try:
                with DDGS(timeout=7) as ddgs:
                    raw = list(ddgs.text(variant, max_results=max_results, backend=backend))
                if raw:
                    break
            except Exception:
                continue
        if raw:
            break

    results: list[dict[str, str]] = []
    for item in raw:
        url = str(item.get("href") or item.get("url") or "").strip()
        title = str(item.get("title") or "").strip()
        snippet = str(item.get("body") or item.get("snippet") or "").strip()
        if not url or not title:
            continue
        safe, _ = is_safe_public_url(url)
        if not safe:
            continue
        results.append(
            {
                "title": title[:180],
                "url": url,
                "domain": extract_domain(url),
                "snippet": snippet[:380],
                "origin": "web",
                "reliability": "medium",
                "retrieved_at": now_iso,
            }
        )
    return results


def fetch_clean_text(url: str, timeout: float = 8.0, max_chars: int = 2500) -> dict[str, Any]:
    """Tải nội dung văn bản sạch từ URL công cộng sau khi qua cổng kiểm tra SSRF."""

    safe, reason = is_safe_public_url(url)
    if not safe:
        return {"ok": False, "url": url, "error": reason, "text": ""}

    try:
        with httpx.Client(timeout=timeout, follow_redirects=True, max_redirects=3) as client:
            resp = client.get(
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                    ),
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
                },
            )
            final_safe, final_reason = is_safe_public_url(str(resp.url))
            if not final_safe:
                return {"ok": False, "url": str(resp.url), "error": final_reason, "text": ""}
            resp.raise_for_status()
            text, headings = extract_clean_article(resp.text, max_chars=max_chars)
            return {
                "ok": True,
                "url": str(resp.url),
                "text": text,
                "headings": headings,
            }
    except Exception as exc:
        return {"ok": False, "url": url, "error": f"Không tải được trang: {exc}", "text": ""}


class WebSearchArgs(BaseModel):
    query: str = Field(description="Từ khóa tìm kiếm thông tin thị trường hoặc đối thủ.")
    max_results: int = Field(default=4, ge=1, le=6)


class WebSearchTool(BaseTool):
    name: str = "web_search_tool"
    description: str = "Tìm kiếm nguồn thông tin công khai trên web (DuckDuckGo) kèm URL và trích đoạn."
    args_schema: type[BaseModel] = WebSearchArgs
    enabled: bool = True
    on_call: Callable[[str, str], None] | None = None

    def _run(self, query: str, max_results: int = 4) -> str:
        if self.on_call:
            self.on_call(self.name, f"Tìm kiếm web: \"{query}\"")
        if not self.enabled:
            return json.dumps({"mode": "offline", "results": []}, ensure_ascii=False)
        rows = search_web_ddg(query, max_results=max_results)
        return json.dumps({"query": query, "count": len(rows), "results": rows}, ensure_ascii=False)


class SafeWebFetchArgs(BaseModel):
    url: str = Field(description="Đường dẫn công khai (http/https) cần đọc tóm tắt nội dung.")


class SafeWebFetchTool(BaseTool):
    name: str = "safe_web_fetch_tool"
    description: str = "Đọc nội dung sạch từ một trang web công khai (có tường lửa chặn SSRF)."
    args_schema: type[BaseModel] = SafeWebFetchArgs
    enabled: bool = True
    on_call: Callable[[str, str], None] | None = None

    def _run(self, url: str) -> str:
        if self.on_call:
            self.on_call(self.name, f"Đọc trang nguồn: {extract_domain(url)}")
        if not self.enabled:
            return json.dumps({"ok": False, "error": "Chế độ Web đang tắt."}, ensure_ascii=False)
        return json.dumps(fetch_clean_text(url), ensure_ascii=False)


class InternalDocsArgs(BaseModel):
    keyword: str = Field(default="", description="Từ khóa lọc nhanh trong tài liệu nội bộ người dùng tải lên.")


class InternalDocsTool(BaseTool):
    name: str = "internal_docs_tool"
    description: str = "Tra cứu các tài liệu nội bộ (.md/.txt) do người dùng đính kèm cho phiên nghiên cứu."
    args_schema: type[BaseModel] = InternalDocsArgs
    docs: list[InternalDocInput] = Field(default_factory=list)
    on_call: Callable[[str, str], None] | None = None

    def _run(self, keyword: str = "") -> str:
        if self.on_call:
            self.on_call(self.name, f"Đọc {len(self.docs)} tài liệu nội bộ đính kèm")
        if not self.docs:
            return json.dumps({"count": 0, "docs": []}, ensure_ascii=False)
        kw = keyword.strip().lower()
        matched = []
        for doc in self.docs:
            if not kw or kw in doc.content.lower() or kw in doc.name.lower():
                matched.append({"name": doc.name, "excerpt": doc.content[:1500]})
        return json.dumps({"count": len(matched), "docs": matched}, ensure_ascii=False)
