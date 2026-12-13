"""API cửa hàng và quản trị; quyền ghi được kiểm lại trong transaction nghiệp vụ."""

from fastapi import APIRouter, Query

from support_chat.api.dependencies import ActorDependency, CommerceDependency, PolicyDependency
from support_chat.domain.commerce_schemas import (
    AdminOrderInput,
    OrderUpdate,
    PlaceOrder,
    PolicyInput,
    PolicyUpdate,
    ProductInput,
    ProductUpdate,
    PublishPolicy,
)

router = APIRouter(prefix="/api/v1")


@router.get("/products")
def products(
    service: CommerceDependency, offset: int = Query(0, ge=0), limit: int = Query(12, ge=1, le=50)
):
    return service.products(offset, limit)


@router.get("/products/{product_id}")
def product(product_id: str, service: CommerceDependency):
    return service.product(product_id)


@router.get("/orders")
def orders(
    service: CommerceDependency,
    actor: ActorDependency,
    offset: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=50),
):
    return service.orders(actor, offset, limit)


@router.post("/orders", status_code=201)
def checkout(payload: PlaceOrder, service: CommerceDependency, actor: ActorDependency):
    return service.checkout(actor, payload)


@router.get("/orders/{code}")
def order(code: str, service: CommerceDependency, actor: ActorDependency):
    return service.order(actor, code)


@router.get("/admin/products")
def admin_products(
    service: CommerceDependency,
    actor: ActorDependency,
    offset: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=50),
):
    return service.products(offset, limit, actor, admin=True)


@router.get("/admin/products/{product_id}")
def admin_product(product_id: str, service: CommerceDependency, actor: ActorDependency):
    return service.product(product_id, actor, admin=True)


@router.post("/admin/products", status_code=201)
def create_product(payload: ProductInput, service: CommerceDependency, actor: ActorDependency):
    return service.save_product(actor, payload)


@router.patch("/admin/products/{product_id}")
def update_product(
    product_id: str, payload: ProductUpdate, service: CommerceDependency, actor: ActorDependency
):
    return service.save_product(actor, payload, product_id)


@router.get("/admin/customers")
def customers(
    service: CommerceDependency,
    actor: ActorDependency,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    query: str = Query("", max_length=254),
):
    return service.customers(actor, offset, limit, query)


@router.get("/admin/orders")
def admin_orders(
    service: CommerceDependency,
    actor: ActorDependency,
    offset: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=50),
):
    return service.orders(actor, offset, limit, admin=True)


@router.get("/admin/orders/{code}")
def admin_order(code: str, service: CommerceDependency, actor: ActorDependency):
    return service.order(actor, code, admin=True)


@router.post("/admin/orders", status_code=201)
def create_order(payload: AdminOrderInput, service: CommerceDependency, actor: ActorDependency):
    return service.create_order(actor, payload)


@router.patch("/admin/orders/{code}")
def update_order(
    code: str, payload: OrderUpdate, service: CommerceDependency, actor: ActorDependency
):
    return service.update_order(actor, code, payload)


@router.get("/admin/policies")
def policies(service: PolicyDependency, actor: ActorDependency):
    return service.list(actor)


@router.post("/admin/policies", status_code=201)
def create_policy(payload: PolicyInput, service: PolicyDependency, actor: ActorDependency):
    return service.save(actor, payload)


@router.get("/admin/policies/{code}/revisions")
def policy_history(code: str, service: PolicyDependency, actor: ActorDependency):
    from support_chat.domain.errors import AppError

    for row in service.list(actor)["items"]:
        if row["code"] == code:
            return row
    raise AppError("not_found", "Không tìm thấy chính sách.", 404)


@router.patch("/admin/policies/{code}")
def update_policy(
    code: str, payload: PolicyUpdate, service: PolicyDependency, actor: ActorDependency
):
    return service.save(actor, payload, code)


@router.post("/admin/policies/{code}/publish")
def publish_policy(
    code: str, payload: PublishPolicy, service: PolicyDependency, actor: ActorDependency
):
    return service.publish(actor, code, payload)
