"""Bộ lập kế hoạch hành động đa nhà cung cấp LLM + Multimodal Vision (nhìn ảnh PNG Set-of-Mark [1..N])."""

from __future__ import annotations

import base64
import json
import re
import time
from pathlib import Path
from typing import Any

import httpx

from browser_agent.browser.driver import PageObservation
from browser_agent.config import Settings
from browser_agent.domain.schemas import AgentAction, ProviderChoice, StepRecord

_CF_BLOCKED_UNTIL: float = 0.0
_MAX_VISION_IMAGE_BYTES = 2_000_000


def _cf_quota_blocked() -> bool:
    return time.monotonic() < _CF_BLOCKED_UNTIL


def _trip_cf_breaker(seconds: float = 120.0) -> None:
    global _CF_BLOCKED_UNTIL
    _CF_BLOCKED_UNTIL = time.monotonic() + seconds


def encode_screenshot_base64(screenshot_path: Path | None) -> str | None:
    """Đọc ảnh chụp màn hình PNG Set-of-Mark [1..N] và mã hóa base64 gửi cho model Multimodal Vision."""

    if screenshot_path is None or not screenshot_path.exists():
        return None
    try:
        raw = screenshot_path.read_bytes()
        if not raw or len(raw) > _MAX_VISION_IMAGE_BYTES:
            return None
        return base64.b64encode(raw).decode("ascii")
    except OSError:
        return None


def _format_dom_compact(obs: PageObservation) -> str:
    lines = []
    for el in obs.elements[:80]:
        parts = [f"[{el.element_id}] <{el.tag}>"]
        if el.input_type:
            parts.append(f"type={el.input_type}")
        if el.text:
            parts.append(f'"{el.text[:85]}"')
        if el.placeholder:
            parts.append(f'placeholder="{el.placeholder[:45]}"')
        if el.value:
            parts.append(f'val="{el.value[:40]}"')
        if el.href and el.href.startswith(("http://", "https://")):
            parts.append(f"href={el.href[:400]}")
        if el.options:
            parts.append(f"options={el.options[:6]}")
        if el.is_sensitive:
            parts.append("[NHẠY CẢM]")
        lines.append(" ".join(parts))
    return "\n".join(lines)


def _extract_json_action(raw: str) -> AgentAction | None:
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text)
    cand = fenced.group(1) if fenced else text
    s = cand.find("{")
    e = cand.rfind("}")
    if s != -1 and e > s:
        cand = cand[s : e + 1]
    try:
        data = json.loads(cand)
        if not isinstance(data, dict):
            return None
        # Chấp nhận trường rỗng null mà LLM hay trả khi chọn action="done" hoặc "click"
        for str_key in ("url", "text", "option", "reason", "final_answer"):
            if data.get(str_key) is None:
                data[str_key] = ""
        if data.get("direction") not in ("down", "up"):
            data["direction"] = "down"
        if data.get("extracted_items") is None:
            data["extracted_items"] = []
        return AgentAction.model_validate(data)
    except Exception:
        return None


