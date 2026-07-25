from fastapi import APIRouter, Depends

from app.api.dependencies.catalog import get_occasion_service
from app.schemas.common import ApiSuccessResponse
from app.schemas.occasion import OccasionListEnvelope
from app.services.occasion_service import OccasionService
from app.utils.responses import success_response

router = APIRouter(tags=["Occasions"])


@router.get("/occasions", response_model=ApiSuccessResponse[OccasionListEnvelope])
async def list_occasions(occasion_service: OccasionService = Depends(get_occasion_service)):
    occasions = await occasion_service.list_occasions()
    return success_response(
        message="Occasions fetched successfully.", data={"occasions": occasions}
    )
