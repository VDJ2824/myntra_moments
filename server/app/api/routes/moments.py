from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.catalog import get_moment_service
from app.schemas.common import ApiSuccessResponse
from app.schemas.moment import (
    MomentCreateRequest,
    MomentEnvelope,
    MomentListEnvelope,
    MomentRecreateEnvelope,
    MomentRemixAlternativesEnvelope,
    MomentRemixEnvelope,
    MomentRemixSaveRequest,
    MomentStatusUpdateRequest,
    MomentUpdateRequest,
)
from app.services.moment_service import MomentService
from app.utils.responses import success_response

router = APIRouter(prefix="/moments", tags=["Moments"])


@router.get("", response_model=ApiSuccessResponse[MomentListEnvelope])
async def list_moments(
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.list_moments(current_user["id"])
    return success_response(message="Moments fetched successfully.", data=result)


@router.post(
    "",
    response_model=ApiSuccessResponse[MomentEnvelope],
    status_code=status.HTTP_201_CREATED,
)
async def create_moment(
    payload: MomentCreateRequest,
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.create_moment(current_user["id"], payload)
    return success_response(message="Moment saved successfully.", data=result)


@router.get("/{moment_id}", response_model=ApiSuccessResponse[MomentEnvelope])
async def get_moment(
    moment_id: str,
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.get_moment(current_user["id"], moment_id)
    return success_response(message="Moment fetched successfully.", data=result)


@router.patch("/{moment_id}", response_model=ApiSuccessResponse[MomentEnvelope])
async def update_moment(
    moment_id: str,
    payload: MomentUpdateRequest,
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.update_moment(current_user["id"], moment_id, payload)
    return success_response(message="Moment updated successfully.", data=result)


@router.patch("/{moment_id}/status", response_model=ApiSuccessResponse[MomentEnvelope])
async def update_moment_status(
    moment_id: str,
    payload: MomentStatusUpdateRequest,
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.update_status(current_user["id"], moment_id, payload)
    return success_response(message="Moment status updated successfully.", data=result)


@router.post("/{moment_id}/recreate", response_model=ApiSuccessResponse[MomentRecreateEnvelope])
async def recreate_moment(
    moment_id: str,
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.recreate_moment(current_user["id"], moment_id)
    return success_response(message="Moment recreated successfully.", data=result)


@router.post("/{moment_id}/remix", response_model=ApiSuccessResponse[MomentRemixEnvelope])
async def remix_moment(
    moment_id: str,
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.remix_context(current_user["id"], moment_id)
    return success_response(message="Moment remix context fetched successfully.", data=result)


@router.get(
    "/{moment_id}/items/{product_id}/alternatives",
    response_model=ApiSuccessResponse[MomentRemixAlternativesEnvelope],
)
async def remix_alternatives(
    moment_id: str,
    product_id: str,
    colour: str | None = Query(default=None),
    brand: str | None = Query(default=None),
    maxPrice: float | None = Query(default=None),
    categoryScope: str = Query(default="same-category"),
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.remix_alternatives(
        current_user["id"],
        moment_id,
        product_id,
        colour=colour,
        brand=brand,
        max_price=maxPrice,
        category_scope=categoryScope,
    )
    return success_response(message="Remix alternatives fetched successfully.", data=result)


@router.post("/{moment_id}/remix/save", response_model=ApiSuccessResponse[MomentEnvelope])
async def save_remix(
    moment_id: str,
    payload: MomentRemixSaveRequest,
    current_user: dict = Depends(get_current_user),
    moment_service: MomentService = Depends(get_moment_service),
):
    result = await moment_service.save_remix(current_user["id"], moment_id, payload)
    return success_response(message="Moment remix saved successfully.", data=result)
