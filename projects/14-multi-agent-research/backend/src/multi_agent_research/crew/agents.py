"""Khởi tạo các vai trò CrewAI theo kiến trúc Anthropic Orchestrator–Worker."""

from __future__ import annotations

from crewai import Agent, LLM
from crewai.tools import BaseTool


def build_lead_orchestrator(lead_llm: LLM) -> Agent:
    """Lead Agent (tầng 70B): đánh giá độ khó, phân rã Subagent động, kiểm tra lỗ hổng và tổng hợp báo cáo."""

    return Agent(
        role="Lead Research Orchestrator (Trưởng nhóm Nghiên cứu)",
        goal=(
            "Đánh giá độ phức tạp câu hỏi, chia thành 2–5 Subagent có góc nhìn không trùng lặp, "
            "phát hiện lỗ hổng kiến thức và tổng hợp báo cáo cuối gắn đúng trích dẫn [S#]."
        ),
        backstory=(
            "Bạn là kiến trúc sư nghiên cứu theo mô hình Orchestrator–Worker của Anthropic. "
            "Bạn luôn phân công rõ ranh giới từng nhánh, chỉ tổng hợp từ các bản nén sạch do Subagent gửi về "
            "và tuyệt đối không bịa số liệu hay trích dẫn."
        ),
        tools=[],
        llm=lead_llm,
        max_iter=2,
        max_retry_limit=0,
        allow_delegation=False,
        verbose=False,
    )


def build_worker_subagent(
    *,
    worker_llm: LLM,
    subagent_name: str,
    focus: str,
    tools: list[BaseTool] | None = None,
) -> Agent:
    """Worker Subagent động (tầng 8B): hoạt động trong cửa sổ ngữ cảnh cô lập để đọc & nén nguồn web."""

    return Agent(
        role=f"Research Subagent — {subagent_name}",
        goal=(
            f"Tập trung nghiên cứu đúng 1 góc nhìn: {focus}. "
            "Nén nội dung trang web thô thành các phát hiện ngắn gọn, trung thực kèm mã nguồn [S#] và chỉ rõ lỗ hổng nếu còn thiếu."
        ),
        backstory=(
            "Bạn là chuyên viên nghiên cứu thực địa chạy song song độc lập với các Subagent khác. "
            "Nhiệm vụ cốt lõi của bạn là NÉN NGỮ CẢNH: lọc bỏ rác HTML/SEO, chỉ giữ sự thật có dẫn chứng."
        ),
        tools=tools or [],
        llm=worker_llm,
        max_iter=2,
        max_retry_limit=0,
        allow_delegation=False,
        verbose=False,
    )
