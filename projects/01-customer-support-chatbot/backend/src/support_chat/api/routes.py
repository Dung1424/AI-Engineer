"""HTTP nhận/trả schema; dependency cấp service và phạm vi của từng request."""

from fastapi import APIRouter, Query, Response

from support_chat.api.dependencies import (
    ChatDependency,
    ContextDependency,
    ConversationDependency,
    SupportDependency,
    SystemDependency,
)
from support_chat.domain.schemas import (
    ConversationDetail,
    ConversationPage,
    ConversationResponse,
    CreateConversation,
    FeedbackRequest,
    HandoffRequest,
    RenameConversation,
    SendMessage,
    SendResponse,
    StructuredOrderAction,
    SupportRequest,
)

router = APIRouter(prefix="/api/v1")


@router.get("/system")
def system(service: SystemDependency):
    return service.info()


@router.get("/store")
def store(service: SystemDependency):
    return service.store_info()


@router.get("/conversations", response_model=ConversationPage)
def list_conversations(
    service: ConversationDependency,
    context: ContextDependency,
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
):
    return service.list(context.owner_id, limit, offset, actor=context)


@router.post("/conversations", status_code=201, response_model=ConversationResponse)
def create_conversation(
    payload: CreateConversation, service: ConversationDependency, context: ContextDependency
):
    return service.create(context.owner_id, payload.provider, actor=context)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: str, service: ConversationDependency, context: ContextDependency
):
    return service.detail(conversation_id, context.owner_id, actor=context)


@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
def rename_conversation(
    conversation_id: str,
    payload: RenameConversation,
    service: ConversationDependency,
    context: ContextDependency,
):
    return service.rename(conversation_id, context.owner_id, payload.title, actor=context)


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: str, service: ConversationDependency, context: ContextDependency
):
    service.delete(conversation_id, context.owner_id, actor=context)
    return Response(status_code=204)


@router.post("/conversations/{conversation_id}/messages", response_model=SendResponse)
def send_message(
    conversation_id: str,
    payload: SendMessage,
    service: ChatDependency,
    context: ContextDependency,
):
    return service.send(
        conversation_id, context.owner_id, payload.request_id, payload.content, actor=context
    )


@router.post("/conversations/{conversation_id}/handoff")
def handoff(
    conversation_id: str,
    payload: HandoffRequest,
    service: SupportDependency,
    context: ContextDependency,
):
    return service.handoff(conversation_id, context.owner_id, actor=context, **payload.model_dump())


@router.post("/conversations/{conversation_id}/resume")
def resume(
    conversation_id: str,
    payload: SupportRequest,
    service: SupportDependency,
    context: ContextDependency,
):
    return service.resume(conversation_id, context.owner_id, actor=context, **payload.model_dump())


@router.patch("/conversations/{conversation_id}/messages/{message_id}/feedback")
def feedback(
    conversation_id: str,
    message_id: str,
    payload: FeedbackRequest,
    service: SupportDependency,
    context: ContextDependency,
):
    return service.feedback(
        conversation_id, message_id, context.owner_id, payload.rating, actor=context
    )


@router.post("/conversations/{conversation_id}/actions", response_model=SendResponse)
def order_action(
    conversation_id: str,
    payload: StructuredOrderAction,
    service: ChatDependency,
    context: ContextDependency,
):
    return service.send(
        conversation_id,
        context.owner_id,
        payload.request_id,
        f"Tra trạng thái đơn {payload.order_code}",
        actor=context,
        action={"order_code": payload.order_code},
    )


@router.get("/conversations/{conversation_id}/events", response_model=ConversationDetail)
def conversation_events(
    conversation_id: str,
    service: SupportDependency,
    context: ContextDependency,
    after: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
):
    return service.customer_events(conversation_id, context.owner_id, context, after, limit)
