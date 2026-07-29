from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator

from app.ai.schemas import (
    SUPPORTED_ACCESSORIES,
    SUPPORTED_COLOUR_FAMILIES,
    SUPPORTED_COLOURS,
    SUPPORTED_SIZES,
)
from app.core.dates import current_ist_date
from app.schemas.catalogue_values import (
    NO_PREFERENCE_TOKENS,
    canonical_accessory,
    canonical_colour_family,
    canonical_occasion,
)
from app.schemas.product import ProductImage


class DeliveryStatus(str, Enum):
    ARRIVES_ON_TIME = "ARRIVES_ON_TIME"
    DELIVERY_RISK = "DELIVERY_RISK"
    CANNOT_ARRIVE_ON_TIME = "CANNOT_ARRIVE_ON_TIME"
    DELIVERY_UNKNOWN = "DELIVERY_UNKNOWN"


class RecommendationGenerateRequest(BaseModel):
    occasionId: str | None = Field(default=None, min_length=2, max_length=120)
    occasionSlug: str | None = Field(default=None, min_length=2, max_length=120)
    occasion: str | None = Field(default=None, min_length=2, max_length=80)
    requiredDate: date
    maximumBudget: Decimal | None = Field(default=None, gt=0, le=Decimal("250000"))
    budget: Decimal | None = Field(default=None, gt=0, le=Decimal("250000"))
    preferredColours: list[str] = Field(default_factory=list)
    requiredColours: list[str] = Field(default_factory=list)
    avoidedColours: list[str] = Field(default_factory=list)
    accessoryCategories: list[str] = Field(default_factory=list)
    size: str
    deliveryAddressId: str = Field(min_length=2, max_length=120)
    styleKeywords: list[str] = Field(default_factory=list)
    colourFamilies: list[str] = Field(default_factory=list)
    title: str | None = Field(default=None, max_length=120)
    styleDescription: str | None = Field(default=None, max_length=500)
    requestedCount: int = Field(default=4, ge=1, le=4)
    remix: "RecommendationRemixRequest | None" = None

    @staticmethod
    def _normalize_optional_tokens(values: list[str]) -> list[str]:
        normalized: list[str] = []
        for value in values:
            if value is None:
                continue
            trimmed = str(value).strip()
            if not trimmed:
                continue
            lowered = trimmed.lower().replace("_", " ").replace("-", " ").strip()
            if lowered in NO_PREFERENCE_TOKENS:
                continue
            normalized.append(trimmed)
        return normalized

    @field_validator("size")
    @classmethod
    def validate_size(cls, value: str) -> str:
        if value not in SUPPORTED_SIZES:
            raise ValueError("Unsupported size.")
        return value

    @field_validator("preferredColours", "requiredColours", "avoidedColours")
    @classmethod
    def validate_colours(cls, value: list[str]) -> list[str]:
        normalized_values = cls._normalize_optional_tokens(value)
        colour_map = {item.lower(): item for item in SUPPORTED_COLOURS}
        normalized: list[str] = []
        invalid: list[str] = []
        for item in normalized_values:
            canonical = colour_map.get(item.lower())
            if not canonical:
                invalid.append(item)
                continue
            normalized.append(canonical)
        if invalid:
            raise ValueError(f"Unsupported colours: {', '.join(invalid)}")
        return normalized

    @field_validator("accessoryCategories")
    @classmethod
    def validate_accessories(cls, value: list[str]) -> list[str]:
        normalized = [canonical_accessory(item) for item in cls._normalize_optional_tokens(value)]
        supported = {canonical_accessory(item) for item in SUPPORTED_ACCESSORIES}
        invalid = [item for item in normalized if item not in supported]
        if invalid:
            raise ValueError(f"Unsupported accessories: {', '.join(invalid)}")
        return normalized

    @field_validator("colourFamilies")
    @classmethod
    def validate_colour_families(cls, value: list[str]) -> list[str]:
        normalized = [
            canonical_colour_family(item) for item in cls._normalize_optional_tokens(value)
        ]
        supported = {canonical_colour_family(item) for item in SUPPORTED_COLOUR_FAMILIES}
        invalid = [item for item in normalized if item not in supported]
        if invalid:
            raise ValueError(f"Unsupported colour families: {', '.join(invalid)}")
        return normalized

    @field_validator("styleKeywords")
    @classmethod
    def normalize_style_keywords(cls, value: list[str]) -> list[str]:
        return cls._normalize_optional_tokens(value)

    @field_validator("occasionId", "occasionSlug", "occasion", mode="after")
    @classmethod
    def normalize_occasion_values(cls, value: str | None) -> str | None:
        return canonical_occasion(value) if value else value

    @model_validator(mode="after")
    def validate_date(self):
        if self.requiredDate < current_ist_date():
            raise ValueError("Required date cannot be in the past.")
        if not any([self.occasionId, self.occasionSlug, self.occasion]):
            raise ValueError("Select a valid occasion.")
        if self.maximumBudget is None and self.budget is None:
            raise ValueError("Provide a maximum budget.")
        return self

    @property
    def resolved_budget(self) -> Decimal:
        return self.maximumBudget if self.maximumBudget is not None else self.budget  # type: ignore[return-value]


