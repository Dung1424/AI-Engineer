from fastapi import APIRouter, Request

from recommendation.domain.schemas import FeedbackInput, RecommendationInput

router = APIRouter(prefix="/api")


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.recommendations.workspace(request.state.owner_id)


@router.post("/feedback")
def feedback(data: FeedbackInput, request: Request):
    return request.app.state.recommendations.feedback(request.state.owner_id, data)


@router.post("/recommendations")
def recommendations(data: RecommendationInput, request: Request):
    return request.app.state.recommendations.recommendations(request.state.owner_id, data)
