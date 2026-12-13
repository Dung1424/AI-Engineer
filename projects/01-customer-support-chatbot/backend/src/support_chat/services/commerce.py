"""Các thao tác cửa hàng; API không truy cập session hoặc truy vấn SQL."""

from support_chat.domain.commerce_schemas import PlaceOrder


class CommerceService:
    def __init__(self, repository):
        self.repository = repository

    def products(self, offset=0, limit=12, actor=None, admin=False):
        return self.repository.products(offset, limit, actor, admin)

    def product(self, product_id, actor=None, admin=False):
        return self.repository.product(product_id, actor, admin)

    def save_product(self, actor, payload, product_id=None):
        return self.repository.save_product(actor, payload, product_id)

    def customers(self, actor, offset, limit, query):
        return self.repository.customers(actor, offset, limit, query)

    def checkout(self, actor, payload):
        return self.repository.checkout(actor, payload)

    def create_order(self, actor, payload):
        order = PlaceOrder.model_validate(payload.model_dump(exclude={"customer_id"}))
        return self.repository.checkout(actor, order, payload.customer_id)

    def orders(self, actor, offset=0, limit=12, admin=False):
        return self.repository.orders(actor, offset, limit, admin)

    def order(self, actor, code, admin=False):
        return self.repository.order(actor, code, admin)

    def update_order(self, actor, code, payload):
        return self.repository.update_order(actor, code, payload)