class MultiProviderBrowserPlanner:
    """Chọn hành động tiếp theo từ ảnh PNG Set-of-Mark [1..N] + DOM, hỗ trợ Multimodal Vision & fallback mượt."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def decide_next_action(
        self,
        *,
        goal: str,
        obs: PageObservation,
        history: list[StepRecord],
        step_index: int = 1,
        max_steps: int = 12,
        force_done: bool = False,
        use_ai: bool = True,
        use_vision: bool = True,
        preferred_provider: ProviderChoice = "auto",
    ) -> tuple[AgentAction, str, bool]:
        if use_ai and preferred_provider != "heuristic":
            order = self._resolve_provider_order(preferred_provider)
            image_b64 = encode_screenshot_base64(obs.screenshot_path) if use_vision else None
            for prov in order:
                if image_b64 is not None:
                    act = self._call_llm(
                        prov,
                        goal=goal,
                        obs=obs,
                        history=history,
                        step_index=step_index,
                        max_steps=max_steps,
                        force_done=force_done,
                        image_b64=image_b64,
                    )
                    if act is not None:
                        if force_done:
                            act.action = "done"
                        return act, f"{prov}-vision", True
                    # Nếu Cloudflare đã bị ngắt mạch 429 thì bỏ qua text call luôn để không chờ thêm
                    if prov == "cloudflare" and _cf_quota_blocked():
                        continue
                act = self._call_llm(
                    prov,
                    goal=goal,
                    obs=obs,
                    history=history,
                    step_index=step_index,
                    max_steps=max_steps,
                    force_done=force_done,
                    image_b64=None,
                )
                if act is not None:
                    if force_done:
                        act.action = "done"
                    return act, prov, False

        # Chế độ Smart Heuristic Navigator: vận hành chính xác trên Sandbox và trích xuất web công khai khi không có LLM
        act_h = self._plan_heuristic(goal=goal, obs=obs, history=history)
        if force_done:
            act_h.action = "done"
        return act_h, "heuristic", False

    def _resolve_provider_order(self, preferred: ProviderChoice) -> list[str]:
        avail = [p for p in self.settings.available_providers if p != "heuristic"]
        if preferred != "auto":
            return [preferred] if preferred in avail else []
        ordered = []
        for p in avail:
            if p == "cloudflare" and _cf_quota_blocked():
                continue
            ordered.append(p)
        return ordered

    def _build_prompt(
        self,
        goal: str,
        obs: PageObservation,
        history: list[StepRecord],
        *,
        step_index: int = 1,
        max_steps: int = 12,
        force_done: bool = False,
        has_image: bool = False,
    ) -> tuple[str, str]:
        remaining = max(0, max_steps - step_index)
        vision_note = (
            "- BẠN ĐANG NHÌN TRỰC TIẾP ẢNH CHỤP MÀN HÌNH ĐÍNH KÈM đã dán sẵn nhãn số [1..N] lên từng nút/ô nhập. "
            "Hãy kết hợp quan sát hình ảnh (nhận diện sản phẩm, giá tiền, nút icon không ghi chữ, dấu X tắt popup) "
            "với danh sách DOM rút gọn bên dưới.\n"
            if has_image
            else ""
        )
        if force_done:
            budget_note = (
                "- BẮT BUỘC KẾT THÚC NGAY BÂY GIỜ: PHẢI trả `action='done'`. "
                "Tổng hợp TẤT CẢ sản phẩm, giá tiền, thông số và liên kết tốt nhất bạn nhìn thấy trên màn hình hiện tại "
                "cùng các bước trước đó vào `final_answer` (viết rõ ràng từng gạch đầu dòng bằng tiếng Việt) và điền danh sách bảng vào `extracted_items`.\n"
            )
        elif remaining <= 2:
            budget_note = (
                f"- CẢNH BÁO NGÂN SÁCH BƯỚC: đang ở bước {step_index}/{max_steps} (chỉ còn {remaining} bước). "
                "KHÔNG đi lạc hay tìm kiếm lại từ đầu nữa; nếu màn hình đã có sản phẩm/dữ liệu khớp mục tiêu, hãy trả `action='done'` ngay với danh sách gợi ý chi tiết!\n"
            )
        else:
            budget_note = (
                f"- Đang ở bước {step_index}/{max_steps}. Không lặp lại từ khóa tìm kiếm đã gõ ở bước trước.\n"
                "- ĐỌC KỸ MỌI VẾ TRONG MỤC TIÊU: chỉ chọn `action='done'` khi đã hoàn thành TẤT CẢ các hành động được yêu cầu! "
                "Nếu khách yêu cầu 'thêm vào giỏ hàng', 'mua', 'đến trang checkout/thanh toán' hoặc 'điền form', TUYỆT ĐỐI KHÔNG dừng sớm ở trang danh sách sản phẩm — hãy bấm mở sản phẩm phù hợp, bấm Thêm vào giỏ hàng rồi đi tới trang giỏ hàng / checkout (khi gặp nút thanh toán cuối cùng, hệ thống HITL sẽ tự dừng hỏi khách).\n"
                "- Ngược lại, nếu khách CHỈ yêu cầu tìm kiếm / gợi ý / so sánh / đọc tin, hãy trả `action='done'` ngay khi thấy 3–5 kết quả chuẩn kèm giá & link thật.\n"
                "- Nếu trang đang hiện CAPTCHA, chặn chống bot hoặc BẮT ĐĂNG NHẬP tài khoản mới xem được (như Shopee buyer/login): KHÔNG bấm 'Thử lại' hay về trang chủ vòng vo — hãy trả ngay `action='done'` với `final_answer` ghi rõ 'Trang yêu cầu xác minh CAPTCHA / đăng nhập tài khoản để tiếp tục' để hệ thống tạm dừng giữ cửa sổ cho người dùng tự đăng nhập/xác minh!\n"
            )

        system = (
            "Bạn là Mây Pilot — AI Browser Automation Agent điều khiển trình duyệt qua nhãn Set-of-Mark [1..N]. "
            "Chỉ trả về DUY NHẤT 1 JSON hợp lệ (không giải thích ngoài JSON) theo mẫu:\n"
            '{"action":"click|type|select|scroll|navigate|extract|done","element_id":1,"url":"","text":"","option":"","direction":"down","reason":"lý do ngắn tiếng Việt","extracted_items":[],"final_answer":""}\n'
            "Quy tắc:\n"
            f"{vision_note}"
            f"{budget_note}"
            "- Không lặp lại hành động đã làm. KIỂM TRA ĐÚNG ĐỐI TƯỢNG & ĐỊA ĐIỂM: TUYỆT ĐỐI KHÔNG chọn hay trả về kết quả sai địa điểm hoặc sai loại sản phẩm (ví dụ khách tìm Hạ Long thì KHÔNG ĐƯỢC trả khách sạn ở Hà Nội; khách tìm bàn phím thì KHÔNG ĐƯỢC trả iPad). Nếu trang hiện tại hiển thị sai địa điểm/sản phẩm, hãy `navigate` thẳng tới trang đúng hoặc báo thẳng chưa thấy kết quả khớp!\n"
            "- Khi chọn `action='done'`, `final_answer` PHẢI cụ thể, hữu ích (có tên sản phẩm/mức giá/điểm nổi bật + đường link thật) và `extracted_items` chứa mảng các object có khóa rõ ràng như `{\"tên\": \"...\", \"giá\": \"...\", \"link\": \"https://...\"}`.\n"
            "- QUAN TRỌNG VỀ ĐƯỜNG LINK: với mỗi sản phẩm/bài viết, PHẢI chép ĐÚNG `href=` thật có trong danh sách DOM (hoặc `TRANG HIỆN TẠI` nếu là trang chi tiết); TUYỆT ĐỐI KHÔNG tự bịa đường dẫn!"
        )
        hist_lines = [
            f"Bước {h.step_index} ({h.url}): {h.action.action} el={h.action.element_id} text={h.action.text!r} -> {h.status} ({h.result_note[:90]})"
            for h in history[-10:]
        ]
        user = (
            f"MỤC TIÊU: {goal}\n"
            f"TIẾN ĐỘ: Bước {step_index}/{max_steps}\n"
            f"TRANG HIỆN TẠI: {obs.title} ({obs.url})\n"
            f"LỊCH SỬ CÁC BƯỚC ĐÃ LÀM:\n{chr(10).join(hist_lines) or '(chưa có)'}\n\n"
            f"PHẦN TỬ TƯƠNG TÁC [1..N]:\n{_format_dom_compact(obs)}\n\n"
            f"VĂN BẢN HIỂN THỊ (rút gọn):\n{obs.visible_text[:2000]}"
        )
        return system, user

    def _build_openai_user_content(self, user_text: str, image_b64: str | None) -> Any:
        if not image_b64:
            return user_text
        return [
            {"type": "text", "text": user_text},
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{image_b64}"},
            },
        ]

    def _call_llm(
        self,
        provider: str,
        *,
        goal: str,
        obs: PageObservation,
        history: list[StepRecord],
        step_index: int = 1,
        max_steps: int = 12,
        force_done: bool = False,
        image_b64: str | None = None,
    ) -> AgentAction | None:
        has_image = bool(image_b64)
        system, user = self._build_prompt(
            goal,
            obs,
            history,
            step_index=step_index,
            max_steps=max_steps,
            force_done=force_done,
            has_image=has_image,
        )
        timeout = self.settings.llm_timeout_seconds

        try:
            with httpx.Client(timeout=timeout) as client:
                if provider == "gemini" and self.settings.gemini_api_key:
                    url = (
                        f"https://generativelanguage.googleapis.com/v1beta/models/"
                        f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
                    )
                    parts: list[dict[str, Any]] = [{"text": f"{system}\n\n{user}"}]
                    if image_b64:
                        parts.append(
                            {
                                "inlineData": {
                                    "mimeType": "image/png",
                                    "data": image_b64,
                                }
                            }
                        )
                    resp = client.post(
                        url,
                        json={
                            "contents": [{"parts": parts}],
                            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1600},
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    cand_parts = data["candidates"][0]["content"]["parts"]
                    text_chunks = [
                        str(p["text"])
                        for p in cand_parts
                        if isinstance(p, dict) and p.get("text") and not p.get("thought")
                    ]
                    txt = "\n".join(text_chunks) if text_chunks else str(cand_parts[0].get("text", ""))
                    return _extract_json_action(txt)

                if provider == "groq" and self.settings.groq_api_key:
                    model_id = self.settings.groq_vision_model if has_image else self.settings.groq_model
                    resp = client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {self.settings.groq_api_key}"},
                        json={
                            "model": model_id,
                            "temperature": 0.1,
                            "max_tokens": 700,
                            "messages": [
                                {"role": "system", "content": system},
                                {"role": "user", "content": self._build_openai_user_content(user, image_b64)},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    return _extract_json_action(resp.json()["choices"][0]["message"]["content"])

                if provider == "ollama" and self.settings.ollama_base_url:
                    base = self.settings.ollama_base_url.rstrip("/")
                    model_id = self.settings.ollama_vision_model if has_image else self.settings.ollama_model
                    resp = client.post(
                        f"{base}/v1/chat/completions",
                        json={
                            "model": model_id,
                            "temperature": 0.1,
                            "messages": [
                                {"role": "system", "content": system},
                                {"role": "user", "content": self._build_openai_user_content(user, image_b64)},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    return _extract_json_action(resp.json()["choices"][0]["message"]["content"])

                if provider == "cloudflare" and self.settings.cloudflare_ready:
                    model_id = self.settings.cf_vision_model if has_image else self.settings.cf_model
                    resp = client.post(
                        f"https://api.cloudflare.com/client/v4/accounts/{self.settings.cf_account_id}/ai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {self.settings.cf_api_token}"},
                        json={
                            "model": model_id,
                            "temperature": 0.1,
                            "max_tokens": 700,
                            "messages": [
                                {"role": "system", "content": system},
                                {"role": "user", "content": self._build_openai_user_content(user, image_b64)},
                            ],
                        },
                    )
                    if resp.status_code == 429:
                        _trip_cf_breaker()
                        return None
                    resp.raise_for_status()
                    return _extract_json_action(resp.json()["choices"][0]["message"]["content"])
        except Exception as exc:
            if provider == "cloudflare" and ("429" in str(exc) or "neurons" in str(exc).lower()):
                _trip_cf_breaker()
            return None
        return None

    def _plan_heuristic(self, *, goal: str, obs: PageObservation, history: list[StepRecord]) -> AgentAction:
        """Bộ điều hướng thông minh xác định cho Sandbox (Mây Shop / Mây Portal) & trích xuất web công khai."""

        g = goal.lower()
        vis = obs.visible_text
        done_actions = {(h.action.action, h.action.element_id, h.action.option, h.action.text) for h in history}

        # 1. KỊCH BẢN MÂY SHOP SANDBOX
        if "/sandbox" in obs.url and "/portal" not in obs.url:
            # Nếu đã thấy biên lai đặt hàng thành công -> xong!
            if "Đặt hàng thành công" in vis or "#MP-2026-" in vis:
                return AgentAction(
                    action="done",
                    reason="Đã xác nhận biên lai đặt hàng thành công trên Mây Shop.",
                    extracted_items=obs.cards[:4],
                    final_answer="Đã hoàn tất quy trình tìm sản phẩm, thêm vào giỏ và xác nhận đơn hàng (#MP-2026-8801) sau khi bạn phê duyệt HITL.",
                )

            # Lọc danh mục nếu mục tiêu nhắc tới Bàn phím / Tai nghe / Laptop
            cat_select = next((e for e in obs.elements if e.tag == "select" and "Tất cả danh mục" in " ".join(e.options)), None)
            wanted_cat = None
            if "bàn phím" in g:
                wanted_cat = "Bàn phím"
            elif "tai nghe" in g:
                wanted_cat = "Tai nghe"
            elif "laptop" in g:
                wanted_cat = "Laptop"

            if wanted_cat and cat_select and cat_select.value != wanted_cat:
                if ("select", cat_select.element_id, wanted_cat, "") not in done_actions:
                    return AgentAction(
                        action="select",
                        element_id=cat_select.element_id,
                        option=wanted_cat,
                        reason=f"Lọc danh mục '{wanted_cat}' đúng theo yêu cầu người dùng.",
                    )

            # Sắp xếp giá thấp -> cao nếu mục tiêu hỏi "rẻ nhất" / "thấp đến cao"
            sort_select = next((e for e in obs.elements if e.tag == "select" and "Giá thấp đến cao" in " ".join(e.options)), None)
            if any(k in g for k in ("rẻ nhất", "thấp nhất", "giá thấp", "sắp xếp")) and sort_select and sort_select.value != "asc":
                if ("select", sort_select.element_id, "Giá thấp đến cao", "") not in done_actions:
                    return AgentAction(
                        action="select",
                        element_id=sort_select.element_id,
                        option="Giá thấp đến cao",
                        reason="Sắp xếp sản phẩm từ giá thấp đến cao để chọn mẫu rẻ nhất.",
                    )

            # Nếu chỉ yêu cầu trích xuất/so sánh giá (không yêu cầu mua/thanh toán)
            wants_checkout = any(k in g for k in ("mua", "đặt hàng", "thanh toán", "giỏ hàng", "checkout"))
            if not wants_checkout and obs.cards:
                return AgentAction(
                    action="done",
                    reason="Đã lọc và thu thập xong danh sách sản phẩm hiển thị trên trang.",
                    extracted_items=obs.cards,
                    final_answer=f"Đã trích xuất {len(obs.cards)} sản phẩm khớp yêu cầu (rẻ nhất: {obs.cards[0].get('title')} — {obs.cards[0].get('price')}).",
                )

            # Thêm sản phẩm đầu tiên vào giỏ nếu giỏ đang trống (0 sản phẩm)
            if "Giỏ hàng: 0 sản phẩm" in vis:
                add_btn = next((e for e in obs.elements if e.tag == "button" and "Thêm vào giỏ" in e.text), None)
                if add_btn:
                    return AgentAction(
                        action="click",
                        element_id=add_btn.element_id,
                        reason=f"Thêm sản phẩm phù hợp nhất vào giỏ hàng ({add_btn.text}).",
                    )

            # Mở khung thanh toán nếu chưa hiện nút "Xác nhận thanh toán"
            pay_btn = next((e for e in obs.elements if e.tag == "button" and "Xác nhận thanh toán" in e.text), None)
            if pay_btn is None:
                open_cart = next((e for e in obs.elements if e.tag == "button" and "Mở giỏ hàng" in e.text), None)
                if open_cart:
                    return AgentAction(
                        action="click",
                        element_id=open_cart.element_id,
                        reason="Mở biểu mẫu thông tin giao hàng và thanh toán.",
                    )

            # Đã thấy nút nhạy cảm "Xác nhận thanh toán" -> chọn bấm (sẽ được Safety Gate chặn chờ HITL!)
            if pay_btn is not None:
                return AgentAction(
                    action="click",
                    element_id=pay_btn.element_id,
                    reason="Chuẩn bị bấm nút 'Xác nhận thanh toán đơn hàng' (cần người dùng duyệt HITL).",
                )

        # 2. KỊCH BẢN MÂY PORTAL SANDBOX
        if "/sandbox/portal" in obs.url:
            if "Đã tiếp nhận yêu cầu triển khai" in vis or "#REQ-2026-" in vis:
                rows = obs.tables[0] if obs.tables else []
                return AgentAction(
                    action="done",
                    reason="Đã gửi yêu cầu triển khai thành công sau khi duyệt HITL.",
                    extracted_items=rows,
                    final_answer="Đã trích xuất bảng giá hạ tầng GPU và gửi yêu cầu triển khai thành công (#REQ-2026-09).",
                )

            wants_submit = any(k in g for k in ("gửi", "nộp", "đăng ký", "yêu cầu"))
            if not wants_submit and obs.tables:
                rows = obs.tables[0]
                return AgentAction(
                    action="done",
                    reason="Đã trích xuất đầy đủ bảng giá hạ tầng GPU trên Mây Portal.",
                    extracted_items=rows,
                    final_answer=f"Đã trích xuất bảng giá gồm {len(rows)} gói dịch vụ GPU từ Mây Portal.",
                )

            comp_input = next((e for e in obs.elements if e.tag == "input" and "công ty" in e.placeholder.lower()), None)
            if comp_input and not comp_input.value:
                return AgentAction(
                    action="type",
                    element_id=comp_input.element_id,
                    text="Công ty Công nghệ Mây AI",
                    reason="Điền tên công ty vào biểu mẫu đăng ký cấp phát GPU.",
                )

            submit_btn = next((e for e in obs.elements if e.tag == "button" and "Gửi yêu cầu" in e.text), None)
            if submit_btn:
                return AgentAction(
                    action="click",
                    element_id=submit_btn.element_id,
                    reason="Bấm nút 'Gửi yêu cầu triển khai' (hành động nhạy cảm, chờ duyệt HITL).",
                )

        # 3. TRANG WEB CÔNG KHAI THẬT (VnExpress, Tuổi Trẻ, Dân Trí, CafeF, DuckDuckGo, Wikipedia, Hacker News...)
        # Lọc các liên kết bài viết thực sự (ưu tiên URL bài báo .html/.htm/.chn hoặc có đường dẫn sâu, bỏ menu trên cùng y < 120)
        article_links = [
            el
            for el in obs.elements
            if el.tag == "a"
            and len(el.text) >= 24
            and el.href.startswith("http")
            and el.href.rstrip("/") != obs.url.rstrip("/")
            and el.bbox.get("y", 0) >= 115
            and not any(
                skip in el.text.lower()
                for skip in ("đăng nhập", "đăng ký", "liên hệ", "quảng cáo", "điều khoản", "chính sách", "cookie", "sign in")
            )
            and not any(
                skip_u in el.href.lower()
                for skip_u in ("javascript:", "/login", "/register", "facebook.com", "youtube.com/channel", "duckduckgo.com/y.js")
            )
        ]
        # Ưu tiên bài viết chi tiết (.html, .htm, .chn) trước các trang chuyên mục
        article_links.sort(
            key=lambda e: (
                0 if any(ext in e.href.lower() for ext in (".html", ".htm", ".chn", "/wiki/")) else 1,
                e.bbox.get("y", 9999),
            )
        )

        is_search_page = "duckduckgo.com" in obs.url or "wikipedia.org/w/index.php" in obs.url
        is_news_home = (
            any(host in obs.url for host in ("vnexpress.net", "tuoitre.vn", "dantri.com.vn", "cafef.vn", "thanhnien.vn"))
            and obs.url.rstrip("/").count("/") <= 3
        )
        already_clicked_article = any(h.action.action == "click" for h in history)

        # Bước 1 trên trang tìm kiếm hoặc trang chủ báo: bấm mở bài viết nóng / kết quả đầu tiên để đọc thật!
        if (is_search_page or is_news_home) and not already_clicked_article and article_links:
            top_link = article_links[0]
            return AgentAction(
                action="click",
                element_id=top_link.element_id,
                reason=f"Bấm mở bài viết nổi bật nhất để đọc chi tiết: \"{top_link.text[:90]}\".",
            )

        # Nếu đang ở trang bài viết chi tiết (có đoạn văn thực tế) -> tóm tắt nội dung thật!
        if obs.paragraphs and (already_clicked_article or not is_news_home):
            headline = obs.headline or obs.title
            lead_paragraphs = obs.paragraphs[:3]
            summary_body = "\n\n".join(lead_paragraphs)
            rows = [
                {"mục": "Tiêu đề", "nội_dung": headline},
                {"mục": "Nguồn", "nội_dung": obs.url},
                *[
                    {"mục": f"Đoạn {i}", "nội_dung": p}
                    for i, p in enumerate(obs.paragraphs[:5], start=1)
                ],
            ]
            return AgentAction(
                action="done",
                reason=f"Đã mở và đọc trực tiếp nội dung bài viết '{headline[:80]}'.",
                extracted_items=rows,
                final_answer=f"【{headline}】\n\n{summary_body}\n\nNguồn: {obs.url}",
            )

        if obs.tables:
            rows = obs.tables[0][:10]
            return AgentAction(
                action="done",
                reason="Đã trích xuất dữ liệu bảng trực tiếp từ trang web hiện tại.",
                extracted_items=rows,
                final_answer=f"Đã trích xuất {len(rows)} dòng dữ liệu từ trang '{obs.title}' ({obs.url}).",
            )

        pick_links = article_links[:10] if article_links else [
            el for el in obs.elements if el.tag == "a" and len(el.text) >= 18
        ][:10]
        links_data = [
            {"stt": idx, "tiêu_đề": e.text, "liên_kết": e.href}
            for idx, e in enumerate(pick_links, start=1)
        ]
        top_preview = "\n".join(f"• {row['tiêu_đề']}" for row in links_data[:5])
        return AgentAction(
            action="done",
            reason=f"Đã đọc và rút trích {len(links_data)} mục nổi bật trên '{obs.title}'.",
            extracted_items=links_data,
            final_answer=(
                f"Các mục nổi bật trên {obs.title}:\n{top_preview}\n\nNguồn: {obs.url}"
                if top_preview
                else f"Đã mở trang '{obs.title}' ({obs.url}) và nhận diện {len(obs.elements)} phần tử."
            ),
        )
