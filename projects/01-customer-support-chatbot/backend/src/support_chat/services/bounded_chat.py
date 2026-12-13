"""Luồng sản phẩm một lần phân loại; nguồn thật, quyền thật, validator và renderer."""

import hashlib
import json
import re
import time
from contextlib import nullcontext

from support_chat.domain.entities import BotReply
from support_chat.domain.errors import AuthenticationError, ProviderError
from support_chat.domain.reply_plan import ReplyBlock, ReplyPlan
from support_chat.domain.support_intents import SupportIntent, SupportIntentPlan
from support_chat.providers.support_classifier import PROMPT_VERSION, SupportClassifier
from support_chat.services.answer_renderer import AnswerRenderer
from support_chat.services.dialogue_context import (
    analysis_input,
    needs_order_confirmation,
    next_state,
)
from support_chat.services.inference_limits import InferenceLimiter
from support_chat.services.reply_validator import CONVERSATION_REPLIES, ORDER_FIELDS, ReplyValidator

WORKFLOW_VERSION = "support.bounded.6"
PUBLIC_PROVIDER_ERRORS = {
    "provider_error": "Dịch vụ trả lời của Mây đang gặp sự cố. Bạn thử lại sau ít phút hoặc nhờ nhân viên hỗ trợ nhé.",
    "provider_timeout": "Mây đang xử lý lâu hơn dự kiến. Bạn có thể thử lại hoặc nhờ nhân viên hỗ trợ nhé.",
    "provider_rate_limited": "Mây đang bận. Bạn chờ một chút rồi thử lại hoặc nhờ nhân viên hỗ trợ nhé.",
    "provider_auth_error": "Trợ lý Mây tạm thời chưa sẵn sàng. Bạn có thể nhờ nhân viên hỗ trợ nhé.",
    "model_not_configured": "Trợ lý Mây tạm thời chưa sẵn sàng. Bạn có thể nhờ nhân viên hỗ trợ nhé.",
}


