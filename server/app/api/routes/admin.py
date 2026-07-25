from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.dependencies.auth import require_admin
from app.api.dependencies.catalog import get_admin_service
from app.schemas.admin import (
    AdminProductEnvelope,
    AdminProductListEnvelope,
    DeliveryRuleEnvelope,
    DeliveryRuleListEnvelope,
    HomepageSlideEnvelope,
    HomepageSlideListEnvelope,
    InventoryEnvelope,
    InventoryUpdateRequest,
    OccasionEnvelope,
    OccasionThemeUpdateRequest,
    ProductUpdateRequest,
    VariantUpdateRequest,
)
from app.schemas.common import ApiSuccessResponse
from app.schemas.delivery_rule import DeliveryRuleCreate
from app.schemas.homepage import HomepageCarouselSlideCreate
from app.schemas.product import ProductCreate
from app.services.admin_service import AdminService
from app.utils.responses import success_response

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/products", response_model=ApiSuccessResponse[AdminProductListEnvelope])
async def list_admin_products(
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    products = await admin_service.list_products()
    return success_response(
        message="Admin products fetched successfully.", data={"products": products}
    )


@router.post("/products", response_model=ApiSuccessResponse[AdminProductEnvelope])
async def create_product(
    payload: ProductCreate,
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    product = await admin_service.create_product(payload)
    return success_response(message="Product created successfully.", data={"product": product})


@router.patch("/products/{product_id}", response_model=ApiSuccessResponse[AdminProductEnvelope])
async def update_product(
    product_id: str,
    payload: ProductUpdateRequest,
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    product = await admin_service.update_product(product_id, payload)
    return success_response(message="Product updated successfully.", data={"product": product})


@router.patch(
    "/products/{product_id}/variants", response_model=ApiSuccessResponse[AdminProductEnvelope]
)
async def replace_variants(
    product_id: str,
    payload: VariantUpdateRequest,
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    product = await admin_service.replace_product_variants(
        product_id, [item.model_dump() for item in payload.variants]
    )
    return success_response(
        message="Product variants updated successfully.", data={"product": product}
    )


@router.post(
    "/products/{product_id}/images", response_model=ApiSuccessResponse[AdminProductEnvelope]
)
async def upload_product_image(
    product_id: str,
    file: UploadFile = File(...),
    alt: str = Form(default=""),
    isPrimary: bool = Form(default=False),
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    product = await admin_service.upload_product_image(product_id, file, alt, isPrimary)
    return success_response(
        message="Product image uploaded successfully.", data={"product": product}
    )


@router.patch("/inventory/{sku}", response_model=ApiSuccessResponse[InventoryEnvelope])
async def update_inventory(
    sku: str,
    payload: InventoryUpdateRequest,
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    inventory = await admin_service.update_inventory(sku, payload.model_dump())
    return success_response(
        message="Inventory updated successfully.", data={"inventory": inventory}
    )


@router.get("/delivery-rules", response_model=ApiSuccessResponse[DeliveryRuleListEnvelope])
async def list_delivery_rules(
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    rules = await admin_service.list_delivery_rules()
    return success_response(
        message="Delivery rules fetched successfully.", data={"deliveryRules": rules}
    )


@router.put("/delivery-rules", response_model=ApiSuccessResponse[DeliveryRuleEnvelope])
async def update_delivery_rule(
    payload: DeliveryRuleCreate,
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    rule = await admin_service.update_delivery_rule(payload.model_dump())
    return success_response(
        message="Delivery rule updated successfully.", data={"deliveryRule": rule}
    )


@router.patch("/occasions/{occasion_id}", response_model=ApiSuccessResponse[OccasionEnvelope])
async def update_occasion(
    occasion_id: str,
    payload: OccasionThemeUpdateRequest,
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    occasion = await admin_service.update_occasion(
        occasion_id, payload.model_dump(exclude_none=True)
    )
    return success_response(message="Occasion updated successfully.", data={"occasion": occasion})


@router.post("/occasions/{occasion_id}/image", response_model=ApiSuccessResponse[OccasionEnvelope])
async def upload_occasion_image(
    occasion_id: str,
    file: UploadFile = File(...),
    alt: str = Form(default="Occasion hero"),
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    occasion = await admin_service.upload_occasion_image(occasion_id, file, alt)
    return success_response(
        message="Occasion image uploaded successfully.", data={"occasion": occasion}
    )


@router.get("/homepage/carousel", response_model=ApiSuccessResponse[HomepageSlideListEnvelope])
async def list_homepage_slides(
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    slides = await admin_service.list_homepage_slides()
    return success_response(
        message="Homepage slides fetched successfully.", data={"slides": slides}
    )


@router.put("/homepage/carousel", response_model=ApiSuccessResponse[HomepageSlideEnvelope])
async def upsert_homepage_slide(
    payload: HomepageCarouselSlideCreate,
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    slide = await admin_service.upsert_homepage_slide(payload.model_dump())
    return success_response(message="Homepage slide saved successfully.", data={"slide": slide})


@router.post(
    "/homepage/carousel/{slide_id}/image", response_model=ApiSuccessResponse[HomepageSlideEnvelope]
)
async def upload_homepage_slide_image(
    slide_id: str,
    file: UploadFile = File(...),
    alt: str = Form(default="Homepage hero slide"),
    _: dict = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    slide = await admin_service.upload_homepage_slide_image(slide_id, file, alt)
    return success_response(
        message="Homepage slide image uploaded successfully.", data={"slide": slide}
    )
