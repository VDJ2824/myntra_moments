from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.catalog import (
    get_product_service,
    get_review_service,
    get_review_summary_service,
)
from app.schemas.common import ApiSuccessResponse
from app.schemas.product import ProductDetailEnvelope, ProductListEnvelope, ProductListParams
from app.schemas.review import (
    ReviewCreate,
    ReviewListEnvelope,
    ReviewPublic,
    ReviewSummaryEnvelope,
    ReviewUpdate,
)
from app.services.product_service import ProductService
from app.services.review_service import ReviewService
from app.services.review_summary_service import ReviewSummaryService
from app.utils.responses import success_response

router = APIRouter(tags=["Products"])


def parse_product_list_params(
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=12, ge=1, le=50),
    search: str | None = None,
    occasion: str | None = None,
    category: str | None = None,
    accessoryCategory: str | None = None,
    colour: str | None = None,
    colourFamily: str | None = None,
    size: str | None = None,
    minPrice: float | None = Query(default=None, ge=0),
    maxPrice: float | None = Query(default=None, ge=0),
    minRating: float | None = Query(default=None, ge=0, le=5),
    brand: str | None = None,
    style: str | None = None,
    sort: str = Query(default="newest"),
) -> ProductListParams:
    try:
        return ProductListParams(
            page=page,
            pageSize=pageSize,
            search=search,
            occasion=occasion,
            category=category,
            accessoryCategory=accessoryCategory,
            colour=colour,
            colourFamily=colourFamily,
            size=size,
            minPrice=minPrice,
            maxPrice=maxPrice,
            minRating=minRating,
            brand=brand,
            style=style,
            sort=sort,
        )
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc


@router.get("/products", response_model=ApiSuccessResponse[ProductListEnvelope])
async def list_products(
    params: Annotated[ProductListParams, Depends(parse_product_list_params)],
    product_service: ProductService = Depends(get_product_service),
):
    result = await product_service.list_products(params)
    return success_response(message="Products fetched successfully.", data=result)


@router.get("/products/{slug}", response_model=ApiSuccessResponse[ProductDetailEnvelope])
async def get_product_detail(
    slug: str,
    product_service: ProductService = Depends(get_product_service),
):
    result = await product_service.get_product_by_slug(slug)
    return success_response(message="Product fetched successfully.", data=result)


@router.get("/products/{product_id}/reviews", response_model=ApiSuccessResponse[ReviewListEnvelope])
async def get_product_reviews(
    product_id: str,
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=50),
    review_service: ReviewService = Depends(get_review_service),
):
    result = await review_service.list_reviews(product_id, page, pageSize)
    return success_response(message="Reviews fetched successfully.", data=result)


@router.get(
    "/products/{product_id}/review-summary",
    response_model=ApiSuccessResponse[ReviewSummaryEnvelope],
)
async def get_product_review_summary(
    product_id: str,
    review_summary_service: ReviewSummaryService = Depends(get_review_summary_service),
):
    result = await review_summary_service.get_summary(product_id)
    return success_response(message="Review summary fetched successfully.", data=result)


@router.post(
    "/products/{product_id}/reviews",
    response_model=ApiSuccessResponse[ReviewPublic],
    status_code=status.HTTP_201_CREATED,
)
async def create_product_review(
    product_id: str,
    payload: ReviewCreate,
    current_user: dict = Depends(get_current_user),
    review_service: ReviewService = Depends(get_review_service),
):
    result = await review_service.create_review(product_id, current_user, payload)
    return success_response(message="Review created successfully.", data=result)


@router.patch("/reviews/{review_id}", response_model=ApiSuccessResponse[ReviewPublic])
async def update_review(
    review_id: str,
    payload: ReviewUpdate,
    current_user: dict = Depends(get_current_user),
    review_service: ReviewService = Depends(get_review_service),
):
    result = await review_service.update_review(review_id, current_user, payload)
    return success_response(message="Review updated successfully.", data=result)


@router.delete("/reviews/{review_id}", response_model=ApiSuccessResponse[dict])
async def delete_review(
    review_id: str,
    current_user: dict = Depends(get_current_user),
    review_service: ReviewService = Depends(get_review_service),
):
    await review_service.delete_review(review_id, current_user)
    return success_response(message="Review deleted successfully.")
