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
