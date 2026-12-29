"""Bộ câu hỏi gợi ý đa lĩnh vực (chỉ là đề bài khởi tạo, 0 dữ liệu hay câu trả lời bịa sẵn)."""

from __future__ import annotations

STARTER_PROMPTS: list[dict[str, str]] = [
    {
        "id": "multi-agent-arch",
        "category": "Kiến trúc AI",
        "title": "So sánh LangGraph, CrewAI và Anthropic Orchestrator–Worker",
        "query": "So sánh kiến trúc, ưu nhược điểm và chi phí vận hành giữa LangGraph, CrewAI và mô hình Orchestrator–Worker của Anthropic khi xây hệ thống Multi-Agent production năm 2026",
    },
    {
        "id": "vllm-vs-api",
        "category": "Hạ tầng LLM",
        "title": "Tự vận hành vLLM trên GPU hay dùng Cloud API?",
        "query": "Phân tích kỹ thuật và chi phí giữa tự vận hành mô hình Open-Weight bằng vLLM (FP8/AWQ) so với gọi Cloud LLM API cho doanh nghiệp vừa tại Việt Nam",
    },
    {
        "id": "ev-vietnam-2026",
        "category": "Thị trường",
        "title": "Thị trường xe điện & hạ tầng trạm sạc tại Việt Nam",
        "query": "Nghiên cứu hiện trạng thị trường xe điện, đối thủ chính và bài toán hạ tầng trạm sạc tại Việt Nam giai đoạn 2025–2026",
    },
    {
        "id": "pdpl-ai-vn",
        "category": "Pháp lý & An toàn",
        "title": "Tuân thủ Nghị định 13/2023 khi triển khai AI doanh nghiệp",
        "query": "Các yêu cầu pháp lý cốt lõi của Nghị định 13/2023/NĐ-CP và biện pháp kỹ thuật bảo vệ dữ liệu cá nhân khi doanh nghiệp Việt Nam triển khai chatbot và Agent AI",
    },
]
