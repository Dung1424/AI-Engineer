"""Vòng lặp Observe -> Ground -> Think -> Safety Guard -> HITL Pause -> Act của Mây Pilot."""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Any, Callable

from browser_agent.agent.llm_planner import MultiProviderBrowserPlanner
from browser_agent.browser.driver import PlaywrightBrowserDriver
from browser_agent.config import Settings
from browser_agent.domain.safety import (
    detect_captcha_wall,
    detect_sensitive_action,
    is_allowed_browser_url,
    is_repeated_action,
)
from browser_agent.domain.schemas import (
    AgentAction,
    PendingApproval,
    PilotEvent,
    RunRecord,
    StepRecord,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _snap_to_verified_url(candidate: str, seen_urls: set[str], fallback_url: str) -> str:
    """Đối chiếu URL AI trả ra với tập URL thật từng xuất hiện trong phiên (chống 404 do cắt cụt hoặc bịa slug)."""

    cand = candidate.strip().rstrip(".,;)")
    if not cand.startswith(("http://", "https://")):
        return cand
    if cand in seen_urls or cand.rstrip("/") in {u.rstrip("/") for u in seen_urls}:
        return cand

    # 1. Nếu là tiền tố bị cắt cụt của một URL thật đã thấy (vd: ...hyperwork-silent -> ...hyperwork-silentkey)
    prefix_matches = [u for u in seen_urls if u.startswith(cand) and len(u) > len(cand)]
    if prefix_matches:
        return min(prefix_matches, key=len)

    # 2. Khớp cùng domain + độ tương đồng slug cao nhất
    try:
        from urllib.parse import urlparse

        cp = urlparse(cand)
        c_host = (cp.hostname or "").lower()
        c_path = cp.path.lower().strip("/")
        c_tokens = [t for t in c_path.replace("/", "-").split("-") if len(t) >= 2]
        best_u = ""
        best_score = 0.0
        for u in seen_urls:
            up = urlparse(u)
            if (up.hostname or "").lower() != c_host:
                continue
            u_path = up.path.lower().strip("/")
            if not u_path:
                continue
            u_tokens = set(t for t in u_path.replace("/", "-").split("-") if len(t) >= 2)
            if not c_tokens or not u_tokens:
                continue
            overlap = sum(1 for t in c_tokens if t in u_tokens or any(ut.startswith(t) for ut in u_tokens))
            score = overlap / max(len(c_tokens), 1)
            if score > best_score:
                best_score = score
                best_u = u
        if best_u and best_score >= 0.7:
            return best_u
    except Exception:
        pass

    return fallback_url if fallback_url.startswith(("http://", "https://")) else cand


def _enrich_extracted_links(
    items: list[dict[str, Any]],
    obs: Any,
    seen_urls: set[str] | None = None,
    seen_link_pairs: list[tuple[str, str]] | None = None,
) -> list[dict[str, Any]]:
    """Tự động đối chiếu & khóa 100% đường link thật từ DOM toàn phiên vào từng sản phẩm/mục rút trích (chống 404)."""

    if not items:
        return items
    known_urls = set(seen_urls or set())
    dom_links: list[tuple[str, str]] = list(seen_link_pairs or [])
    for el in getattr(obs, "elements", []):
        if el.tag == "a" and el.href and el.href.startswith(("http://", "https://")):
            known_urls.add(el.href)
            if len(el.text) >= 6:
                dom_links.append((el.text.lower(), el.href))
    page_url = str(getattr(obs, "url", "") or "")
    if page_url.startswith(("http://", "https://")):
        known_urls.add(page_url)

    enriched: list[dict[str, Any]] = []
    for row in items:
        if not isinstance(row, dict):
            continue
        item = dict(row)
        has_link = False
        for k, v in list(item.items()):
            if isinstance(v, str) and v.strip().startswith(("http://", "https://")):
                has_link = True
                item[k] = _snap_to_verified_url(v, known_urls, page_url)

        if not has_link:
            title_cand = ""
            for k in ("tên", "ten", "name", "title", "tiêu_đề", "sản_phẩm", "product", "gói"):
                if isinstance(item.get(k), str) and len(item[k].strip()) >= 4:
                    title_cand = item[k].strip().lower()
                    break
            matched_href = ""
            if title_cand:
                tokens = [w for w in title_cand.split() if len(w) >= 2]
                best_score = 0
                for txt_l, href in dom_links:
                    if title_cand in txt_l or txt_l in title_cand:
                        matched_href = href
                        break
                    score = sum(1 for tok in tokens if tok in txt_l)
                    if score > best_score and score >= min(2, len(tokens)):
                        best_score = score
                        matched_href = href
            if matched_href:
                item["link"] = matched_href
            elif page_url.startswith(("http://", "https://")) and "/sandbox" not in page_url:
                item["link"] = page_url
        enriched.append(item)
    return enriched


def _ground_answer_urls(answer: str, seen_urls: set[str], fallback_url: str) -> str:
    """Sửa mọi URL bị cắt cụt/nhầm trong final_answer về đúng URL thật đã quan sát trong phiên."""

    if not answer or not seen_urls:
        return answer
    import re

    def _repl(m: re.Match[str]) -> str:
        raw = m.group(1)
        clean = raw.rstrip(".,;)")
        trail = raw[len(clean) :]
        return _snap_to_verified_url(clean, seen_urls, fallback_url) + trail

    return re.sub(r"(https?://[^\s)>\"']+)", _repl, answer)


class BrowserAgentRunner:
    """Thực thi 1 phiên tự động hóa trình duyệt có tường lửa SSRF, Loop Guard, CAPTCHA Stop và HITL Pause."""

    def __init__(
        self,
        *,
        settings: Settings,
        on_update: Callable[[RunRecord, PilotEvent | None], None],
        cancel_event: threading.Event,
        approval_waiter: Callable[[str, float], tuple[bool, str] | None],
        interaction_popper: Callable[[str, float], dict[str, Any] | None] | None = None,
    ) -> None:
        self.settings = settings
        self.on_update = on_update
        self.cancel_event = cancel_event
        self.approval_waiter = approval_waiter
        self.interaction_popper = interaction_popper
        self.planner = MultiProviderBrowserPlanner(settings)
        self._seq = 0

    def _emit(
        self,
        record: RunRecord,
        *,
        event_type: PilotEvent.__annotations__["event_type"],  # type: ignore[index]
        title: str,
        detail: str = "",
        step_index: int = 0,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self._seq += 1
        ev = PilotEvent(
            seq=self._seq,
            timestamp=_now_iso(),
            event_type=event_type,  # type: ignore[arg-type]
            title=title,
            detail=detail,
            step_index=step_index,
            payload=payload or {},
        )
        record.events.append(ev)
        record.updated_at = ev.timestamp
        self.on_update(record.model_copy(deep=True), ev)

    def _handle_captcha_handoff(
        self,
        *,
        record: RunRecord,
        driver: PlaywrightBrowserDriver,
        obs: Any,
        step_idx: int,
        shot_url: str,
        captcha_reason: str,
        run_t0: float,
    ) -> tuple[bool, Any, str]:
        """Tạm dừng giữ cửa sổ trình duyệt thật cho người dùng tự bấm CAPTCHA rồi chạy tiếp (trả về resume_ok, new_obs, new_shot_url)."""

        if record.headed:
            try:
                driver.page.bring_to_front()
            except Exception:
                pass
            record.pending_approval = PendingApproval(
                step_index=step_idx,
                kind="captcha_handoff",
                action=AgentAction(
                    action="navigate",
                    url=obs.url,
                    reason="Tạm dừng nhường người dùng tự xác minh CAPTCHA trực tiếp trên cửa sổ trình duyệt.",
                ),
                element_summary="Xác minh con người / CAPTCHA trực tiếp trên cửa sổ trình duyệt",
                risk_reason=captcha_reason,
                screenshot_url=shot_url,
            )
            record.status = "blocked_captcha"
            record.metrics.hitl_pauses += 1
            self._emit(
                record,
                event_type="blocked_captcha",
                title="Gặp CAPTCHA — Đang giữ cửa sổ trình duyệt chờ bạn tự xác minh",
                detail=captcha_reason,
                step_index=step_idx,
                payload=record.pending_approval.model_dump(),
            )

            decision = self.approval_waiter(record.run_id, 300.0)
            record.pending_approval = None

            if self.cancel_event.is_set() or decision is None or not decision[0]:
                record.status = "cancelled"
                record.error = "Đã dừng phiên tại bước CAPTCHA theo yêu cầu."
                record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
                self._emit(
                    record,
                    event_type="run_cancelled",
                    title="Đã dừng phiên tại bước CAPTCHA",
                    step_index=step_idx,
                )
                return False, obs, shot_url

            # Người dùng đã tự xác minh xong trên cửa sổ thật -> chụp lại trang mới và chạy tiếp!
            record.metrics.hitl_approved += 1
            record.status = "running"
            self._emit(
                record,
                event_type="approval_decided",
                title="Bạn đã xác minh CAPTCHA xong — Agent tiếp tục chạy",
                detail=driver.page.url,
                step_index=step_idx,
            )
            new_shot_name = f"{record.run_id}-step-{step_idx:02d}-after-captcha.png"
            new_shot_path = self.settings.screenshots_dir / new_shot_name
            new_shot_url = f"/api/screenshots/{new_shot_name}"
            new_obs = driver.observe(new_shot_path)
            record.current_url = new_obs.url
            record.current_title = new_obs.title
            record.latest_screenshot_url = new_shot_url
            return True, new_obs, new_shot_url

        record.status = "blocked_captcha"
        record.error = (
            f"{captcha_reason} Hãy bấm 'Mở cửa sổ thật để tự bấm CAPTCHA' để trình duyệt giữ nguyên màn hình cho bạn tự thao tác."
        )
        record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
        self._emit(
            record,
            event_type="blocked_captcha",
            title="Tự dừng do phát hiện CAPTCHA (đang chạy ngầm)",
            detail=record.error,
            step_index=step_idx,
        )
        return False, obs, shot_url

    def execute(self, record: RunRecord) -> RunRecord:
        run_t0 = time.perf_counter()
        record.status = "running"

        # 1. Kiểm tra tường lửa URL ngay trước khi khởi động trình duyệt
        url_ok, url_reason = is_allowed_browser_url(
            record.start_url,
            sandbox_port=self.settings.api_port,
        )
        if not url_ok:
            record.status = "failed"
            record.error = url_reason
            record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
            self._emit(
                record,
                event_type="run_failed",
                title="URL Firewall chặn địa chỉ khởi đầu",
                detail=url_reason,
            )
            return record

        profile_dir = (
            self.settings.profiles_dir / record.browser
            if record.use_persistent_profile
            else None
        )
        driver = PlaywrightBrowserDriver(
            browser_choice=record.browser,
            headed=record.headed,
            sandbox_port=self.settings.api_port,
            nav_timeout_ms=self.settings.navigation_timeout_ms,
            profile_dir=profile_dir,
        )

        try:
            browser_label = driver.start()
            record.metrics.browser_used = browser_label
            self._emit(
                record,
                event_type="run_started",
                title=f"Khởi động {browser_label} ({'Hiện cửa sổ thật' if record.headed else 'Chạy ngầm + Live Viewport'})",
                detail=f"Mục tiêu: {record.goal[:120]}",
                payload={"browser": browser_label, "start_url": record.start_url},
            )

            nav_ok, nav_note = driver.goto(record.start_url)
            if not nav_ok:
                record.status = "failed"
                record.error = nav_note
                self._emit(record, event_type="run_failed", title="Không thể mở trang khởi đầu", detail=nav_note)
                return record

            seen_urls: set[str] = {record.start_url}
            seen_link_pairs: list[tuple[str, str]] = []

            for step_idx in range(1, record.max_steps + 1):
                if self.cancel_event.is_set():
                    record.status = "cancelled"
                    record.error = "Người dùng đã yêu cầu dừng phiên."
                    self._emit(record, event_type="run_cancelled", title="Đã dừng phiên theo yêu cầu")
                    return record

                step_t0 = time.perf_counter()
                shot_name = f"{record.run_id}-step-{step_idx:02d}.png"
                shot_path = self.settings.screenshots_dir / shot_name
                shot_url = f"/api/screenshots/{shot_name}"

                obs = driver.observe(shot_path)
                if obs.url.startswith(("http://", "https://")):
                    seen_urls.add(obs.url)
                for el in obs.elements:
                    if el.tag == "a" and el.href and el.href.startswith(("http://", "https://")):
                        seen_urls.add(el.href)
                        if len(el.text) >= 6:
                            seen_link_pairs.append((el.text.lower(), el.href))
                record.current_url = obs.url
                record.current_title = obs.title
                record.latest_screenshot_url = shot_url

                self._emit(
                    record,
                    event_type="step_observed",
                    title=f"Bước {step_idx}: Đã quét {len(obs.elements)} phần tử Set-of-Mark [1..{len(obs.elements)}]",
                    detail=f"{obs.title} ({obs.url})",
                    step_index=step_idx,
                    payload={"screenshot_url": shot_url, "elements_count": len(obs.elements)},
                )

                # Kiểm tra CAPTCHA / chống bot (gồm cả iframe cross-origin Turnstile/reCAPTCHA)
                hint_blob = "\n".join(obs.captcha_hints)
                has_captcha, captcha_reason = detect_captcha_wall(obs.title, f"{obs.visible_text}\n{hint_blob}")
                if has_captcha:
                    resumed, obs, shot_url = self._handle_captcha_handoff(
                        record=record,
                        driver=driver,
                        obs=obs,
                        step_idx=step_idx,
                        shot_url=shot_url,
                        captcha_reason=captcha_reason,
                        run_t0=run_t0,
                    )
                    if not resumed:
                        return record

                # Ra quyết định hành động tiếp theo (Multimodal Vision ảnh PNG [1..N] + DOM hoặc Heuristic)
                action, provider_used, used_vision = self.planner.decide_next_action(
                    goal=record.goal,
                    obs=obs,
                    history=record.steps,
                    step_index=step_idx,
                    max_steps=record.max_steps,
                    use_ai=record.use_ai,
                    use_vision=record.use_vision,
                    preferred_provider=record.provider,
                )
                record.metrics.provider_used = provider_used
                if provider_used != "heuristic":
                    record.metrics.llm_calls += 1
                if used_vision:
                    record.metrics.vision_calls += 1

                # Kiểm tra Loop Guard (chống lặp vô hạn trên cùng URL) -> tổng hợp những gì đã thấy trước khi dừng
                if is_repeated_action(record.steps, action, current_url=obs.url):
                    synth_action, _, _ = self.planner.decide_next_action(
                        goal=record.goal,
                        obs=obs,
                        history=record.steps,
                        step_index=step_idx,
                        max_steps=record.max_steps,
                        force_done=True,
                        use_ai=record.use_ai,
                        use_vision=record.use_vision,
                        preferred_provider=record.provider,
                    )
                    if synth_action.extracted_items:
                        record.extracted_items = _enrich_extracted_links(
                            synth_action.extracted_items, obs, seen_urls, seen_link_pairs
                        )
                    record.final_answer = _ground_answer_urls(
                        synth_action.final_answer
                        or f"Loop Guard phát hiện lặp lại hành động '{action.action}' tại bước {step_idx} nên tự dừng an toàn. Trang hiện tại: {obs.title} ({obs.url}).",
                        seen_urls,
                        obs.url,
                    )
                    record.status = "completed"
                    record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
                    self._emit(
                        record,
                        event_type="loop_guard",
                        title="Loop Guard tự dừng & tổng hợp kết quả hiện có",
                        detail=f"Lặp hành động {action.action} trên phần tử [{action.element_id}]",
                        step_index=step_idx,
                    )
                    return record

                target_el = (
                    next((e for e in obs.elements if e.element_id == action.element_id), None)
                    if action.element_id is not None
                    else None
                )

                # Nếu trang yêu cầu Đăng nhập (/buyer/login) hoặc Vision AI phát hiện CAPTCHA / chặn bot / bắt đăng nhập ->
                # KHÔNG bấm thử lại vòng vo và KHÔNG đóng trình duyệt! Tạm dừng giữ cửa sổ cho người dùng tự xác minh/đăng nhập rồi tiếp tục!
                ai_blob = f"{action.reason}\n{action.final_answer}"
                ai_sees_captcha, ai_cap_reason = detect_captcha_wall(action.reason, action.final_answer)
                ai_sees_login_wall = any(
                    kw in ai_blob.lower()
                    for kw in ("yêu cầu đăng nhập", "bắt đăng nhập", "chặn traffic", "lỗi xác thực", "buyer/login")
                ) or "/buyer/login" in obs.url.lower()
                if ai_sees_captcha or ai_sees_login_wall:
                    handoff_msg = (
                        action.final_answer
                        or action.reason
                        or ai_cap_reason
                        or "Trang web yêu cầu đăng nhập tài khoản hoặc xác minh chống bot để tiếp tục."
                    )
                    resumed, obs, shot_url = self._handle_captcha_handoff(
                        record=record,
                        driver=driver,
                        obs=obs,
                        step_idx=step_idx,
                        shot_url=shot_url,
                        captcha_reason=handoff_msg,
                        run_t0=run_t0,
                    )
                    if not resumed:
                        return record
                    continue

                # Hoàn tất tác vụ
                if action.action == "done":
                    if action.extracted_items:
                        record.extracted_items = _enrich_extracted_links(
                            action.extracted_items, obs, seen_urls, seen_link_pairs
                        )
                    record.final_answer = _ground_answer_urls(
                        action.final_answer or action.reason or "Hoàn tất nhiệm vụ trình duyệt.",
                        seen_urls,
                        obs.url,
                    )
                    step_ms = int((time.perf_counter() - step_t0) * 1000)
                    record.steps.append(
                        StepRecord(
                            step_index=step_idx,
                            timestamp=_now_iso(),
                            url=obs.url,
                            page_title=obs.title,
                            elements_count=len(obs.elements),
                            screenshot_url=shot_url,
                            thought=action.reason,
                            action=action,
                            status="ok",
                            result_note=record.final_answer,
                            duration_ms=step_ms,
                            provider_used=provider_used,
                            used_vision=used_vision,
                        )
                    )
                    record.metrics.steps_executed = len(record.steps)
                    record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
                    record.status = "completed"
                    self._emit(
                        record,
                        event_type="run_completed",
                        title=f"Hoàn tất nhiệm vụ trong {len(record.steps)} bước",
                        detail=record.final_answer[:160],
                        step_index=step_idx,
                    )
                    return record

                # Cổng an toàn HITL cho hành động nhạy cảm (Thanh toán, Gửi đơn, Đăng nhập, Xóa...)
                is_sens, risk_reason = detect_sensitive_action(action, target_el)
                step_status = "ok"
                if is_sens and record.require_hitl:
                    hitl_shot_name = f"{record.run_id}-step-{step_idx:02d}-hitl.png"
                    hitl_shot_path = self.settings.screenshots_dir / hitl_shot_name
                    hitl_shot_url = f"/api/screenshots/{hitl_shot_name}"
                    # Chụp ảnh khoanh đỏ đúng phần tử nhạy cảm sắp bấm
                    driver.observe(hitl_shot_path, highlight_element_id=action.element_id)
                    shot_url = hitl_shot_url
                    record.latest_screenshot_url = hitl_shot_url

                    el_summary = (
                        f"[{target_el.element_id}] <{target_el.tag}> \"{target_el.text or target_el.placeholder}\""
                        if target_el
                        else f"Hành động {action.action}"
                    )
                    record.pending_approval = PendingApproval(
                        step_index=step_idx,
                        action=action,
                        element_summary=el_summary,
                        risk_reason=risk_reason,
                        screenshot_url=hitl_shot_url,
                        element_bbox=target_el.bbox if target_el else {},
                    )
                    record.status = "awaiting_approval"
                    record.metrics.hitl_pauses += 1
                    self._emit(
                        record,
                        event_type="awaiting_approval",
                        title=f"Tạm dừng HITL trước bước {step_idx}: {el_summary}",
                        detail=risk_reason,
                        step_index=step_idx,
                        payload=record.pending_approval.model_dump(),
                    )

                    decision = self.approval_waiter(record.run_id, 300.0)
                    record.pending_approval = None

                    if self.cancel_event.is_set() or decision is None:
                        record.status = "cancelled"
                        record.error = "Hết thời gian chờ duyệt HITL hoặc phiên đã bị dừng."
                        self._emit(record, event_type="run_cancelled", title="Đã dừng khi đang chờ duyệt HITL", step_index=step_idx)
                        return record

                    approved, user_note = decision
                    if not approved:
                        record.metrics.hitl_rejected += 1
                        step_ms = int((time.perf_counter() - step_t0) * 1000)
                        record.steps.append(
                            StepRecord(
                                step_index=step_idx,
                                timestamp=_now_iso(),
                                url=obs.url,
                                page_title=obs.title,
                                elements_count=len(obs.elements),
                                screenshot_url=shot_url,
                                thought=action.reason,
                                action=action,
                                status="rejected",
                                result_note=f"Người dùng TỪ CHỐI hành động nhạy cảm. {user_note}".strip(),
                                duration_ms=step_ms,
                                provider_used=provider_used,
                                used_vision=used_vision,
                            )
                        )
                        record.metrics.steps_executed = len(record.steps)
                        record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
                        record.status = "cancelled"
                        record.final_answer = f"Đã dừng an toàn: bạn từ chối bước '{el_summary}'."
                        self._emit(
                            record,
                            event_type="approval_decided",
                            title=f"Bạn đã TỪ CHỐI bước {step_idx} — dừng an toàn",
                            detail=el_summary,
                            step_index=step_idx,
                        )
                        return record

                    record.metrics.hitl_approved += 1
                    record.status = "running"
                    step_status = "approved"
                    self._emit(
                        record,
                        event_type="approval_decided",
                        title=f"Bạn đã DUYỆT bước {step_idx} — tiếp tục thực thi",
                        detail=el_summary,
                        step_index=step_idx,
                    )

                # Thực thi hành động thật trên Chrome/Cốc Cốc
                exec_ok, exec_note = driver.execute_action(action, obs.elements)
                step_ms = int((time.perf_counter() - step_t0) * 1000)

                record.steps.append(
                    StepRecord(
                        step_index=step_idx,
                        timestamp=_now_iso(),
                        url=obs.url,
                        page_title=obs.title,
                        elements_count=len(obs.elements),
                        screenshot_url=shot_url,
                        thought=action.reason,
                        action=action,
                        status=step_status if exec_ok else "error",  # type: ignore[arg-type]
                        result_note=exec_note,
                        duration_ms=step_ms,
                        provider_used=provider_used,
                        used_vision=used_vision,
                    )
                )
                record.metrics.steps_executed = len(record.steps)
                self._emit(
                    record,
                    event_type="step_executed",
                    title=f"Bước {step_idx}: {action.action.upper()} → {'OK' if exec_ok else 'Lỗi'}",
                    detail=exec_note,
                    step_index=step_idx,
                    payload={"step": record.steps[-1].model_dump()},
                )

            # Nếu chạm trần max_steps: chụp ảnh cuối và gọi 1 lượt Tổng hợp kết quả bắt buộc (force_done=True)
            final_shot_name = f"{record.run_id}-final.png"
            final_shot_path = self.settings.screenshots_dir / final_shot_name
            final_obs = driver.observe(final_shot_path)
            record.latest_screenshot_url = f"/api/screenshots/{final_shot_name}"
            record.current_url = final_obs.url
            record.current_title = final_obs.title

            synth_action, synth_prov, synth_vis = self.planner.decide_next_action(
                goal=record.goal,
                obs=final_obs,
                history=record.steps,
                step_index=record.max_steps,
                max_steps=record.max_steps,
                force_done=True,
                use_ai=record.use_ai,
                use_vision=record.use_vision,
                preferred_provider=record.provider,
            )
            if synth_prov != "heuristic":
                record.metrics.llm_calls += 1
            if synth_vis:
                record.metrics.vision_calls += 1
            if synth_action.extracted_items:
                record.extracted_items = _enrich_extracted_links(
                    synth_action.extracted_items, final_obs, seen_urls, seen_link_pairs
                )
            record.final_answer = _ground_answer_urls(
                synth_action.final_answer
                or synth_action.reason
                or f"Đã hoàn tất thu thập thông tin tại trang '{final_obs.title}' ({final_obs.url}).",
                seen_urls,
                final_obs.url,
            )
            record.status = "completed"
            record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
            self._emit(
                record,
                event_type="run_completed",
                title="Đã tổng hợp kết quả cuối cùng từ màn hình hiện tại",
                detail=record.final_answer[:180],
            )
            return record

        except Exception as exc:
            record.status = "failed"
            record.error = str(exc)
            record.metrics.total_duration_ms = int((time.perf_counter() - run_t0) * 1000)
            self._emit(record, event_type="run_failed", title="Phiên tự động hóa gặp lỗi", detail=str(exc))
            return record
        finally:
            # Nếu bật giữ phiên (`keep_open`) khi hoàn tất -> giữ trình duyệt sống để người dùng tương tác trực tiếp
            # (cả trên cửa sổ thật LẪN điều khiển click/type/scroll từ xa ngay trên khung Live Viewport khi chạy ngầm!)
            if (
                record.keep_open
                and record.status == "completed"
                and not self.cancel_event.is_set()
                and driver.is_alive()
            ):
                if record.headed:
                    try:
                        driver.page.bring_to_front()
                    except Exception:
                        pass
                record.browser_open = True
                self._emit(
                    record,
                    event_type="step_executed",
                    title="Đang giữ phiên trình duyệt để bạn tương tác trực tiếp",
                    detail=(
                        "Bạn có thể thao tác thẳng trên cửa sổ trình duyệt hoặc click/gõ ngay trên khung Live Viewport. "
                        "Bấm Đóng trình duyệt khi hoàn tất."
                    ),
                )
                deadline = time.monotonic() + 900.0
                live_seq = 0
                while time.monotonic() < deadline and not self.cancel_event.is_set():
                    if not driver.is_alive():
                        break
                    cmd = self.interaction_popper(record.run_id, 0.35) if self.interaction_popper else None
                    if cmd is not None:
                        live_seq += 1
                        live_name = f"{record.run_id}-live-{live_seq:03d}.png"
                        live_path = self.settings.screenshots_dir / live_name
                        ok_i, note_i, new_url, new_title = driver.remote_interact(cmd, live_path)
                        if ok_i:
                            record.current_url = new_url
                            record.current_title = new_title
                            record.latest_screenshot_url = f"/api/screenshots/{live_name}"
                            self._emit(
                                record,
                                event_type="step_executed",
                                title=f"Tương tác trực tiếp: {note_i}",
                                detail=new_url,
                            )
                    elif self.interaction_popper is None:
                        self.cancel_event.wait(0.4)
                record.browser_open = False
                self._emit(
                    record,
                    event_type="step_executed",
                    title="Đã đóng phiên trình duyệt",
                    detail="Phiên trình duyệt đã được giải phóng sạch.",
                )

            driver.close()
