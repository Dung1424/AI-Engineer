"""Nghiệp vụ hội thoại; repository chịu trách nhiệm transaction và kiểm owner."""


class ConversationService:
    def __init__(self, repository, default_provider):
        self.repository = repository
        self.default_provider = default_provider

    def create(self, owner_id, provider=None, actor=None):
        return self.repository.create(owner_id, provider or self.default_provider, actor=actor)

    def list(self, owner_id, limit, offset, actor=None):
        return self.repository.list(owner_id, limit, offset, actor=actor)

    def detail(self, conversation_id, owner_id, actor=None):
        return self.repository.detail(conversation_id, owner_id, actor=actor)

    def rename(self, conversation_id, owner_id, title, actor=None):
        return self.repository.rename(conversation_id, owner_id, title, actor=actor)

    def delete(self, conversation_id, owner_id, actor=None):
        return self.repository.delete(conversation_id, owner_id, actor=actor)
