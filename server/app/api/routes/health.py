from fastapi import APIRouter

from app.schemas.common import ApiSuccessResponse
from app.schemas.health import HealthData
from app.utils.responses import success_response

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=ApiSuccessResponse[HealthData])
async def health_check():
    return success_response(message="Service is healthy.", data={"status": "ok"})
