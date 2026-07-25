from fastapi import APIRouter, Depends, status

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.catalog import get_wishlist_service
from app.schemas.common import ApiSuccessResponse
from app.schemas.wishlist import WishlistEnvelope, WishlistItemPublic
from app.services.wishlist_service import WishlistService
from app.utils.responses import success_response

router = APIRouter(prefix="/wishlist", tags=["Wishlist"])


@router.get("", response_model=ApiSuccessResponse[WishlistEnvelope])
async def get_wishlist(
    current_user: dict = Depends(get_current_user),
    wishlist_service: WishlistService = Depends(get_wishlist_service),
):
    result = await wishlist_service.list_items(current_user["id"])
    return success_response(message="Wishlist fetched successfully.", data=result)


@router.post(
    "/{product_id}",
    response_model=ApiSuccessResponse[dict[str, WishlistItemPublic]],
    status_code=status.HTTP_201_CREATED,
)
async def add_wishlist_item(
    product_id: str,
    current_user: dict = Depends(get_current_user),
    wishlist_service: WishlistService = Depends(get_wishlist_service),
):
    result = await wishlist_service.add_item(current_user["id"], product_id)
    return success_response(message="Wishlist item saved successfully.", data=result)


@router.delete("/{product_id}", response_model=ApiSuccessResponse[dict])
async def remove_wishlist_item(
    product_id: str,
    current_user: dict = Depends(get_current_user),
    wishlist_service: WishlistService = Depends(get_wishlist_service),
):
    await wishlist_service.remove_item(current_user["id"], product_id)
    return success_response(message="Wishlist item removed successfully.")
