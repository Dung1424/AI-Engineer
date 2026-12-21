"""Tích hợp Cloudflare Workers AI: Dual ASR (Whisper Large v3 Turbo) & LLM Call QA/Sentiment + Grounding."""

import base64
import json
import os
import re
import ssl

import certifi
import httpx

from call_notes.domain.call_rules import (
    build_heuristic_qa_and_sentiment,
    infer_speakers,
    qa_grade,
)
from call_notes.domain.errors import AppError
from call_notes.domain.rubrics import default_rubric
from call_notes.domain.validation import validate_report, validate_segments


def _tls_context():
    ca_file = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    if ca_file and os.path.isfile(ca_file):
        return ssl.create_default_context(cafile=ca_file)
    return ssl.create_default_context(cafile=certifi.where())


def _http_client(settings, transport=None) -> httpx.Client:
    if transport is not None:
        return httpx.Client(transport=transport, timeout=settings.cloudflare_timeout_seconds)
    proxy = settings.cloudflare_proxy_url.get_secret_value().strip() or None
    kwargs = {
        "timeout": settings.cloudflare_timeout_seconds,
        "verify": _tls_context(),
        "trust_env": settings.cloudflare_use_environment_proxy,
    }
    if proxy:
        kwargs["proxy"] = proxy
    return httpx.Client(**kwargs)


def cloudflare_ready(settings) -> bool:
    return bool(
        settings.cloudflare_account_id.strip()
        and settings.cloudflare_api_token.get_secret_value().strip()
    )


def cloudflare_status(settings) -> dict:
    ready = cloudflare_ready(settings)
    return {
        "ready": ready,
        "asr_ready": ready,
        "llm_ready": ready,
        "asr_model": settings.cloudflare_asr_model,
        "llm_model": settings.cloudflare_llm_model,
        "message": (
            f"Sẵn sàng ({settings.cloudflare_asr_model} & {settings.cloudflare_llm_model})"
            if ready
            else "Chưa cấu hình Cloudflare API token (CALL_CLOUDFLARE_ACCOUNT_ID / CALL_CLOUDFLARE_API_TOKEN)."
        ),
    }


def _headers(settings) -> dict:
    return {
        "Authorization": f"Bearer {settings.cloudflare_api_token.get_secret_value().strip()}",
        "Content-Type": "application/json",
    }


# Whisper hay "bịa" lời chào kênh YouTube ở đoạn im lặng cuối file; loại khỏi bản chép.
_HALLUCINATION_RE = re.compile(
    r"(subscribe cho kênh|đăng ký kênh|đăng ký theo dõi kênh|để không bỏ lỡ những video"
    r"|cảm ơn các bạn đã (?:theo dõi|xem video)|hẹn gặp lại các bạn trong những video)",
    re.I,
)


def _is_asr_hallucination(text: str) -> bool:
    return bool(_HALLUCINATION_RE.search(text or ""))


