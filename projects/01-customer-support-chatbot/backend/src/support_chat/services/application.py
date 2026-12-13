"""Các service được ghép một lần tại composition root, dùng chung trong process."""

from dataclasses import dataclass

from support_chat.services.auth import AuthService
from support_chat.services.chat import ChatService
from support_chat.services.commerce import CommerceService
from support_chat.services.conversations import ConversationService
from support_chat.services.policies import PolicyService
from support_chat.services.support import SupportService
from support_chat.services.system import SystemService


@dataclass(frozen=True)
class ApplicationServices:
    commerce: CommerceService
    policies: PolicyService
    auth: AuthService
    chat: ChatService
    conversations: ConversationService
    support: SupportService
    system: SystemService
