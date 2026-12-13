"""Chỗ duy nhất route lấy service đã ghép; danh tính lấy từ middleware mỗi request."""

from typing import Annotated

from fastapi import Depends, Request

from support_chat.domain.actors import ActorContext
from support_chat.domain.errors import AppError
from support_chat.repositories.sessions import COOKIE_NAME
from support_chat.services.application import ApplicationServices
from support_chat.services.auth import AuthService
from support_chat.services.chat import ChatService
from support_chat.services.commerce import CommerceService
from support_chat.services.conversations import ConversationService
from support_chat.services.policies import PolicyService
from support_chat.services.support import SupportService
from support_chat.services.system import SystemService


def get_services(request: Request) -> ApplicationServices:
    return request.app.state.services


def get_auth_service(services: ApplicationServices = Depends(get_services)) -> AuthService:
    return services.auth


def get_actor(request: Request, auth: AuthService = Depends(get_auth_service)) -> ActorContext:
    return auth.authenticate(request.cookies.get(COOKIE_NAME), request.state.request_id)


def get_request_context(actor: ActorContext = Depends(get_actor)) -> ActorContext:
    if actor.role != "customer":
        raise AppError("role_not_allowed", "Màn hình chat này dành cho khách hàng.", 403)
    return actor


def get_chat_service(services: ApplicationServices = Depends(get_services)) -> ChatService:
    return services.chat


def get_conversation_service(
    services: ApplicationServices = Depends(get_services),
) -> ConversationService:
    return services.conversations


def get_support_service(services: ApplicationServices = Depends(get_services)) -> SupportService:
    return services.support


def get_system_service(services: ApplicationServices = Depends(get_services)) -> SystemService:
    return services.system


ContextDependency = Annotated[ActorContext, Depends(get_request_context)]
ChatDependency = Annotated[ChatService, Depends(get_chat_service)]
ConversationDependency = Annotated[ConversationService, Depends(get_conversation_service)]
SupportDependency = Annotated[SupportService, Depends(get_support_service)]
SystemDependency = Annotated[SystemService, Depends(get_system_service)]

AuthDependency = Annotated[AuthService, Depends(get_auth_service)]
ActorDependency = Annotated[ActorContext, Depends(get_actor)]


def get_commerce_service(services: ApplicationServices = Depends(get_services)):
    return services.commerce


def get_policy_service(services: ApplicationServices = Depends(get_services)):
    return services.policies


CommerceDependency = Annotated[CommerceService, Depends(get_commerce_service)]
PolicyDependency = Annotated[PolicyService, Depends(get_policy_service)]