def transcribe_cloudflare(
    audio_bytes: bytes, duration: float, settings, language="vi", transport=None
):
    """Gọi Cloudflare @cf/openai/whisper-large-v3-turbo để chép lời chính xác cao và nhanh."""
    if not cloudflare_ready(settings):
        raise AppError(
            "cloudflare_unavailable",
            "Chưa cấu hình Cloudflare API token. Hãy điền CALL_CLOUDFLARE_* trong backend/.env.",
            503,
        )
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{settings.cloudflare_account_id.strip()}"
        f"/ai/run/{settings.cloudflare_asr_model}"
    )
    payload = {
        "audio": base64.b64encode(audio_bytes).decode("ascii"),
        "task": "transcribe",
    }
    if language in {"vi", "en"}:
        payload["language"] = language

    try:
        with _http_client(settings, transport=transport) as client:
            response = client.post(url, headers=_headers(settings), json=payload)
    except httpx.HTTPError as err:
        raise AppError(
            "cloudflare_asr_error",
            f"Không kết nối được Cloudflare ASR ({type(err).__name__}). Hãy thử lại sau giây lát.",
            503,
        ) from None

    if response.status_code != 200:
        raise AppError(
            "cloudflare_asr_error",
            f"Cloudflare ASR trả mã {response.status_code}. Hãy thử lại sau giây lát.",
            503,
        )

    body = response.json()
    res = body.get("result") if isinstance(body, dict) and "result" in body else body
    if not isinstance(res, dict):
        raise AppError("cloudflare_asr_error", "Phản hồi Cloudflare ASR không hợp lệ.", 502)

    raw_segments = [
        item
        for item in (res.get("segments") or [])
        if not _is_asr_hallucination(str(item.get("text", "")))
    ]
    segments = []
    prev_start = 0.0
    for item in raw_segments:
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        start = max(prev_start, max(0.0, float(item.get("start", prev_start))))
        end = min(duration, float(item.get("end", duration)))
        if end <= start:
            end = min(duration, start + 0.3)
        if end <= start:
            continue
        segments.append(
            {
                "id": len(segments),
                "start": round(start, 3),
                "end": round(end, 3),
                "text": text,
                "flags": [],
            }
        )
        prev_start = start

    # Fallback nếu model trả toàn văn `text` nhưng không có mảng `segments`.
    if not segments and str(res.get("text", "")).strip():
        full_text = str(res["text"]).strip()
        parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", full_text) if p.strip()]
        if not parts:
            parts = [full_text]
        step = duration / len(parts)
        for idx, part in enumerate(parts):
            s_t = round(idx * step, 3)
            e_t = round(min(duration, (idx + 1) * step), 3)
            if e_t <= s_t:
                e_t = min(duration, s_t + 0.2)
            segments.append({"id": idx, "start": s_t, "end": e_t, "text": part, "flags": []})

    validate_segments(segments, duration)
    detected_lang = res.get("language") or language
    return {
        "segments": segments,
        "language": str(detected_lang)[:20],
        "engine": settings.cloudflare_asr_model,
        "fingerprint": f"cf-asr:{settings.cloudflare_asr_model}",
        "warnings": [
            "Bản chép tạo bởi Cloudflare Whisper Large v3 Turbo; vẫn nên nghe lại các con số/mã đơn quan trọng."
        ],
    }


def _snap_quote(segment_id: int, quote: str, sources: dict):
    """Khớp trích dẫn về nguyên văn chính xác trong đoạn nguồn để chống LLM bịa hoặc sai dấu câu nhẹ."""
    src = sources.get(segment_id)
    if not src:
        return None
    q = (quote or "").strip()
    if len(q) >= 4 and q in src:
        return q
    # Thử khớp không phân biệt hoa thường.
    low_src = src.lower()
    low_q = q.lower()
    if len(low_q) >= 4:
        pos = low_src.find(low_q)
        if pos >= 0:
            return src[pos : pos + len(q)]
    # Nếu trích dẫn chỉ lệch vài ký tự, tìm chuỗi con dài nhất có từ chung hoặc trả nguyên đoạn nếu đoạn ngắn.
    q_words = [w for w in re.findall(r"\w+", low_q) if len(w) >= 2]
    if q_words:
        hits = sum(1 for w in q_words if w in low_src)
        if hits >= max(2, int(len(q_words) * 0.5)):
            return src[:450].strip()
    return None


def _extract_json_block(text: str) -> dict:
    raw = (text or "").strip()
    fence = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", raw)
    if fence:
        raw = fence.group(1)
    else:
        start = raw.find("{")
        end = raw.rfind("}")
        if start >= 0 and end > start:
            raw = raw[start : end + 1]
    return json.loads(raw)


