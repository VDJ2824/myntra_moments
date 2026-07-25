from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.recommendation import RecommendationGenerateRequest

ModificationActionType = Literal[
    "keep_product",
    "remove_category",
    "replace_category",
    "add_accessory",
    "remove_accessory",
    "prefer_colours",
    "avoid_colours",
    "change_style",
    "reduce_budget",
    "prioritize_delivery",
    "increase_formality",
    "decrease_formality",
]


class AssistantBasePreferences(RecommendationGenerateRequest):
    requiredDate: date


class AssistantSelectionItem(BaseModel):
    productId: str
    productName: str
    category: str
    subcategory: str
    selectedSku: str
    colour: str
    size: str


class RecommendationModificationAction(BaseModel):
    action: ModificationActionType
    targetCategory: str | None = Field(default=None, max_length=80)
    targetProductName: str | None = Field(default=None, max_length=160)
    colourPreferences: list[str] = Field(default_factory=list)
    styleKeywords: list[str] = Field(default_factory=list)
    budgetDelta: int | None = None


class RecommendationModificationRequest(BaseModel):
    userMessage: str = Field(min_length=4, max_length=600)
    basePreferences: AssistantBasePreferences
    currentSelection: list[AssistantSelectionItem] = Field(default_factory=list)
    selectedCombinationId: str | None = Field(default=None, min_length=4, max_length=120)


class RecommendationModificationEnvelope(BaseModel):
    provider: str
    usedFallback: bool = False
    actions: list[RecommendationModificationAction] = Field(default_factory=list)
    changeSummary: list[str] = Field(default_factory=list)
    recommendation: dict
