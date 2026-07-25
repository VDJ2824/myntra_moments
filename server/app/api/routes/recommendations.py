from fastapi import APIRouter, Depends

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.catalog import get_recommendation_service
from app.schemas.common import ApiSuccessResponse
from app.schemas.recommendation import RecommendationEnvelope, RecommendationGenerateRequest
from app.services.recommendation_service import RecommendationService
from app.utils.responses import success_response

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])
legacy_router = APIRouter(prefix="/recommendation", tags=["Recommendations"])


async def _generate(
    payload: RecommendationGenerateRequest,
    current_user: dict = Depends(get_current_user),
    recommendation_service: RecommendationService = Depends(get_recommendation_service),
):
    result = await recommendation_service.generate(current_user["id"], payload)
    return success_response(message="Moment recommendation generated successfully.", data=result)


@router.post("/generate", response_model=ApiSuccessResponse[RecommendationEnvelope])
async def generate_recommendation(
    payload: RecommendationGenerateRequest,
    current_user: dict = Depends(get_current_user),
    recommendation_service: RecommendationService = Depends(get_recommendation_service),
):
    return await _generate(payload, current_user, recommendation_service)


@legacy_router.post("/generate", response_model=ApiSuccessResponse[RecommendationEnvelope])
async def generate_recommendation_legacy(
    payload: RecommendationGenerateRequest,
    current_user: dict = Depends(get_current_user),
    recommendation_service: RecommendationService = Depends(get_recommendation_service),
):
    return await _generate(payload, current_user, recommendation_service)
