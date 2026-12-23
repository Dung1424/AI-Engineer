from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from task_agent.domain.schemas import CreateTicketInput, DecisionInput, StartInput

router = APIRouter(prefix="/api")

TEAM_LABELS = {
    "engineering": "Kỹ thuật",
    "billing": "Thanh toán",
    "care": "Chăm sóc khách hàng",
}


def _render_markdown_report(detail: dict) -> str:
    lines = [
        f"# Biên bản Tác vụ Agent — {detail['ticket_id']} (Run `{detail['id'][:8]}`)",
        "",
        f"- **Trạng thái cuối:** `{detail['status']}`",
        f"- **Chế độ:** {detail.get('provider', {}).get('label', detail['mode'])}",
        f"- **Mục tiêu:** {detail['goal']}",
        f"- **Thời điểm tạo:** {detail['created_at']}",
        "",
    ]
    proposal = detail.get("proposal") or {}
    if proposal:
        team_label = TEAM_LABELS.get(proposal.get("team_id", ""), proposal.get("team_id", ""))
        lines.extend(
            [
                "## Đề xuất gói hành động",
                f"- **Nhóm xử lý:** {team_label} (`{proposal.get('team_id')}`)",
                f"- **Mức ưu tiên:** `{proposal.get('priority')}`",
                f"- **Hành động nghiệp vụ:** {proposal.get('action_label', proposal.get('action_type'))}",
                f"- **Đơn hàng liên quan:** `{proposal.get('order_id') or 'Không có'}`",
                f"- **Số tiền hoàn:** {proposal.get('refund_amount_vnd', 0):,}đ",
                f"- **Lý do:** {proposal.get('rationale')}",
                f"- **Phản hồi dự kiến gửi khách:** {proposal.get('customer_reply')}",
                f"- **Ghi chú nội bộ gốc:** {proposal.get('draft_note')}",
            ]
        )
        sla = proposal.get("sla_target")
        if sla:
            lines.append(
                f"- **Cam kết SLA:** Phản hồi ≤ {sla['response_hours']}h · Xử lý ≤ {sla['resolution_hours']}h"
            )
        flags = proposal.get("security_flags") or []
        if flags:
            lines.append(f"- **Cảnh báo bảo mật (Prompt Injection):** {'; '.join(flags)}")
        lines.append("")

    receipt = detail.get("receipt")
    if receipt:
        lines.extend(
            [
                "## Biên nhận thực thi (Action Receipt)",
                f"- **Mã băm đề xuất (SHA-256):** `{receipt['proposal_hash']}`",
                f"- **Revision:** {receipt['before']['revision']} → {receipt['after']['revision']}",
                f"- **Người duyệt có chỉnh ghi chú:** {'Có' if receipt.get('edited_by_human') else 'Không'}",
                f"- **Ghi chú cuối lưu vào ticket:** {receipt.get('final_note')}",
                f"- **Áp dụng lúc:** {receipt['applied_at']}",
                "",
            ]
        )

    lines.append("## Nhật ký các bước gọi công cụ")
    step = 0
    for event in detail.get("events", []):
        if event["kind"] == "tool_call":
            step += 1
            p = event["payload"]
            lines.append(f"{step}. **`{p['name']}`** — tham số: `{p['arguments']}`")
    if step == 0:
        lines.append("- Chưa có bước gọi tool nào.")
    return "\n".join(lines) + "\n"


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.store.workspace(request.state.owner_id)


@router.post("/workspace/reset")
def reset_workspace(request: Request):
    return request.app.state.workspace.reset(request.state.owner_id)


@router.post("/tickets", status_code=201)
def create_ticket(data: CreateTicketInput, request: Request):
    return request.app.state.workspace.create_ticket(request.state.owner_id, data)


@router.get("/provider")
def provider(request: Request):
    return request.app.state.workspace.provider()


@router.post("/runs", status_code=202)
def start(data: StartInput, request: Request):
    return request.app.state.workspace.start(request.state.owner_id, data)


@router.get("/runs/{run_id}")
def detail(run_id: str, request: Request):
    return request.app.state.store.detail(request.state.owner_id, run_id)


@router.post("/runs/{run_id}/decision", status_code=202)
def decide(run_id: str, data: DecisionInput, request: Request):
    return request.app.state.workspace.decide(request.state.owner_id, run_id, data)


@router.post("/runs/{run_id}/retry", status_code=202)
def retry(run_id: str, request: Request):
    return request.app.state.workspace.retry(request.state.owner_id, run_id)


@router.get("/runs/{run_id}/export")
def export(run_id: str, request: Request, format: Literal["json", "markdown"] = "json"):
    data = request.app.state.store.detail(request.state.owner_id, run_id)
    if format == "markdown":
        return PlainTextResponse(
            _render_markdown_report(data),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="agent-run-{run_id[:8]}.md"'},
        )
    return JSONResponse(
        data,
        headers={"Content-Disposition": f'attachment; filename="agent-run-{run_id[:8]}.json"'},
    )
