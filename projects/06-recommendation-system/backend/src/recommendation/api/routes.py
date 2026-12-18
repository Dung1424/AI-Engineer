"""Routes API của Mây Picks có xác thực RBAC, Item-to-Item, Online Analytics, Policy động và Retrain."""

from fastapi import APIRouter, Depends, Query, Request

from recommendation.api.dependencies import current_actor, require_roles
from recommendation.domain.schemas import (
    CatalogItemCreateInput,
    FeedbackInput,
    PolicyUpdateInput,
    RecommendationInput,
    RetrainInput,
)

router = APIRouter(prefix="/api")


@router.get("/workspace")
def workspace(request: Request, actor: dict = Depends(current_actor)):
    return request.app.state.recommendations.workspace(actor["id"], actor=actor)


@router.post("/feedback")
def feedback(
    data: FeedbackInput,
    request: Request,
    actor: dict = Depends(current_actor),
):
    return request.app.state.recommendations.feedback(actor["id"], data)


@router.post("/recommendations")
def recommendations(
    data: RecommendationInput,
    request: Request,
    actor: dict = Depends(current_actor),
):
    return request.app.state.recommendations.recommendations(
        actor["id"], data, request_id=request.state.request_id
    )


@router.get("/items/{item_id}/similar")
def similar_items_route(
    item_id: str,
    request: Request,
    top_k: int = Query(default=4, ge=1, le=8),
    _actor: dict = Depends(current_actor),
):
    return request.app.state.recommendations.similar(item_id, top_k=top_k)


@router.get("/admin/analytics")
def admin_analytics(request: Request, _actor: dict = Depends(require_roles("admin"))):
    return request.app.state.recommendations.analytics()


@router.put("/admin/policy")
def admin_update_policy(
    data: PolicyUpdateInput,
    request: Request,
    actor: dict = Depends(require_roles("admin")),
):
    return {"policy": request.app.state.recommendations.update_policy(data, actor["email"])}


@router.post("/admin/retrain")
def admin_retrain(
    data: RetrainInput,
    request: Request,
    _actor: dict = Depends(require_roles("admin")),
):
    return request.app.state.recommendations.retrain(
        include_live_interactions=data.include_live_interactions
    )


@router.post("/admin/catalog", status_code=201)
def admin_create_catalog_item(
    data: CatalogItemCreateInput,
    request: Request,
    actor: dict = Depends(require_roles("admin")),
):
    return request.app.state.recommendations.create_catalog_item(data, actor["email"])


@router.delete("/admin/catalog/{item_id}")
def admin_delete_catalog_item(
    item_id: str,
    request: Request,
    _actor: dict = Depends(require_roles("admin")),
):
    return request.app.state.recommendations.delete_catalog_item(item_id)