def _sanitize_points(raw_points, sources: dict, max_items: int, is_action: bool = False) -> list:
    cleaned = []
    for item in (raw_points or [])[:max_items]:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text", "")).strip()[:700]
        if len(text) < 4:
            continue
        cits = []
        for cit in (item.get("citations") or [])[:3]:
            if not isinstance(cit, dict):
                continue
            try:
                sid = int(cit.get("segment_id"))
            except (TypeError, ValueError):
                continue
            snapped = _snap_quote(sid, str(cit.get("quote", "")), sources)
            if snapped:
                cits.append({"segment_id": sid, "quote": snapped})
        if not cits:
            continue
        entry = {"text": text, "citations": cits}
        if is_action:
            assignee = item.get("assignee")
            due = item.get("due")
            quotes = [c["quote"] for c in cits]
            entry["assignee"] = (
                str(assignee).strip()[:80]
                if assignee and any(str(assignee).strip() in q for q in quotes)
                else None
            )
            entry["due"] = (
                str(due).strip()[:100]
                if due and any(str(due).strip() in q for q in quotes)
                else None
            )
        cleaned.append(entry)
    return cleaned


def _sanitize_qa(raw_qa, sources: dict, fallback_qa: dict, rubric: dict) -> dict:
    active_rubric = rubric or default_rubric()
    active_criteria = active_rubric.get("criteria") or default_rubric()["criteria"]
    active_fatal_rules = {r["key"]: r for r in (active_rubric.get("fatal_rules") or [])}
    fb_by_key = {c["key"]: c for c in fallback_qa["criteria"]}
    fb_ratio = (fallback_qa.get("total_score", 70) or 70) / 100.0
    raw_dict = raw_qa if isinstance(raw_qa, dict) else {}
    raw_criteria = {
        str(c.get("key", "")): c for c in (raw_dict.get("criteria") or []) if isinstance(c, dict)
    }

    criteria = []
    for c_def in active_criteria:
        key = c_def["key"]
        label = c_def["label"]
        max_score = int(c_def["max_score"])
        fb_item = fb_by_key.get(key)
        default_score = (
            min(max_score, fb_item["score"])
            if fb_item
            else max(0, min(max_score, int(round(max_score * fb_ratio))))
        )
        default_reason = (
            fb_item["reason"] if fb_item else "Đánh giá theo tiêu chí bộ chấm điểm đang áp dụng."
        )
        default_cits = fb_item["citations"] if fb_item else []

        rc = raw_criteria.get(key)
        if rc is None:
            criteria.append(
                {
                    "key": key,
                    "label": label,
                    "score": default_score,
                    "max_score": max_score,
                    "reason": default_reason,
                    "citations": default_cits,
                }
            )
            continue
        try:
            sc = max(0, min(max_score, int(round(float(rc.get("score", default_score))))))
        except (TypeError, ValueError):
            sc = default_score
        reason = str(rc.get("reason", "")).strip()[:400] or default_reason
        cits = []
        for cit in (rc.get("citations") or [])[:2]:
            if not isinstance(cit, dict):
                continue
            try:
                sid = int(cit.get("segment_id"))
            except (TypeError, ValueError):
                continue
            snapped = _snap_quote(sid, str(cit.get("quote", "")), sources)
            if snapped:
                cits.append({"segment_id": sid, "quote": snapped})
        criteria.append(
            {
                "key": key,
                "label": label,
                "score": sc,
                "max_score": max_score,
                "reason": reason,
                "citations": cits or default_cits,
            }
        )

    fatal_violations = []
    seen_fatal = set()
    for item in (raw_dict.get("fatal_violations") or [])[:5]:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key", "")).strip()
        if key not in active_fatal_rules or key in seen_fatal:
            continue
        cits = []
        for cit in (item.get("citations") or [])[:2]:
            if not isinstance(cit, dict):
                continue
            try:
                sid = int(cit.get("segment_id"))
            except (TypeError, ValueError):
                continue
            snapped = _snap_quote(sid, str(cit.get("quote", "")), sources)
            if snapped:
                cits.append({"segment_id": sid, "quote": snapped})
        # Chỉ kích hoạt điểm liệt khi có trích dẫn nguyên văn khớp bản chép lời.
        if not cits:
            continue
        rule_meta = active_fatal_rules[key]
        reason = str(item.get("reason", "")).strip()[:400] or rule_meta["description"][:400]
        fatal_violations.append(
            {
                "key": key,
                "label": rule_meta["label"],
                "reason": reason,
                "citations": cits,
            }
        )
        seen_fatal.add(key)

    if fatal_violations:
        total = 0
        grade = "Điểm liệt (Fatal)"
    else:
        total = sum(c["score"] for c in criteria)
        grade = qa_grade(total)

    strengths = [str(s).strip()[:200] for s in (raw_dict.get("strengths") or []) if str(s).strip()][
        :4
    ]
    tips = [str(s).strip()[:200] for s in (raw_dict.get("coaching_tips") or []) if str(s).strip()][
        :4
    ]
    return {
        "rubric_name": active_rubric.get("name", ""),
        "total_score": total,
        "grade": grade,
        "criteria": criteria,
        "fatal_violations": fatal_violations,
        "strengths": strengths or fallback_qa["strengths"],
        "coaching_tips": tips or fallback_qa["coaching_tips"],
    }


