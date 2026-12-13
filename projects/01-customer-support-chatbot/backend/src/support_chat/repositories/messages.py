"""Ghi tin và cursor tăng đơn điệu trong cùng transaction hội thoại."""

import uuid

from support_chat.repositories.conversations import timestamp
from support_chat.repositories.models import Message


def append_message(
    session, conversation, role, content, *, turn_id=None, author_id=None, client_message_id=None
):
    conversation.message_cursor += 1
    conversation.updated_at = timestamp()
    message = Message(
        id=uuid.uuid4().hex,
        conversation_id=conversation.id,
        turn_id=turn_id,
        role=role,
        content=content,
        author_id=author_id,
        client_message_id=client_message_id,
        sequence=conversation.message_cursor,
        legacy=False,
        created_at=timestamp(),
    )
    session.add(message)
    session.flush()
    return message
