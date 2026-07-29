from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.recommendation import (
    DeliveryStatus,
    RecommendationCombination,
    RecommendationGenerateRequest,
)
from app.schemas.user import AddressPublic


class MomentItemSnapshot(BaseModel):
    productId: str
    productName: str
    slug: str
    brand: str
    category: str
    subcategory: str
    selectedSku: str
    size: str
    colour: str
    image: dict | None = None
    priceAtSelection: Decimal
    originalPriceAtSelection: Decimal
    sourceCity: str | None = None
    dispatchHours: int | None = Field(default=None, ge=0)
    estimatedDeliveryDate: date | None = None
    deliveryStatus: DeliveryStatus


class MomentCombinationSnapshot(BaseModel):
    combinationId: str
    resultLabel: str
    selectedProducts: list[MomentItemSnapshot] = Field(default_factory=list)
    totalPriceAtSelection: Decimal
    scoreSnapshot: dict = Field(default_factory=dict)
    explanationSnapshot: str
    deliveryEstimateSnapshot: dict = Field(default_factory=dict)


class MomentBase(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    occasion: str
    requiredDate: date
    budget: Decimal
    preferredColours: list[str] = Field(default_factory=list)
    requiredColours: list[str] = Field(default_factory=list)
    avoidedColours: list[str] = Field(default_factory=list)
    accessoryCategories: list[str] = Field(default_factory=list)
    size: str
    styleKeywords: list[str] = Field(default_factory=list)
    deliveryAddressSnapshot: AddressPublic
    selectedCombination: MomentCombinationSnapshot
    productIds: list[str] = Field(default_factory=list)
    selectedSkus: list[str] = Field(default_factory=list)
    themeSnapshot: dict = Field(default_factory=dict)
    status: str = Field(default="active", pattern="^(active|paused)$")
    pausedAt: datetime | None = None
    reactivatedAt: datetime | None = None


class MomentPublic(MomentBase):
    id: str
    userId: str
    createdAt: datetime
    updatedAt: datetime


class MomentListEnvelope(BaseModel):
    moments: list[MomentPublic] = Field(default_factory=list)


class MomentEnvelope(BaseModel):
    moment: MomentPublic
    nameSuggestions: list[str] = Field(default_factory=list)


class MomentCreateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=120)
    requestNameSuggestions: bool = True
    selectedCombinationId: str = Field(min_length=4, max_length=120)
    selectedCombination: RecommendationCombination | None = None
    preferences: RecommendationGenerateRequest


class MomentUpdateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=120)


class MomentRecreateEnvelope(BaseModel):
    recommendation: dict
    warnings: list[str] = Field(default_factory=list)


class MomentStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(active|paused)$")


class MomentRemixContextItem(BaseModel):
    slotId: str
    sourceProductId: str
    role: str
    category: str
    currentColour: str
    availableColours: list[str] = Field(default_factory=list)
    required: bool = False
    image: dict | None = None
    productName: str | None = None
    brand: str | None = None
    size: str | None = None
    savedPrice: Decimal | None = None
    currentPrice: Decimal | None = None
    originalPrice: Decimal | None = None
    estimatedDeliveryDate: date | None = None
    deliveryStatus: DeliveryStatus | None = None
    stockState: str | None = None


class MomentRemixEnvelope(BaseModel):
    moment: MomentPublic
    remixItems: list[MomentRemixContextItem] = Field(default_factory=list)
    draftSummary: dict = Field(default_factory=dict)


class MomentRemixAlternative(BaseModel):
    productId: str
    selectedSku: str
    productName: str
    brand: str
    category: str
    role: str
    colour: str
    size: str
    discountedPrice: Decimal
    originalPrice: Decimal
    averageRating: float = 0
    image: dict | None = None
    estimatedDeliveryDate: date | None = None
    deliveryStatus: DeliveryStatus
    deltaFromCurrent: Decimal


class MomentRemixAlternativesEnvelope(BaseModel):
    slotId: str
    categoryScope: str
    alternatives: list[MomentRemixAlternative] = Field(default_factory=list)


class MomentRemixDraftItemUpdate(BaseModel):
    slotId: str
    action: str = Field(pattern="^(keep|remove|replace)$")
    replacementProductId: str | None = None
    replacementSku: str | None = None


class MomentRemixSaveRequest(BaseModel):
    confirmSave: bool = False
    itemUpdates: list[MomentRemixDraftItemUpdate] = Field(default_factory=list)
