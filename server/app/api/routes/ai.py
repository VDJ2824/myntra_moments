from fastapi import APIRouter, Depends

from app.ai.schemas import AIExtractEnvelope, AIExtractRequest
from app.api.dependencies.ai import get_ai_service
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.catalog import get_recommendation_assistant_service
from app.schemas.assistant import (
    RecommendationModificationEnvelope,
    RecommendationModificationRequest,
)
from app.schemas.common import ApiSuccessResponse
from app.services.ai_service import AIService
from app.services.recommendation_assistant_service import RecommendationAssistantService
from app.utils.responses import success_response

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/extract-preferences", response_model=ApiSuccessResponse[AIExtractEnvelope])
async def extract_preferences(
    payload: AIExtractRequest,
    ai_service: AIService = Depends(get_ai_service),
):
    result = await ai_service.extract_preferences(payload.text, payload.timezone)
    return success_response(message="Preferences extracted successfully.", data=result)


@router.post(
    "/modify-recommendation",
    response_model=ApiSuccessResponse[RecommendationModificationEnvelope],
)
async def modify_recommendation(
    payload: RecommendationModificationRequest,
    current_user: dict = Depends(get_current_user),
    assistant_service: RecommendationAssistantService = Depends(
        get_recommendation_assistant_service
    ),
):
    result = await assistant_service.modify_recommendation(current_user["id"], payload)
    return success_response(message="Recommendation modified successfully.", data=result)
