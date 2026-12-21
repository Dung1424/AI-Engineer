"""Routes API cục bộ của Mây Picks: Workspace, Feedback, Gợi ý, Item-to-Item và Studio vận hành."""

from fastapi import APIRouter, Query, Request

from recommendation.api.middleware import LOCAL_WORKSPACE_OWNER
from recommendation.domain.schemas import (
    CatalogItemCreateInput,
    FeedbackInput,
    PolicyUpdateInput,
    RecommendationInput,
    RetrainInput,
)

router = APIRouter(prefix="/api")


def _owner_id(request: Request) -> str:
    return getattr(request.state, "owner_id", LOCAL_WORKSPACE_OWNER)


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.recommendations.workspace(_owner_id(request))


@router.post("/feedback")
def feedback(data: FeedbackInput, request: Request):
    return request.app.state.recommendations.feedback(_owner_id(request), data)


@router.post("/recommendations")
def recommendations(data: RecommendationInput, request: Request):
    return request.app.state.recommendations.recommendations(
        _owner_id(request), data, request_id=request.state.request_id
    )


@router.get("/items/{item_id}/similar")
def similar_items_route(
    item_id: str,
    request: Request,
    top_k: int = Query(default=4, ge=1, le=8),
):
    return request.app.state.recommendations.similar(item_id, top_k=top_k)


@router.get("/admin/analytics")
def admin_analytics(request: Request):
    return request.app.state.recommendations.analytics()


@router.put("/admin/policy")
def admin_update_policy(data: PolicyUpdateInput, request: Request):
    return {"policy": request.app.state.recommendations.update_policy(data, _owner_id(request))}


@router.post("/admin/retrain")
def admin_retrain(data: RetrainInput, request: Request):
    return request.app.state.recommendations.retrain(
        include_live_interactions=data.include_live_interactions
    )


@router.post("/admin/catalog", status_code=201)
def admin_create_catalog_item(data: CatalogItemCreateInput, request: Request):
    return request.app.state.recommendations.create_catalog_item(data, _owner_id(request))


@router.delete("/admin/catalog/{item_id}")
def admin_delete_catalog_item(item_id: str, request: Request):
    return request.app.state.recommendations.delete_catalog_item(item_id)
