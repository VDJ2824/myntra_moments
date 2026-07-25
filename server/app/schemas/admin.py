from pydantic import BaseModel, Field

from app.schemas.delivery_rule import DeliveryRulePublic
from app.schemas.homepage import HomepageCarouselSlide
from app.schemas.image import CloudinaryImageMetadata
from app.schemas.inventory import InventoryRecordPublic
from app.schemas.occasion import OccasionPublic
from app.schemas.product import ProductPublic
from app.schemas.product_variant import ProductVariantPublic


class AdminProductEnvelope(BaseModel):
    product: ProductPublic


class AdminProductListEnvelope(BaseModel):
    products: list[ProductPublic]


class ProductUpdateRequest(BaseModel):
    name: str | None = None
    brand: str | None = None
    description: str | None = None
    category: str | None = None
    subcategory: str | None = None
    gender: str | None = None
    originalPrice: float | None = Field(default=None, gt=0)
    discountedPrice: float | None = Field(default=None, gt=0)
    occasions: list[str] | None = None
    styles: list[str] | None = None
    formalityLevel: str | None = None
    patterns: list[str] | None = None
    materials: list[str] | None = None
    colours: list[str] | None = None
    careInstructions: list[str] | None = None
    tags: list[str] | None = None
    isActive: bool | None = None


class VariantUpdateRequest(BaseModel):
    variants: list[ProductVariantPublic]


class InventoryUpdateRequest(BaseModel):
    warehouse: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=40)
    quantity: int = Field(ge=0)
    dispatchHours: int = Field(ge=1, le=240)


class InventoryEnvelope(BaseModel):
    inventory: list[InventoryRecordPublic]


class OccasionThemeUpdateRequest(BaseModel):
    description: str | None = None
    gradientStart: str | None = None
    gradientEnd: str | None = None
    accentColour: str | None = None
    heroImage: str | CloudinaryImageMetadata | None = None
    supportedCategories: list[str] | None = None
    suggestedAccessoryTypes: list[str] | None = None
    styleKeywords: list[str] | None = None
    formalityLevel: str | None = None
    isActive: bool | None = None


class OccasionEnvelope(BaseModel):
    occasion: OccasionPublic


class HomepageSlideEnvelope(BaseModel):
    slide: HomepageCarouselSlide


class HomepageSlideListEnvelope(BaseModel):
    slides: list[HomepageCarouselSlide]


class DeliveryRuleEnvelope(BaseModel):
    deliveryRule: DeliveryRulePublic


class DeliveryRuleListEnvelope(BaseModel):
    deliveryRules: list[DeliveryRulePublic]