def _sanitize_sentiment(raw_sent, sources: dict, fallback_sent: dict) -> dict:
    if not isinstance(raw_sent, dict):
        return fallback_sent
    valid_labels = {"positive", "neutral", "negative", "frustrated"}
    valid_risks = {"low", "medium", "high"}
    label = str(raw_sent.get("label", "")).lower()
    if label not in valid_labels:
        label = fallback_sent["label"]
    try:
        score = max(0, min(100, int(round(float(raw_sent.get("score", fallback_sent["score"]))))))
    except (TypeError, ValueError):
        score = fallback_sent["score"]
    risk = str(raw_sent.get("escalation_risk", "")).lower()
    if risk not in valid_risks:
        risk = fallback_sent["escalation_risk"]
    raw_traj = raw_sent.get("trajectory") if isinstance(raw_sent.get("trajectory"), dict) else {}
    traj = {}
    for stage in ("opening", "middle", "closing"):
        val = str(raw_traj.get(stage, "")).lower()
        traj[stage] = val if val in valid_labels else fallback_sent["trajectory"][stage]
    signals = []
    for sig in (raw_sent.get("signals") or [])[:4]:
        if not isinstance(sig, dict):
            continue
        try:
            sid = int(sig.get("segment_id"))
        except (TypeError, ValueError):
            continue
        snapped = _snap_quote(sid, str(sig.get("quote", "")), sources)
        pol = str(sig.get("polarity", "neutral")).lower()
        note = str(sig.get("note", "")).strip()[:240]
        if snapped and pol in valid_labels and len(note) >= 2:
            signals.append({"segment_id": sid, "quote": snapped, "polarity": pol, "note": note})
    summary = str(raw_sent.get("summary", "")).strip()[:500] or fallback_sent["summary"]
    return {
        "label": label,
        "score": score,
        "escalation_risk": risk,
        "trajectory": traj,
        "summary": summary,
        "signals": signals or fallback_sent["signals"],
    }


def _build_rubric_prompt_section(rubric: dict) -> tuple:
    criteria_lines = []
    criteria_schema_lines = []
    for c in rubric["criteria"]:
        criteria_lines.append(
            f"- `{c['key']}` ({c['label']}, tối đa {c['max_score']}đ): {c['scoring_guide']}"
        )
        criteria_schema_lines.append(
            f'      {{"key": "{c["key"]}", "score": 0..{c["max_score"]}, "reason": "...", "citations": [{{"segment_id": 0, "quote": "..."}}]}}'
        )
    fatal_rules = rubric.get("fatal_rules") or []
    if fatal_rules:
        fatal_lines = [f"- `{r['key']}` ({r['label']}): {r['description']}" for r in fatal_rules]
        fatal_instruction = (
            "Luật điểm liệt (Fatal Error — CHỈ đánh dấu vào `fatal_violations` khi nhân viên vi phạm RÕ RÀNG "
            "và BẮT BUỘC có câu `quote` nguyên văn chứng minh từ lời nhân viên; nếu không vi phạm hãy trả mảng rỗng `[]`):\n"
            + "\n".join(fatal_lines)
        )
    else:
        fatal_instruction = (
            "Không có luật điểm liệt trong bộ tiêu chí này; luôn trả `fatal_violations`: []."
        )
    return "\n".join(criteria_lines), ",\n".join(criteria_schema_lines), fatal_instruction


