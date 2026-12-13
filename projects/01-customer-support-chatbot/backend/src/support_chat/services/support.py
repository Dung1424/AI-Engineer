"""Thao tác hỗ trợ do khách chủ động yêu cầu, tách khỏi quyết định của model."""


class SupportService:
    def __init__(self, repository, conversations):
        self.repository = repository
        self.conversations = conversations

    def handoff(self, conversation_id, owner_id, reason, actor=None, **kwargs):
        return self.repository.handoff(conversation_id, owner_id, reason, actor, **kwargs)

    def resume(self, conversation_id, owner_id, actor=None, **kwargs):
        return self.repository.resume(conversation_id, owner_id, actor, **kwargs)

    def inbox(self, actor, view, cursor, limit):
        return self.repository.inbox(actor, view, cursor, limit)

    def detail(self, ticket_id, actor, after=None, limit=100):
        return self.repository.detail(ticket_id, actor, after, limit)

    def handle(self, ticket_id, actor, action, **kwargs):
        return self.repository.handle(ticket_id, actor, action, **kwargs)

    def customer_events(self, conversation_id, owner_id, actor, after, limit):
        return self.repository.customer_events(conversation_id, owner_id, actor, after, limit)

    def feedback(self, conversation_id, message_id, owner_id, rating, actor=None):
        return self.conversations.feedback(
            conversation_id, message_id, owner_id, rating, actor=actor
        )
