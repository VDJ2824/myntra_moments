from datetime import UTC, datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.image import CloudinaryImageMetadata
from app.schemas.inventory import InventoryRecordPublic
from app.schemas.product_variant import ProductVariantCreate, ProductVariantPublic


class ProductImage(CloudinaryImageMetadata):
    pass


class ProductBase(BaseModel):
    id: str = Field(min_length=4, max_length=80)
    name: str = Field(min_length=3, max_length=160)
    slug: str = Field(min_length=3, max_length=180)
    brand: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=20, max_length=2000)
    category: str = Field(min_length=2, max_length=80)
    subcategory: str = Field(min_length=2, max_length=80)
    gender: str = Field(min_length=2, max_length=40)
    originalPrice: float = Field(gt=0)
    discountedPrice: float = Field(gt=0)
    occasions: list[str] = Field(default_factory=list)
    occasionSlugs: list[str] = Field(default_factory=list)
    styles: list[str] = Field(default_factory=list)
    formalityLevel: str = Field(min_length=2, max_length=40)
    patterns: list[str] = Field(default_factory=list)
    materials: list[str] = Field(default_factory=list)
    colours: list[str] = Field(default_factory=list)
    careInstructions: list[str] = Field(default_factory=list)
    variants: list[ProductVariantCreate] = Field(default_factory=list)
    images: list[ProductImage] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    averageRating: float = Field(default=0, ge=0, le=5)
    ratingCount: int = Field(default=0, ge=0)
    isActive: bool = True
    createdAt: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updatedAt: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("discountedPrice")
    @classmethod
    def validate_discounted_price(cls, value: float, info):
        original_price = info.data.get("originalPrice")
        if original_price is not None and value > original_price:
            raise ValueError("Discounted price cannot exceed original price.")
        return value


class ProductCreate(ProductBase):
    pass


class ProductPublic(ProductBase):
    variants: list[ProductVariantPublic]
    inventory: list[InventoryRecordPublic] = Field(default_factory=list)


class ProductListItem(BaseModel):
    id: str
    name: str
    slug: str
    brand: str
    category: str
    subcategory: str
    gender: str
    discountedPrice: float
    originalPrice: float
    occasions: list[str]
    styles: list[str]
    colours: list[str]
    averageRating: float
    ratingCount: int
    primaryImage: ProductImage | None = None
    variants: list[ProductVariantPublic]
    isActive: bool
    createdAt: datetime
    updatedAt: datetime


class ProductListEnvelope(BaseModel):
    products: list[ProductListItem]
    meta: dict


class ProductDetailEnvelope(BaseModel):
    product: ProductPublic


class ProductListParams(BaseModel):
    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=12, ge=1, le=50)
    search: str | None = None
    occasion: str | None = None
    category: str | None = None
    accessoryCategory: str | None = None
    colour: str | None = None
    colourFamily: str | None = None
    size: str | None = None
    minPrice: float | None = Field(default=None, ge=0)
    maxPrice: float | None = Field(default=None, ge=0)
    minRating: float | None = Field(default=None, ge=0, le=5)
    brand: str | None = None
    style: str | None = None
    sort: str = "newest"

    @field_validator(
        "occasion",
        "category",
        "accessoryCategory",
        "colour",
        "colourFamily",
        "size",
        "brand",
        "style",
        mode="before",
    )
    @classmethod
    def normalize_optional_strings(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("sort")
    @classmethod
    def validate_sort(cls, value: str) -> str:
        allowed = {"price_asc", "price_desc", "rating_desc", "newest"}
        if value not in allowed:
            raise ValueError("Invalid sort value.")
        return value

    @field_validator("maxPrice")
    @classmethod
    def validate_max_price(cls, value: float | None, info):
        min_price = info.data.get("minPrice")
        if value is not None and min_price is not None and value < min_price:
            raise ValueError("maxPrice must be greater than or equal to minPrice.")
        return value
