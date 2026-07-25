from fastapi import APIRouter, Depends

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.catalog import get_homepage_service
from app.schemas.common import ApiSuccessResponse
from app.schemas.homepage import HomepageDataEnvelope
from app.services.homepage_service import HomepageService
from app.utils.responses import success_response

router = APIRouter(tags=["Homepage"])


@router.get("/homepage", response_model=ApiSuccessResponse[HomepageDataEnvelope])
async def get_homepage(
    homepage_service: HomepageService = Depends(get_homepage_service),
    current_user: dict | None = Depends(get_current_user),
):
    data = await homepage_service.get_homepage_data(current_user)
    return success_response(message="Homepage data fetched successfully.", data=data)
