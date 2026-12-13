"""Dữ liệu cửa hàng: tiền nguyên VND, phiên bản và tham số ghi có giới hạn."""

from typing import Literal, Optional
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator

from support_chat.domain.schemas import StrictSchema


class ProductInput(StrictSchema):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(max_length=3000)
    image_url: str = Field(default="", max_length=1000)
    price_vnd: int = Field(gt=0, le=100000000)
    active: bool = True

    @field_validator("name", "description", "image_url")
    @classmethod
    def trim(cls, value):
        return value.strip()

    @field_validator("name")
    @classmethod
    def nonblank_name(cls, value):
        if not value:
            raise ValueError("Tên sản phẩm không được trống.")
        return value

    @field_validator("image_url")
    @classmethod
    def safe_image(cls, value):
        if value and not (
            value.startswith("/products/")
            or (urlparse(value).scheme == "https" and urlparse(value).hostname)
        ):
            raise ValueError("Ảnh cần là URL HTTPS hoặc ảnh sản phẩm của ứng dụng.")
        return value


class ProductUpdate(ProductInput):
    revision: int = Field(ge=1)


class CartItem(StrictSchema):
    product_id: str = Field(min_length=1, max_length=32)
    quantity: int = Field(ge=1, le=99)
    price_vnd: int = Field(gt=0, le=100000000)


class PlaceOrder(StrictSchema):
    items: list[CartItem] = Field(min_length=1, max_length=30)
    recipient_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(pattern=r"^[+0-9 ()-]{8,30}$")
    address: str = Field(min_length=8, max_length=500)
    payment_method: Literal["cod", "demo"]
    request_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{8,80}$")

    @field_validator("recipient_name", "address")
    @classmethod
    def trim(cls, value):
        return value.strip()

    @model_validator(mode="after")
    def distinct_products(self):
        if len({row.product_id for row in self.items}) != len(self.items):
            raise ValueError("Mỗi sản phẩm chỉ có một dòng trong giỏ.")
        if len(self.recipient_name) < 2 or len(self.address) < 8:
            raise ValueError("Cần tên và địa chỉ nhận hàng đầy đủ.")
        return self


class AdminOrderInput(PlaceOrder):
    customer_id: str = Field(min_length=1, max_length=32)


class OrderUpdate(StrictSchema):
    revision: int = Field(ge=1)
    fulfillment_status: Literal["pending", "confirmed", "shipping", "delivered", "cancelled"]
    expected_delivery: str = Field(max_length=80)
    customer_id: Optional[str] = Field(default=None, min_length=1, max_length=32)


class PolicySection(StrictSchema):
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,39}$")
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=3000)


class PolicyInput(StrictSchema):
    code: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,39}$")
    title: str = Field(min_length=1, max_length=120)
    sections: list[PolicySection] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def distinct_sections(self):
        if self.code == "all" or len({s.id for s in self.sections}) != len(self.sections):
            raise ValueError("Mã chính sách dành riêng hoặc mã mục bị trùng.")
        if not self.title.strip() or any(
            not s.title.strip() or not s.content.strip() for s in self.sections
        ):
            raise ValueError("Nội dung chính sách không được trống.")
        return self


class PolicyUpdate(PolicyInput):
    revision: int = Field(ge=1)


class PublishPolicy(StrictSchema):
    revision: int = Field(ge=1)
    number: int = Field(ge=1)
