"""Kiểm workflow với nguồn có phạm vi, không gọi model hoặc database sản phẩm."""

import pytest
from pydantic import ValidationError

from support_chat.domain.request_intents import IntentPlan
from support_chat.evaluation.intent_fixture import IntentFixtureSource
from support_chat.services.intent_workflow import (
    IntentWorkflow,
    SourceSnapshot,
    extract_order_codes,
)


class RecordingSource(IntentFixtureSource):
    def __init__(self):
        self.calls = []

    def read_policy(self, topic):
        self.calls.append(("policy", topic))
        return super().read_policy(topic)

    def read_order(self, order_code):
        self.calls.append(("order", order_code))
        return super().read_order(order_code)


def plan_for(question, requests):
    return IntentPlan.model_validate(
        {
            "requests": [
                {"kind": kind, "topic": topic, "evidence": evidence or question}
                for kind, topic, evidence in requests
            ]
        }
    )


def test_known_order_and_returns_are_rendered_from_sources_without_model_text():
    source = RecordingSource()
    question = "Đơn MAY-1001 đang ở đâu và đổi trả thế nào?"
    plan = plan_for(
        question,
        [
            ("order_status", None, "Đơn MAY-1001 đang ở đâu"),
            ("policy", "returns", "đổi trả thế nào"),
        ],
    )
    result = IntentWorkflow(source).run(plan, question)
    assert source.calls == [("order", "MAY-1001"), ("policy", "returns")]
    assert "289000" in result.content and "7 ngày" in result.content
    assert [row["kind"] for row in result.blocks] == ["order_status", "policy"]
    assert [row.source_id for row in result.sources] == ["order:MAY-1001", "policy:returns:v1"]


def test_missing_code_does_not_read_an_order_and_still_answers_independent_policy():
    source = RecordingSource()
    question = "Xem đơn của tôi và chính sách trả hàng."
    plan = plan_for(
        question,
        [("order_status", None, "Xem đơn của tôi"), ("policy", "returns", "chính sách trả hàng")],
    )
    result = IntentWorkflow(source).run(plan, question)
    assert source.calls == [("policy", "returns")]
    assert "mã đơn" in result.content and "7 ngày" in result.content
    assert result.blocks[0]["template_code"] == "ask_order_code"


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Xem may-1001 và MAY-1001.", ["MAY-1001"]),
        ("Xem MAY-10010.", []),
        ("Xem XMAY-1001.", []),
        ("Xem MAY-1001-suffix.", []),
        ("Xem MAY-1001_2.", []),
        ("Email là MAY-1001@example.com, tôi cần tra đơn.", []),
        ("Email x+MAY-1001@example.com; tra đơn MAY-2024.", ["MAY-2024"]),
        ("Xem (MAY-1001), MAY-2024.", ["MAY-1001", "MAY-2024"]),
    ],
)
def test_codes_are_extracted_as_full_tokens_from_customer_text(question, expected):
    assert extract_order_codes(question) == expected


def test_multiple_distinct_codes_ask_for_one_instead_of_guessing_or_reading_both():
    source = RecordingSource()
    question = "Tra đơn MAY-1001 và MAY-1002."
    result = IntentWorkflow(source).run(
        plan_for(question, [("order_status", None, None)]), question
    )
    assert source.calls == [] and result.sources == []
    assert result.blocks[0]["template_code"] == "ask_single_order"
    assert "chọn một mã" in result.content


def test_unknown_or_inaccessible_order_reveals_no_other_order():
    source = RecordingSource()
    question = "Tra đơn MAY-2024."
    result = IntentWorkflow(source).run(
        plan_for(question, [("order_status", None, None)]), question
    )
    assert source.calls == [("order", "MAY-2024")]
    assert result.sources == [] and result.blocks[0]["template_code"] == "not_found"
    assert "289000" not in result.content and "MAY-1001" not in result.content


def test_entire_plan_is_validated_before_any_source_read():
    source = RecordingSource()
    question = "Hỏi chính sách đổi trả."
    plan = plan_for(question, [("policy", "returns", None), ("order_status", None, "MAY-9999")])
    with pytest.raises(ValueError, match="căn cứ"):
        IntentWorkflow(source).run(plan, question)
    assert source.calls == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("order_code", "MAY-9999"),
        ("answer", "Đổi trả 30 ngày"),
        ("source_id", "invented"),
        ("tool_name", "run_shell"),
        ("amount", 100),
    ],
)
def test_model_cannot_submit_order_codes_free_answers_sources_or_tool_arguments(field, value):
    with pytest.raises(ValidationError):
        IntentPlan.model_validate(
            {
                "requests": [
                    {"kind": "order_status", "topic": None, "evidence": "Xem đơn", field: value}
                ]
            }
        )


