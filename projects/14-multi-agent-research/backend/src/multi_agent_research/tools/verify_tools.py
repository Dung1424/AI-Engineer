"""CrewAI Tool kiểm định trích dẫn độc lập cho Citation Agent."""

from __future__ import annotations

import json
from typing import Callable

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from multi_agent_research.domain.schemas import DeepResearchReport, SourceItem
from multi_agent_research.domain.verifier import verify_deep_research_report


class CitationVerifyArgs(BaseModel):
    report_json: str = Field(description="Chuỗi JSON của DeepResearchReport.")
    sources_json: str = Field(description="Chuỗi JSON mảng SourceItem đã thu thập.")


class CitationVerifierTool(BaseTool):
    name: str = "citation_verifier_tool"
    description: str = (
        "Đối chiếu 100% mã trích dẫn [S#] trong báo cáo với kho nguồn thật, phát hiện mã nguồn ảo "
        "và kiểm tra độ khớp từ khóa giữa nhận định với đoạn trích nguồn."
    )
    args_schema: type[BaseModel] = CitationVerifyArgs
    on_call: Callable[[str, str], None] | None = None

    def _run(self, report_json: str, sources_json: str) -> str:
        if self.on_call:
            self.on_call(self.name, "Đối chiếu mã trích dẫn [S#] và độ khớp nguồn gốc")
        report = DeepResearchReport.model_validate_json(report_json)
        sources = [SourceItem.model_validate(item) for item in json.loads(sources_json)]
        verdict = verify_deep_research_report(report=report, sources=sources)
        return verdict.model_dump_json()
