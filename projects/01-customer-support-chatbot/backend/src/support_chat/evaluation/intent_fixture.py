"""Nguồn tổng hợp cho benchmark intent; không thay kiểm quyền trên database sản phẩm."""

from support_chat.evaluation.fixtures import ORDER, POLICIES
from support_chat.services.intent_workflow import SourceSnapshot


class IntentFixtureSource:
    """Giả lập adapter đã được cấp phạm vi một đơn mẫu và hai chính sách."""

    def read_policy(self, topic):
        value = POLICIES.get(topic)
        if value is None:
            return None
        return SourceSnapshot(
            "policy", topic, value["source_id"], value["text"], value["section_id"]
        )

    def read_order(self, order_code):
        if order_code != ORDER["order_code"]:
            return None
        content = f"Đơn {ORDER['order_code']}: {ORDER['status']}. Tổng: {ORDER['total_vnd']} VND."
        return SourceSnapshot("order_status", order_code, ORDER["source_id"], content)
