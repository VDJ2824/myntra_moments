from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.product import ProductImage


class WishlistItemPublic(BaseModel):
    id: str
    userId: str
    productId: str
    productName: str
    slug: str
    brand: str
    category: str
    subcategory: str
    primaryImage: ProductImage | None = None
    currentPrice: Decimal
    priceWhenWishlisted: Decimal
    isAvailable: bool
    availableSizes: list[str] = Field(default_factory=list)
    availableColours: list[str] = Field(default_factory=list)
    occasions: list[str] = Field(default_factory=list)
    createdAt: datetime
    updatedAt: datetime


class WishlistEnvelope(BaseModel):
    items: list[WishlistItemPublic] = Field(default_factory=list)
