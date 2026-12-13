"""Khu hỗ trợ nhân viên; danh tính và quyền lấy từ phiên backend."""

from typing import Literal, Optional

from fastapi import APIRouter, Query

from support_chat.api.dependencies import ActorDependency, SupportDependency
from support_chat.domain.support_schemas import ResolveTicket, StaffMessage, TicketAction

router = APIRouter(prefix="/api/v1/staff")


@router.get("/tickets")
def inbox(
    service: SupportDependency,
    actor: ActorDependency,
    view: Literal["waiting", "mine", "closed"] = "waiting",
    cursor: Optional[str] = Query(None, max_length=100),
    limit: int = Query(20, ge=1, le=50),
):
    return service.inbox(actor, view, cursor, limit)


@router.get("/tickets/{ticket_id}")
def detail(ticket_id: str, service: SupportDependency, actor: ActorDependency):
    return service.detail(ticket_id, actor)


@router.get("/tickets/{ticket_id}/events")
def events(
    ticket_id: str,
    service: SupportDependency,
    actor: ActorDependency,
    after: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
):
    return service.detail(ticket_id, actor, after, limit)


@router.post("/tickets/{ticket_id}/claim")
def claim(
    ticket_id: str, payload: TicketAction, service: SupportDependency, actor: ActorDependency
):
    return service.handle(ticket_id, actor, "claim", **payload.model_dump())


@router.post("/tickets/{ticket_id}/messages")
def message(
    ticket_id: str, payload: StaffMessage, service: SupportDependency, actor: ActorDependency
):
    return service.handle(ticket_id, actor, "message", **payload.model_dump())


@router.post("/tickets/{ticket_id}/resolve")
def resolve(
    ticket_id: str, payload: ResolveTicket, service: SupportDependency, actor: ActorDependency
):
    return service.handle(ticket_id, actor, "resolve", **payload.model_dump())