class BoundedChatProvider:
    def __init__(self, client, policies, orders, settings, limiter=None):
        self.client = client
        self.policies = policies
        self.orders = orders
        self.settings = settings
        self.classifier = (
            SupportClassifier(client, settings.order_context_ttl_seconds) if client else None
        )
        self.limiter = limiter or InferenceLimiter(settings.max_concurrent_model_calls)
        self.validator = ReplyValidator()
        self.renderer = AnswerRenderer()

    def reply(self, history, actor=None, action=None):
        if actor is None or actor.role != "customer":
            raise AuthenticationError()
        if not history or history[-1]["role"] != "user":
            raise ProviderError("invalid_question", "Không có câu hỏi hợp lệ.")
        question = history[-1]["content"]
        if not isinstance(question, str) or not question.strip() or len(question) > 2000:
            raise ProviderError(
                "invalid_question", "Câu hỏi cần có nội dung và không quá 2.000 ký tự."
            )
        _, context = analysis_input(question, history, self.settings.order_context_ttl_seconds)
        started = time.monotonic()
        deadline = started + self.settings.reply_timeout_seconds
        trace = {
            "workflow": WORKFLOW_VERSION,
            "prompt_version": PROMPT_VERSION,
            "model": self.settings.cloudflare_model
            if self.client and self.client.__class__.__name__ == "CloudflareClient"
            else self.settings.ollama_model,
            "model_calls": 0,
            "tool_calls": 0,
            "reads": [],
        }
        # Một mã đơn đứng riêng là đầu vào có cấu trúc, không cần suy luận ngôn ngữ.
        code_input = question.strip().upper()
        direct_code = (
            code_input if action is None and re.fullmatch(r"MAY-[0-9]{4}", code_input) else None
        )
        needs_classification = action is None and direct_code is None
        trace["input_route"] = (
            "free_text"
            if needs_classification
            else ("order_code" if direct_code else "order_action")
        )
        guard = self.limiter.acquire(actor.user_id) if needs_classification else nullcontext()
        try:
            with guard:
                catalogue = self.policies.published() if needs_classification else []
                metadata_size = sum(
                    len(row["title"])
                    + len(row["id"])
                    + sum(len(s["title"]) + len(s["id"]) for s in row["sections"])
                    for row in catalogue
                )
                if len(catalogue) > 32 or metadata_size > self.settings.max_catalogue_chars:
                    raise ProviderError(
                        "catalogue_too_large",
                        "Danh mục chính sách vượt ngân sách của trợ lý. Cần quản trị viên điều chỉnh cấu hình.",
                    )
                observation = {}
                if needs_classification:
                    if self.classifier is None:
                        raise ProviderError(
                            "model_not_configured", "Chưa cấu hình bộ phân loại ý định."
                        )
                    before_model = time.monotonic()
                    try:
                        intents = self.classifier.classify(
                            question, catalogue, history, deadline - time.monotonic(), observation
                        )
                        trace["classification_status"] = (
                            "partial" if observation.get("rejected_requests") else "validated"
                        )
                    except ProviderError as error:
                        if error.code != "invalid_intent_plan":
                            raise
                        # Không sửa JSON hoặc suy đoán nghiệp vụ khi phân loại không đáng tin.
                        intents = SupportIntentPlan(
                            requests=[SupportIntent(kind="processing_failure", evidence=question)]
                        )
                        trace["classification_status"] = "processing_fallback"
                        trace["recovery_code"] = error.code
                    finally:
                        trace["model_ms"] = round((time.monotonic() - before_model) * 1000, 3)
                        trace["model_calls"] = int(observation.get("request_sent", True))
                        trace["usage"] = observation.get("usage")
                        for key in [
                            "http_status",
                            "failure_type",
                            "request_sent",
                            "response_model",
                            "finish_reason",
                            "intent_validation",
                            "rejected_requests",
                            "suppressed_requests",
                        ]:
                            if key in observation:
                                trace[key] = observation[key]
                elif direct_code is not None:
                    intents = SupportIntentPlan(
                        requests=[
                            SupportIntent(
                                kind="order_status",
                                evidence=question,
                                order_codes=[direct_code],
                            )
                        ]
                    )
                    trace["classification_status"] = "structured_input"
                else:
                    if set(action) != {"order_code"} or not re.fullmatch(
                        r"MAY-[0-9]{4}", action["order_code"]
                    ):
                        raise ProviderError("invalid_action", "Thao tác tra đơn không hợp lệ.")
                    if question != f"Tra trạng thái đơn {action['order_code']}":
                        raise ProviderError(
                            "invalid_action", "Thao tác có cấu trúc không nhận câu hỏi tự do."
                        )
                    intents = SupportIntentPlan(
                        requests=[
                            SupportIntent(
                                kind="order_status",
                                evidence=question,
                                order_codes=[action["order_code"]],
                            )
                        ]
                    )
                trace["intent_kinds"] = [request.kind for request in intents.requests]
                self._deadline(deadline)
                sources, blocks = {}, []
                reads_required = sum(
                    request.kind == "policy"
                    or (
                        request.kind == "order_status"
                        and len(request.order_codes) == 1
                        and not needs_order_confirmation(request, question, context)
                    )
                    for request in intents.requests
                )
                if reads_required > self.settings.max_tool_calls:
                    raise ProviderError(
                        "tool_budget_exceeded",
                        "Câu hỏi vượt số lần đọc nguồn cho phép. Bạn tách thành từng câu nhỏ nhé.",
                    )
                for index, request in enumerate(intents.requests):
                    codes = request.order_codes
                    self._deadline(deadline)
                    if request.kind in CONVERSATION_REPLIES:
                        template = CONVERSATION_REPLIES[request.kind]
                        blocks.append(
                            ReplyBlock(
                                intent_index=index,
                                kind=template[0],
                                status=template[1],
                                template_code=template[2],
                            )
                        )
                    elif request.kind == "policy":
                        selected = [
                            row
                            for row in catalogue
                            if request.topic == "all" or row["id"] == request.topic
                        ]
                        trace["reads"].append(
                            {
                                "tool": "get_store_policy",
                                "status": "found" if selected else "unavailable",
                            }
                        )
                        trace["tool_calls"] += 1
                        if not selected:
                            blocks.append(
                                ReplyBlock(
                                    intent_index=index,
                                    kind="unavailable",
                                    status="unavailable",
                                    template_code="policy_unavailable",
                                )
                            )
                        else:
                            fingerprint = hashlib.sha256(
                                json.dumps([row["revision_id"] for row in selected]).encode()
                            ).hexdigest()[:20]
                            source_id = f"policy:{request.topic}:{fingerprint}"
                            source = {
                                "source_id": source_id,
                                "type": "policy",
                                "title": "Chính sách Mây Store",
                                "items": selected,
                            }
                            sources[source_id] = source
                            blocks.append(
                                ReplyBlock(
                                    intent_index=index,
                                    kind="policy",
                                    status="answered",
                                    source_id=source_id,
                                    section_ids=[
                                        f"{row['id']}:{section['id']}"
                                        for row in selected
                                        for section in row["sections"]
                                    ],
                                )
                            )
                    elif len(codes) != 1:
                        choices = codes or context.order_choices
                        blocks.append(
                            ReplyBlock(
                                intent_index=index,
                                kind="clarification",
                                status="needs_input",
                                template_code="ask_single_order"
                                if len(choices) > 1
                                else "ask_order_code",
                                reference_codes=list(choices) if len(choices) > 1 else [],
                            )
                        )
                    elif needs_order_confirmation(request, question, context):
                        blocks.append(
                            ReplyBlock(
                                intent_index=index,
                                kind="clarification",
                                status="needs_input",
                                template_code="ask_confirm_order",
                                reference_codes=list(codes),
                            )
                        )
                    else:
                        order = self.orders.find(codes[0], actor)
                        trace["reads"].append(
                            {
                                "tool": "get_order_status",
                                "status": "found" if order else "unavailable",
                            }
                        )
                        trace["tool_calls"] += 1
                        if order is None:
                            blocks.append(
                                ReplyBlock(
                                    intent_index=index,
                                    kind="unavailable",
                                    status="unavailable",
                                    template_code="order_unavailable",
                                )
                            )
                        else:
                            source_id = f"order:{codes[0]}:{order['revision']}"
                            sources[source_id] = {
                                "type": "order",
                                "title": codes[0],
                                "source_id": source_id,
                                **order,
                            }
                            blocks.append(
                                ReplyBlock(
                                    intent_index=index,
                                    kind="order_status",
                                    status="answered",
                                    source_id=source_id,
                                    fields=list(ORDER_FIELDS),
                                )
                            )
                allowed_codes = [
                    code for request in intents.requests for code in request.order_codes
                ] + context.order_choices
                plan = self.validator.validate(
                    ReplyPlan(blocks=blocks), intents, sources, allowed_codes
                )
                plan.dialogue_state = next_state(intents, blocks, sources, context)
                content = self.renderer.render(plan, sources)
                self._deadline(deadline)
                trace["duration_ms"] = round((time.monotonic() - started) * 1000, 3)
                return BotReply(
                    content,
                    list(sources.values()),
                    trace["tool_calls"],
                    trace["model_calls"],
                    plan.model_dump(),
                    trace,
                )
        except ProviderError as error:
            trace["duration_ms"] = round((time.monotonic() - started) * 1000, 3)
            trace["error_code"] = error.code
            error.trace = trace
            if error.code in PUBLIC_PROVIDER_ERRORS:
                public_error = ProviderError(error.code, PUBLIC_PROVIDER_ERRORS[error.code])
                public_error.trace = trace
                raise public_error from error
            raise

    @staticmethod
    def _deadline(deadline):
        if time.monotonic() >= deadline:
            raise ProviderError(
                "provider_timeout", "Đã hết thời gian xử lý. Bạn có thể thử lại cùng yêu cầu."
            )
