"""Ngữ cảnh tối thiểu từ kế hoạch backend đã hoàn tất; không đọc lại lời bot để đoán mã."""

import re
import time

from support_chat.domain.dialogue_state import DialogueState
from support_chat.services.intent_workflow import ORDER_CODE_PATTERN, extract_order_codes


def prior_state(history):
    # Chỉ dùng trạng thái của lượt hoàn tất gần nhất, không quét tìm mã trong lời khách cũ.
    for row in reversed(history[:-1]):
        if row["role"] == "assistant":
            try:
                state = DialogueState.model_validate(row.get("dialogue_state", {}))
                return state
            except ValueError:
                return DialogueState()
    return DialogueState()


def analysis_input(question, history, ttl_seconds=1800):
    # Giữ nguyên toàn câu cho suy luận; mốc chỉ giúp model tham chiếu, không chia nghiệp vụ.
    fragments = []
    for match in re.finditer(r"[^\n.!?;]+[.!?;]*|[\n.!?;]+", question):
        text = match.group()
        for offset in range(0, len(text), 240):
            fragments.append({"id": f"s{len(fragments) + 1}", "text": text[offset : offset + 240]})
    state = prior_state(history)
    if state.order_reference_at is not None:
        age = time.time() - state.order_reference_at
        if age > ttl_seconds or age < -60:
            state = state.model_copy(
                update={
                    "requires_order_confirmation": bool(state.order_code),
                    "awaiting_order": False,
                    "order_choices": [],
                }
            )
    codes = extract_order_codes(question)
    candidates = [
        {"id": f"current_order_{i + 1}", "code": code, "origin": "current"}
        for i, code in enumerate(codes)
    ]
    # Mã gõ lỗi trong câu mới chặn dùng lại mã cũ một cách âm thầm.
    if state.order_code and not re.search(r"may-", question, re.I):
        candidates.append(
            {"id": "context_order", "code": state.order_code, "origin": "verified_context"}
        )
    if not re.search(r"may-", question, re.I):
        candidates.extend(
            {"id": f"pending_order_{i + 1}", "code": code, "origin": "customer_reference"}
            for i, code in enumerate(state.order_choices)
        )
    return {
        "current_question": question,
        "fragments": fragments,
        "order_candidates": candidates,
    }, state


def bind_order_evidence(current, evidence_ids, order_refs):
    """Ghép lời yêu cầu với vị trí mã đã chọn; không đổi đích hoặc suy đoán ý định."""
    selected = set(evidence_ids)
    current_codes = {
        row["code"]
        for row in current["order_candidates"]
        if row["id"] in order_refs and row["origin"] == "current"
    }
    # Che email bằng cùng số ký tự để giữ đúng vị trí gốc.
    masked = re.sub(
        r"[\w.+%\-]+@[\w.\-]+\.[a-zA-Z]{2,}",
        lambda match: " " * len(match.group()),
        current["current_question"],
    )
    spans = [
        (match.start(), match.end())
        for match in re.finditer(ORDER_CODE_PATTERN, masked, re.IGNORECASE)
        if match.group().upper() in current_codes
    ]
    offset = 0
    for fragment in current["fragments"]:
        end = offset + len(fragment["text"])
        if any(start < end and stop > offset for start, stop in spans):
            selected.add(fragment["id"])
        offset = end
    return "".join(row["text"] for row in current["fragments"] if row["id"] in selected)


def needs_order_confirmation(request, question, previous):
    return (
        request.kind == "order_status"
        and len(request.order_codes) == 1
        and request.order_codes[0] == previous.order_code
        and previous.requires_order_confirmation
        and request.order_codes[0] not in extract_order_codes(question)
        and not request.reference_confirmed
    )


def next_state(intents, blocks, sources, previous):
    # Chính sách/xã giao không ghi đè đối tượng và thông tin đang chờ của việc khác.
    state = previous.model_copy(deep=True)
    if any(request.reset_order_context for request in intents.requests):
        state = DialogueState(policy_topic=state.policy_topic)
    for request, block in zip(intents.requests, blocks):
        if request.kind == "order_status":
            if block.source_id:
                state.order_code = sources[block.source_id]["order_code"]
                state.order_reference_at = time.time()
                state.awaiting_order = False
                state.order_choices = []
                state.requires_order_confirmation = False
                state.awaiting_order_confirmation = False
            elif block.template_code == "ask_confirm_order":
                state.awaiting_order_confirmation = True
            elif block.status == "needs_input":
                state.order_code = None
                state.awaiting_order = True
                state.order_choices = list(block.reference_codes)
                state.order_reference_at = time.time()
                state.requires_order_confirmation = False
                state.awaiting_order_confirmation = False
            else:
                # Không tiếp tục dùng mã đã bị từ chối quyền hoặc không còn tra được.
                state = DialogueState(policy_topic=state.policy_topic)
        elif request.kind == "policy" and block.source_id:
            state.policy_topic = request.topic
        elif request.kind in {"goodbye", "handoff"}:
            state.awaiting_order = False
            state.order_choices = []
            state.awaiting_order_confirmation = False
            state.requires_order_confirmation = bool(state.order_code)
        elif request.kind == "processing_failure":
            state.requires_order_confirmation = bool(state.order_code)
    return state