def summarize_cloudflare(segments: list, settings, rubric=None, transport=None) -> dict:
    """Gọi Cloudflare LLM phân tích toàn diện cuộc gọi theo bộ tiêu chí QA động (Rubric) & cảm xúc khách hàng."""
    if not cloudflare_ready(settings):
        raise AppError(
            "cloudflare_unavailable",
            "Chưa cấu hình Cloudflare API token.",
            503,
        )
    active_rubric = rubric or default_rubric()
    sources = {seg["id"]: seg["text"] for seg in segments}
    fb_speakers = infer_speakers(segments)
    fb_qa, fb_sent = build_heuristic_qa_and_sentiment(segments, fb_speakers)

    transcript_lines = "\n".join(
        f"[{seg['id']}] ({seg['start']:.1f}s-{seg['end']:.1f}s): {seg['text']}" for seg in segments
    )
    criteria_guide, criteria_schema, fatal_instruction = _build_rubric_prompt_section(active_rubric)
    system_prompt = (
        "Bạn là chuyên gia QA tổng đài tiếng Việt. Hãy phân tích bản chép lời cuộc gọi và CHỈ trả về JSON hợp lệ, "
        "KHÔNG thêm giải thích ngoài JSON. Mọi `quote` phải trích nguyên văn từ đúng `segment_id` trong bản chép.\n"
        "Quy tắc gán `speaker_labels` cho MỌI segment (agent = nhân viên tổng đài, customer = khách gọi đến): "
        "nhân viên là người chào đón/giới thiệu bộ phận, xin lỗi, tra cứu, đưa giải pháp, cam kết thời hạn, xưng 'em/bên em/chúng tôi' và gọi khách là 'anh/chị/quý khách'; "
        "khách là người nêu vấn đề, phàn nàn, đọc thông tin cá nhân (số điện thoại, email, mã đơn), yêu cầu được hỗ trợ và gọi nhân viên là 'bạn/em/cậu'. "
        "Whisper có thể cắt MỘT lượt nói thành NHIỀU segment liền nhau, nên các segment liên tiếp có thể cùng một người nói; "
        "đừng gán xen kẽ máy móc, hãy dựa vào nội dung từng lượt.\n"
        f"Bộ tiêu chí QA đang áp dụng: {active_rubric['name']} (tổng 100 điểm). Chấm sát từng mốc điểm dưới đây:\n"
        f"{criteria_guide}\n"
        f"{fatal_instruction}\n"
        "Cấu trúc JSON bắt buộc:\n"
        "{\n"
        '  "summary": "Tóm tắt mạch lạc 2-3 câu bằng tiếng Việt",\n'
        '  "key_points": [{"text": "...", "citations": [{"segment_id": 0, "quote": "trích nguyên văn"}]}],\n'
        '  "decisions": [{"text": "...", "citations": [{"segment_id": 0, "quote": "trích nguyên văn"}]}],\n'
        '  "actions": [{"text": "...", "assignee": null, "due": null, "citations": [{"segment_id": 0, "quote": "trích nguyên văn"}]}],\n'
        '  "speaker_labels": {"<segment_id>": "agent hoặc customer", ...},\n'
        '  "agent_scorecard": {\n'
        '    "criteria": [\n'
        f"{criteria_schema}\n"
        "    ],\n"
        '    "fatal_violations": [{"key": "mã_luật", "reason": "Lý do vi phạm cụ thể", "citations": [{"segment_id": 0, "quote": "trích nguyên văn"}]}],\n'
        '    "strengths": ["..."],\n'
        '    "coaching_tips": ["..."]\n'
        "  },\n"
        '  "customer_sentiment": {\n'
        '    "label": "positive|neutral|negative|frustrated",\n'
        '    "score": 0..100,\n'
        '    "escalation_risk": "low|medium|high",\n'
        '    "trajectory": {"opening": "...", "middle": "...", "closing": "..."},\n'
        '    "summary": "Nhận định diễn biến cảm xúc khách hàng",\n'
        '    "signals": [{"segment_id": 0, "quote": "...", "polarity": "frustrated|negative|positive|neutral", "note": "..."}]\n'
        "  }\n"
        "}"
    )

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{settings.cloudflare_account_id.strip()}"
        f"/ai/run/{settings.cloudflare_llm_model}"
    )
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Bản chép lời cuộc gọi:\n{transcript_lines}"},
        ],
        "temperature": 0.1,
        "max_tokens": 3200,
    }
    parsed = None
    for attempt in range(2):  # LLM thỉnh thoảng trả JSON dở; thử lại một lần trước khi báo lỗi.
        try:
            with _http_client(settings, transport=transport) as client:
                response = client.post(url, headers=_headers(settings), json=payload)
        except httpx.HTTPError as err:
            raise AppError(
                "cloudflare_llm_error",
                f"Không kết nối được Cloudflare LLM ({type(err).__name__}). Hãy bấm Phân tích lại sau giây lát.",
                503,
            ) from None

        if response.status_code != 200:
            raise AppError(
                "cloudflare_llm_error",
                f"Cloudflare LLM trả mã {response.status_code}. Hãy bấm Phân tích lại sau giây lát.",
                503,
            )

        raw_body = response.json()
        res = (
            raw_body.get("result")
            if isinstance(raw_body, dict) and "result" in raw_body
            else raw_body
        )
        text_out = ""
        if isinstance(res, dict):
            if "response" in res and isinstance(res["response"], str):
                text_out = res["response"]
            elif "choices" in res and res["choices"]:
                text_out = res["choices"][0].get("message", {}).get("content", "")
        elif isinstance(res, str):
            text_out = res

        try:
            parsed = _extract_json_block(text_out)
            break
        except (ValueError, TypeError):
            if attempt == 0:
                continue
            raise AppError(
                "cloudflare_invalid_json",
                "LLM trả định dạng JSON chưa hợp lệ; chưa ghi báo cáo nháp.",
                502,
            ) from None

    key_points = _sanitize_points(parsed.get("key_points"), sources, 4)
    decisions = _sanitize_points(parsed.get("decisions"), sources, 4)
    actions = _sanitize_points(parsed.get("actions"), sources, 6, is_action=True)
    raw_speakers = (
        parsed.get("speaker_labels") if isinstance(parsed.get("speaker_labels"), dict) else {}
    )
    # Kết hợp gợi ý của LLM với từ khóa vai trò, khoảng ngắt và vai người dùng đã sửa tay.
    speakers = infer_speakers(
        segments, hints={str(k): v for k, v in raw_speakers.items() if isinstance(v, str)}
    )

    summary_str = str(parsed.get("summary", "")).strip()[:900]
    if not summary_str and key_points:
        summary_str = key_points[0]["text"]

    qa_clean = _sanitize_qa(parsed.get("agent_scorecard"), sources, fb_qa, active_rubric)
    sent_clean = _sanitize_sentiment(parsed.get("customer_sentiment"), sources, fb_sent)

    report_content = {
        "summary": summary_str or "Đã hoàn tất phân tích cuộc gọi.",
        "key_points": key_points,
        "decisions": decisions,
        "actions": actions,
        "warnings": [
            f"Ghi chú, điểm QA và cảm xúc do {settings.cloudflare_llm_model} đề xuất kèm kiểm chứng trích dẫn; QA Reviewer giữ quyền phê duyệt cuối."
        ],
        "agent_scorecard": qa_clean,
        "customer_sentiment": sent_clean,
        "speaker_labels": speakers,
    }
    validated = validate_report(report_content, segments)
    return {
        "content": validated,
        "engine": settings.cloudflare_llm_model,
        "fingerprint": f"cf-llm:{settings.cloudflare_llm_model}",
    }
