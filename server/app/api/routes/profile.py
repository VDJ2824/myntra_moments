from fastapi import APIRouter, Body, Depends

from app.api.controllers import profile_controller
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.profile import get_profile_service
from app.schemas.common import ApiSuccessResponse
from app.schemas.profile import (
    AddressDeleteGuard,
    AddressUpdate,
    ProfileEnvelope,
    ProfileUpdateRequest,
    SetDefaultAddressRequest,
)
from app.services.profile_service import ProfileService

router = APIRouter(tags=["Profile"])


@router.get("/me", response_model=ApiSuccessResponse[ProfileEnvelope])
async def profile_me(current_user: dict = Depends(get_current_user)):
    return await profile_controller.get_profile(current_user)


@router.patch("/me", response_model=ApiSuccessResponse[ProfileEnvelope])
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    updated = await profile_service.update_profile(current_user["id"], payload)
    return await profile_controller.update_profile(updated)


@router.post("/me/addresses", response_model=ApiSuccessResponse[ProfileEnvelope])
async def add_address(
    payload: AddressUpdate,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    updated = await profile_service.add_address(current_user["id"], payload)
    return await profile_controller.update_profile(updated)


@router.patch("/me/addresses/{address_id}", response_model=ApiSuccessResponse[ProfileEnvelope])
async def update_address(
    address_id: str,
    payload: AddressUpdate,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    updated = await profile_service.update_address(current_user["id"], address_id, payload)
    return await profile_controller.update_profile(updated)


@router.delete("/me/addresses/{address_id}", response_model=ApiSuccessResponse[ProfileEnvelope])
async def delete_address(
    address_id: str,
    payload: AddressDeleteGuard = Body(default=AddressDeleteGuard()),
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    updated = await profile_service.delete_address(
        current_user["id"],
        address_id,
        payload.replacementAddressId,
    )
    return await profile_controller.update_profile(updated)


@router.post("/me/addresses/default", response_model=ApiSuccessResponse[ProfileEnvelope])
async def set_default_address(
    payload: SetDefaultAddressRequest,
    current_user: dict = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    updated = await profile_service.set_default_address(current_user["id"], payload.addressId)
    return await profile_controller.update_profile(updated)
