from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

SUPPORTED_OCCASIONS = [
    "Interview",
    "Vacation",
    "Wedding",
    "Fest",
    "College Fest",
    "Date Night",
    "Casual",
]
SUPPORTED_ACCESSORIES = [
    "Footwear",
    "Handbag",
    "Jewellery",
    "Watch",
    "Belt",
    "Tie",
    "Laptop Bag",
    "Sunglasses",
    "Scarf",
    "Backpack",
    "Trolley Bag",
    "Mojari",
    "Wedding Loafer",
    "Groom Brooch",
    "Groom Necklace",
]
SUPPORTED_COLOUR_FAMILIES = [
    "Neutrals",
    "Warm",
    "Cool",
    "Pastels",
    "Earthy",
    "Metallic",
    "Brights",
]
SUPPORTED_SIZES = ["XS", "S", "M", "L", "XL", "XXL"]
SUPPORTED_COLOURS = [
    "Black",
    "White",
    "Ivory",
    "Blue",
    "Navy",
    "Coral",
    "Pink",
    "Pastel Pink",
    "Lavender",
    "Purple",
    "Orange",
    "Yellow",
    "Gold",
    "Silver",
    "Green",
    "Olive",
    "Beige",
    "Brown",
    "Red",
    "Maroon",
    "Pastel Blue",
    "Peach",
    "Grey",
]


class AIExtractRequest(BaseModel):
    text: str = Field(min_length=8, max_length=1200)
    timezone: str = Field(default="Asia/Kolkata", min_length=2, max_length=80)


class ExtractedField(BaseModel):
    value: str | float | date | list[str] | None = None
    confidence: float = Field(default=0, ge=0, le=1)
    suggestion: str | None = None
    ambiguous: bool = False


class RawExtractionPayload(BaseModel):
    occasion: str | None = None
    budget: float | None = None
    preferredColours: list[str] = Field(default_factory=list)
    avoidedColours: list[str] = Field(default_factory=list)
    accessories: list[str] = Field(default_factory=list)
    size: str | None = None
    styleKeywords: list[str] = Field(default_factory=list)
    requiredDate: date | None = None
    colourFamilies: list[str] = Field(default_factory=list)
    confidence: dict[str, float] = Field(default_factory=dict)
    ambiguities: list[str] = Field(default_factory=list)
    missingDetails: list[str] = Field(default_factory=list)


class AIExtractResult(BaseModel):
    available: bool = True
    provider: str
    occasion: ExtractedField
    budget: ExtractedField
    preferredColours: ExtractedField
    avoidedColours: ExtractedField
    accessories: ExtractedField
    size: ExtractedField
    styleKeywords: ExtractedField
    requiredDate: ExtractedField
    colourFamilies: ExtractedField
    ambiguities: list[str] = Field(default_factory=list)
    missingDetails: list[str] = Field(default_factory=list)


class AIExtractEnvelope(BaseModel):
    extraction: AIExtractResult


class AIAvailabilityEnvelope(BaseModel):
    extraction: AIExtractResult


class AICandidateInput(BaseModel):
    candidateId: str = Field(min_length=4, max_length=120)
    deterministicScore: int = Field(ge=0, le=100)
    occasion: str
    colours: list[str] = Field(default_factory=list)
    styleTags: list[str] = Field(default_factory=list)
    patterns: list[str] = Field(default_factory=list)
    materials: list[str] = Field(default_factory=list)
    formalityLevels: list[str] = Field(default_factory=list)
    accessoryCategories: list[str] = Field(default_factory=list)
    preferredColours: list[str] = Field(default_factory=list)
    requiredColours: list[str] = Field(default_factory=list)
    avoidedColours: list[str] = Field(default_factory=list)
    requestedAccessories: list[str] = Field(default_factory=list)
    styleKeywords: list[str] = Field(default_factory=list)
    budgetRemainingPaise: int = Field(ge=0)


class AICandidateScoreRequest(BaseModel):
    occasion: str
    candidates: list[AICandidateInput] = Field(min_length=1, max_length=12)


class RawCandidateScore(BaseModel):
    candidateId: str
    compatibilityScore: int = Field(ge=0, le=100)
    occasionScore: int = Field(ge=0, le=100)
    colourHarmonyScore: int = Field(ge=0, le=100)
    styleCoherenceScore: int = Field(ge=0, le=100)
    conciseExplanation: str = Field(min_length=4, max_length=240)
    stylingTip: str | None = Field(default=None, max_length=240)


class RawCandidateScorePayload(BaseModel):
    scores: list[RawCandidateScore] = Field(default_factory=list)


class CandidateScoreResult(BaseModel):
    candidateId: str
    compatibilityScore: int
    occasionScore: int
    colourHarmonyScore: int
    styleCoherenceScore: int
    conciseExplanation: str
    stylingTip: str | None = None


class AICandidateScoreEnvelope(BaseModel):
    provider: str
    usedFallback: bool = False
    scores: list[CandidateScoreResult] = Field(default_factory=list)


class AIMomentBriefRequest(BaseModel):
    occasion: str
    requiredDate: date
    budget: float
    preferredColours: list[str] = Field(default_factory=list)
    avoidedColours: list[str] = Field(default_factory=list)
    accessoryCategories: list[str] = Field(default_factory=list)
    styleKeywords: list[str] = Field(default_factory=list)
    colourFamilies: list[str] = Field(default_factory=list)
    size: str
    destinationCity: str | None = None


class AIMomentBrief(BaseModel):
    headline: str = Field(min_length=4, max_length=120)
    aesthetic: str = Field(min_length=8, max_length=280)
    paletteNote: str = Field(min_length=8, max_length=200)
    styleKeywords: list[str] = Field(default_factory=list)
    materialKeywords: list[str] = Field(default_factory=list)
    searchTags: list[str] = Field(default_factory=list)
    accessoryPriorities: list[str] = Field(default_factory=list)
    heroCategories: list[str] = Field(default_factory=list)
    avoidNotes: list[str] = Field(default_factory=list)


AIProviderName = Literal["disabled", "heuristic", "gemini"]
