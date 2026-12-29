"""Định nghĩa các crewai.Task chuẩn Pydantic cho Orchestrator–Worker Research."""

from __future__ import annotations

import json
from typing import Literal

from crewai import Agent, Task
from pydantic import BaseModel, Field


class SubagentPlanItemLLM(BaseModel):
    name: str
    focus: str
    queries: list[str] = Field(min_length=1, max_length=2)
    expected_output: str = "Tóm tắt phát hiện cốt lõi kèm dẫn chứng [S#]"


class PlanLLM(BaseModel):
    complexity: Literal["simple", "moderate", "complex"] = "moderate"
    effort_rationale: str
    research_goal: str
    subagents: list[SubagentPlanItemLLM] = Field(min_length=2, max_length=5)


class SubagentCompressLLM(BaseModel):
    compressed_summary: str
    key_findings: list[str] = Field(default_factory=list)
    evidence_quotes: list[str] = Field(default_factory=list)
    gaps_found: list[str] = Field(default_factory=list)


class GapCheckLLM(BaseModel):
    needs_followup: bool = False
    gap_reason: str = ""
    followup_name: str = ""
    followup_focus: str = ""
    followup_queries: list[str] = Field(default_factory=list)


class ReportSectionLLM(BaseModel):
    heading: str
    content: str
    key_points: list[str] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)


class ConflictItemLLM(BaseModel):
    topic: str
    view_a: str
    source_a: str
    view_b: str
    source_b: str
    note: str


class SynthesisLLM(BaseModel):
    title: str
    executive_answer: str
    sections: list[ReportSectionLLM] = Field(min_length=2, max_length=6)
    key_takeaways: list[str] = Field(default_factory=list)
    conflicts: list[ConflictItemLLM] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


def build_plan_task(*, agent: Agent, query: str, max_subagents: int) -> Task:
    return Task(
        description=(
            f"Phân tích câu hỏi nghiên cứu sau và lập kế hoạch theo kiến trúc Anthropic Orchestrator–Worker:\n"
            f"CÂU HỎI: '{query}'\n\n"
            "Quy tắc Effort Scaling:\n"
            "- Câu đơn giản/đơn chiều -> complexity='simple', sinh đúng 2 Subagent.\n"
            "- Câu trung bình -> complexity='moderate', sinh 3 Subagent.\n"
            f"- Câu phức tạp/so sánh nhiều khía cạnh -> complexity='complex', sinh từ 4 đến tối đa {max_subagents} Subagent.\n"
            "Yêu cầu bằng tiếng Việt:\n"
            "1. Mỗi Subagent phải phụ trách 1 góc nhìn RIÊNG BIỆT, không chồng chéo từ khóa.\n"
            "2. Mỗi Subagent có 1–2 `queries` tìm kiếm web ngắn gọn, thực tế (3–7 từ khóa sắc nét).\n"
            "3. `effort_rationale` giải thích ngắn gọn vì sao chọn đúng số Subagent đó."
        ),
        expected_output="Đối tượng JSON hợp lệ theo schema PlanLLM.",
        agent=agent,
        output_pydantic=PlanLLM,
    )


def build_subagent_compress_task(
    *,
    agent: Agent,
    query: str,
    focus: str,
    sources_payload: list[dict],
) -> Task:
    return Task(
        description=(
            f"Bạn là Subagent cô lập đang nghiên cứu nhánh: '{focus}' cho câu hỏi gốc '{query}'.\n"
            f"Dưới đây là các nguồn THẬT bạn vừa tìm & đọc được (CHỈ ĐƯỢC gắn mã nguồn trong danh sách này):\n"
            f"{json.dumps(sources_payload, ensure_ascii=False, indent=2)}\n\n"
            "Nhiệm vụ NÉN NGỮ CẢNH bằng tiếng Việt:\n"
            "1. `compressed_summary`: tóm tắt súc tích 2–3 câu những gì tìm thấy từ nguồn thật, gắn mã [S#].\n"
            "2. `key_findings`: 3–4 phát hiện quan trọng nhất, mỗi ý gắn đúng mã [S#].\n"
            "3. `evidence_quotes`: 1–2 câu trích dẫn/số liệu cụ thể rút từ nguồn gốc.\n"
            "4. `gaps_found`: liệt kê 0–2 điểm còn thiếu thông tin nếu nguồn chưa trả lời trọn vẹn nhánh này."
        ),
        expected_output="Đối tượng JSON hợp lệ theo schema SubagentCompressLLM.",
        agent=agent,
        output_pydantic=SubagentCompressLLM,
    )


def build_gap_check_task(
    *,
    agent: Agent,
    query: str,
    briefs_summary: list[dict],
) -> Task:
    return Task(
        description=(
            f"Kiểm tra độ phủ nghiên cứu cho câu hỏi: '{query}'.\n"
            f"Các bản nén Subagent đã trả về:\n{json.dumps(briefs_summary, ensure_ascii=False, indent=2)}\n\n"
            "Nếu toàn bộ các góc nhìn đã đủ nguồn tốt, đặt `needs_followup=false`.\n"
            "Chỉ đặt `needs_followup=true` khi có 1 khoảng trống lớn chưa có dữ liệu đáng tin, và đề xuất 1 Subagent bổ sung "
            "(`followup_name`, `followup_focus`, 1–2 `followup_queries` ngắn gọn)."
        ),
        expected_output="Đối tượng JSON hợp lệ theo schema GapCheckLLM.",
        agent=agent,
        output_pydantic=GapCheckLLM,
    )


def build_synthesis_task(
    *,
    agent: Agent,
    query: str,
    research_goal: str,
    briefs_payload: list[dict],
    valid_source_ids: list[str],
    citation_feedback: list[dict] | None = None,
) -> Task:
    feedback_block = ""
    if citation_feedback:
        feedback_block = (
            "\nBẮT BUỘC SỬA CÁC LỖI TRÍCH DẪN SAU TỪ CITATION VERIFIER:\n"
            f"{json.dumps(citation_feedback, ensure_ascii=False, indent=2)}\n"
        )
    return Task(
        description=(
            f"Tổng hợp Báo cáo Deep Research bằng tiếng Việt cho câu hỏi: '{query}'.\n"
            f"Mục tiêu: {research_goal}\n"
            f"Danh sách mã nguồn hợp lệ DUY NHẤT: {', '.join(valid_source_ids) or 'chưa có nguồn web'}\n"
            f"Các bản nén ngữ cảnh từ Subagent:\n{json.dumps(briefs_payload, ensure_ascii=False, indent=2)}\n"
            f"{feedback_block}\n"
            "Yêu cầu:\n"
            "1. `executive_answer`: trả lời thẳng vào câu hỏi trong 3–4 câu sắc nét, gắn [S#].\n"
            "2. `sections`: 2–5 phần phân tích theo từng góc nhìn đã nghiên cứu, mọi luận điểm gắn đúng [S#].\n"
            "3. `key_takeaways`: 3–5 kết luận hành động rõ ràng có gắn [S#].\n"
            "4. `conflicts`: nếu các nguồn có quan điểm/số liệu khác nhau, nêu rõ (không có thì để mảng rỗng).\n"
            "5. `limitations`: nêu trung thực giới hạn dữ liệu hoặc điểm chưa có nguồn xác thực. TUYỆT ĐỐI KHÔNG BỊA MÃ [S#]."
        ),
        expected_output="Đối tượng JSON hợp lệ theo schema SynthesisLLM.",
        agent=agent,
        output_pydantic=SynthesisLLM,
    )
