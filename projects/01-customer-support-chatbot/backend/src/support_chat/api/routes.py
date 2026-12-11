"""HTTP chỉ nhận/trả dữ liệu; nghiệp vụ thuộc service/repository, tool không nằm ở route."""

from fastapi import APIRouter, Query, Request, Response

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
)
from support_chat.services.store_tools import POLICIES

router = APIRouter(prefix="/api/v1")


@router.get("/system")
def system(request: Request):
    settings = request.app.state.settings
    return {
        "app_name": "Mây Support",
        "version": "0.1.0",
        "default_provider": settings.default_provider,
        "model": (
            settings.cloudflare_model
            if settings.default_provider == "cloudflare"
            else settings.ollama_model
            if settings.default_provider == "ollama"
            else None
        ),
        "models": {
            "cloudflare": settings.cloudflare_model,
            "ollama": settings.ollama_model or None,
        },
        "ollama": request.app.state.ollama.status(),
        "cloudflare": request.app.state.cloudflare.status(),
        "demo_available": True,
        "session_scope": "anonymous_browser",
        "store_data": "fictional",
    }


@router.get("/store")
def store():
    return {
        "name": "Mây Store",
        "policies": POLICIES,
    }


@router.get("/conversations", response_model=ConversationPage)
def list_conversations(
    request: Request, limit: int = Query(20, ge=1, le=50), offset: int = Query(0, ge=0)
):
    return request.app.state.conversations.list(request.state.owner_id, limit, offset)


@router.post("/conversations", status_code=201, response_model=ConversationResponse)
def create_conversation(payload: CreateConversation, request: Request):
    provider = payload.provider or request.app.state.settings.default_provider
    return request.app.state.conversations.create(request.state.owner_id, provider)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: str, request: Request):
    return request.app.state.conversations.detail(conversation_id, request.state.owner_id)


@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
def rename_conversation(conversation_id: str, payload: RenameConversation, request: Request):
    return request.app.state.conversations.rename(
        conversation_id, request.state.owner_id, payload.title
    )


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, request: Request):
    request.app.state.conversations.delete(conversation_id, request.state.owner_id)
    return Response(status_code=204)


@router.post("/conversations/{conversation_id}/messages", response_model=SendResponse)
def send_message(conversation_id: str, payload: SendMessage, request: Request):
    return request.app.state.chat.send(
        conversation_id, request.state.owner_id, payload.request_id, payload.content
    )


@router.post("/conversations/{conversation_id}/handoff")
def handoff(conversation_id: str, payload: HandoffRequest, request: Request):
    return request.app.state.conversations.handoff(
        conversation_id, request.state.owner_id, payload.reason
    )


@router.post("/conversations/{conversation_id}/resume")
def resume(conversation_id: str, request: Request):
    return request.app.state.conversations.resume(conversation_id, request.state.owner_id)


@router.patch("/conversations/{conversation_id}/messages/{message_id}/feedback")
def feedback(conversation_id: str, message_id: str, payload: FeedbackRequest, request: Request):
    return request.app.state.conversations.feedback(
        conversation_id, message_id, request.state.owner_id, payload.rating
    )
