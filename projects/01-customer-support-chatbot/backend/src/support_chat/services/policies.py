"""Nguồn chính sách đang công bố; thay đổi qua các thao tác quản trị rõ ràng."""


class PolicyService:
    def __init__(self, repository):
        self.repository = repository

    def published(self, topic="all"):
        return self.repository.published(topic)

    def list(self, actor):
        return self.repository.list(actor)

    def save(self, actor, payload, code=None):
        return self.repository.save(actor, payload, code)

    def publish(self, actor, code, payload):
        return self.repository.publish(actor, code, payload)