class RecommendationSelectedItem(BaseModel):
    productId: str
    productName: str
    slug: str
    brand: str
    category: str
    subcategory: str
    gender: str = ""
    selectedSku: str
    size: str
    colour: str
    image: ProductImage | None = None
    discountedPrice: Decimal
    originalPrice: Decimal
    averageRating: float = Field(ge=0, le=5)
    ratingCount: int = Field(ge=0)
    sourceCity: str | None = None
    dispatchHours: int | None = Field(default=None, ge=0)
    estimatedDeliveryDate: date | None = None
    deliveryStatus: DeliveryStatus


class RecommendationScoreBreakdown(BaseModel):
    occasion: float = Field(ge=0, le=100)
    colour: float = Field(ge=0, le=100)
    accessories: float = Field(ge=0, le=100)
    delivery: float = Field(ge=0, le=100)
    ratings: float = Field(ge=0, le=100)
    budget: float = Field(ge=0, le=100)
    style: float | None = Field(default=None, ge=0, le=100)
    occasionMatch: float = Field(ge=0, le=100)
    colourMatch: float = Field(ge=0, le=100)
    rating: float = Field(ge=0, le=100)
    deliverySuitability: float = Field(ge=0, le=100)
    budgetUtilisation: float = Field(ge=0, le=100)
    accessoryCompleteness: float = Field(ge=0, le=100)
    aiCompatibility: float = Field(default=0, ge=0, le=100)


class RecommendationCombination(BaseModel):
    combinationId: str
    resultLabel: str
    selectedProducts: list[RecommendationSelectedItem] = Field(default_factory=list)
    originalTotal: Decimal
    finalTotal: Decimal
    amountRemaining: Decimal
    deterministicScore: float = Field(ge=0, le=100)
    aiCompatibilityScore: float | None = Field(default=None, ge=0, le=100)
    finalScore: float = Field(ge=0, le=100)
    scoringMode: str = "rules_based"
    scoreBreakdown: RecommendationScoreBreakdown
    matchReasons: list[str] = Field(default_factory=list)
    badges: list[str] = Field(default_factory=list)
    matchExplanation: str
    stylingTip: str | None = None
    overallEstimatedArrival: date | None = None
    deliveryStatus: DeliveryStatus
    warnings: list[str] = Field(default_factory=list)
    missingAccessoryCategories: list[str] = Field(default_factory=list)
    usedAiScoring: bool = False
    relaxationPass: int = Field(default=1, ge=1, le=5)
    relaxationLabel: str = "Exact preference match"


class RecommendationWeights(BaseModel):
    occasionMatch: int
    colourMatch: int
    rating: int
    deliverySuitability: int
    budgetUtilisation: int
    accessoryCompleteness: int
    aiCompatibility: int


class RecommendationSuggestion(BaseModel):
    type: str
    message: str
    action: str | None = None
    label: str | None = None
    value: str | int | None = None
    evidence: str | None = None


class RecommendationStyleBrief(BaseModel):
    provider: str
    usedFallback: bool = False
    headline: str
    aesthetic: str
    paletteNote: str
    styleKeywords: list[str] = Field(default_factory=list)
    materialKeywords: list[str] = Field(default_factory=list)
    searchTags: list[str] = Field(default_factory=list)
    accessoryPriorities: list[str] = Field(default_factory=list)
    heroCategories: list[str] = Field(default_factory=list)
    avoidNotes: list[str] = Field(default_factory=list)


class RecommendationRemixItemEdit(BaseModel):
    sourceProductId: str = Field(min_length=2, max_length=120)
    role: str = Field(min_length=2, max_length=120)
    action: str = Field(pattern="^(keep|swap)$")
    preferredColours: list[str] = Field(default_factory=list)

    @field_validator("preferredColours")
    @classmethod
    def validate_remix_colours(cls, value: list[str]) -> list[str]:
        return RecommendationGenerateRequest.validate_colours(value)


class RecommendationRemixRequest(BaseModel):
    sourceMomentId: str = Field(min_length=2, max_length=120)
    sourceCombinationId: str = Field(min_length=2, max_length=120)
    preserveOriginal: bool = True
    itemEdits: list[RecommendationRemixItemEdit] = Field(default_factory=list)


class RecommendationLimitedReason(BaseModel):
    code: str
    message: str
    rejectionCounts: dict[str, int] = Field(default_factory=dict)


class RecommendationResult(BaseModel):
    status: str = "ok"
    reasonCode: str | None = None
    title: str
    summary: str
    theme: dict
    deliveryAddressId: str
    styleBrief: RecommendationStyleBrief | None = None
    combinations: list[RecommendationCombination] = Field(default_factory=list)
    usedFallbackScoring: bool = False
    rankingWeights: RecommendationWeights
    noResultSuggestions: list[RecommendationSuggestion] = Field(default_factory=list)
    stageCounts: dict[str, int] = Field(default_factory=dict)
    requestedCount: int = 4
    candidateCount: int = 0
    validCombinationCount: int = 0
    returnedCount: int = 0
    limitedReason: RecommendationLimitedReason | None = None
    warnings: list[str] = Field(default_factory=list)
    generatedAt: datetime


class RecommendationEnvelope(BaseModel):
    recommendation: RecommendationResult