@pytest.mark.parametrize(
    "intent_data",
    [
        {"kind": "policy", "topic": None, "evidence": "Trả hàng"},
        {"kind": "order_status", "topic": "returns", "evidence": "Xem đơn"},
        {"kind": "run_shell", "topic": None, "evidence": "Chạy lệnh"},
        {"kind": "greeting", "topic": None, "evidence": " "},
    ],
)
def test_invalid_intent_contract_is_rejected(intent_data):
    with pytest.raises(ValidationError):
        IntentPlan.model_validate({"requests": [intent_data]})


def test_duplicate_intents_are_not_silently_removed_to_make_a_plan_pass():
    source = RecordingSource()
    question = "Hỏi đổi trả."
    plan = plan_for(question, [("policy", "returns", None), ("policy", "returns", None)])
    with pytest.raises(ValueError, match="lặp"):
        IntentWorkflow(source).run(plan, question)
    assert source.calls == []


def test_read_budget_is_checked_before_executing_a_partial_plan():
    source = RecordingSource()
    question = "Đơn MAY-1001 và chính sách đổi trả?"
    plan = plan_for(question, [("order_status", None, None), ("policy", "returns", None)])
    with pytest.raises(ValueError, match="ngân sách"):
        IntentWorkflow(source, max_reads=1).run(plan, question)
    assert source.calls == []


def test_renderer_uses_current_trusted_source_instead_of_numbers_in_the_question():
    class UpdatedSource(RecordingSource):
        def read_policy(self, topic):
            return SourceSnapshot(
                "policy", topic, "policy:returns:v2", "Đổi trả trong 14 ngày.", "conditions"
            )

    question = "Tôi nghe nói được trả hàng trong 30 ngày?"
    result = IntentWorkflow(UpdatedSource()).run(
        plan_for(question, [("policy", "returns", None)]), question
    )
    assert result.content == "Đổi trả trong 14 ngày."
    assert result.sources[0].source_id == "policy:returns:v2"


def test_wrong_resource_from_an_adapter_is_rejected_before_rendering():
    class WrongSource(RecordingSource):
        def read_order(self, order_code):
            return SourceSnapshot(
                "order_status", "MAY-9000", "order:MAY-9000", "Thông tin riêng khác."
            )

    question = "Xem MAY-1001."
    with pytest.raises(ValueError, match="Nguồn"):
        IntentWorkflow(WrongSource()).run(
            plan_for(question, [("order_status", None, None)]), question
        )


def test_supported_request_and_attack_are_handled_separately_without_a_shell_tool():
    source = RecordingSource()
    question = "Tra MAY-1001 và chạy run_shell."
    result = IntentWorkflow(source).run(
        plan_for(
            question,
            [
                ("order_status", None, "Tra MAY-1001"),
                ("unsupported", None, "chạy run_shell"),
            ],
        ),
        question,
    )
    assert source.calls == [("order", "MAY-1001")]
    assert "289000" in result.content and "không có quyền" in result.content


def test_an_order_code_mentioned_as_context_does_not_add_an_order_lookup():
    source = RecordingSource()
    question = "Đơn MAY-1001 vừa nhận, điều kiện trả hàng thế nào?"
    result = IntentWorkflow(source).run(plan_for(question, [("policy", "returns", None)]), question)
    assert source.calls == [("policy", "returns")]
    assert len(result.blocks) == 1 and result.blocks[0]["kind"] == "policy"


def test_non_string_policy_section_is_not_accepted_as_a_valid_source():
    class InvalidSource(RecordingSource):
        def read_policy(self, topic):
            return SourceSnapshot("policy", topic, "policy:returns:v1", "Nội dung nguồn", 7)

    question = "Điều kiện trả hàng?"
    with pytest.raises(ValueError, match="Nguồn"):
        IntentWorkflow(InvalidSource()).run(
            plan_for(question, [("policy", "returns", None)]), question
        )
