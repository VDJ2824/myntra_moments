from pydantic import BaseModel, Field

from app.schemas.image import CloudinaryImageMetadata


class OccasionHeroImages(BaseModel):
    Women: CloudinaryImageMetadata | None = None
    Men: CloudinaryImageMetadata | None = None


class OutfitTemplate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    requiredGroups: list[list[str]] = Field(default_factory=list)
    optionalGroups: list[list[str]] = Field(default_factory=list)
    defaultAccessorySuggestions: list[str] = Field(default_factory=list)
    neutralColours: list[str] = Field(default_factory=list)
    styleKeywords: list[str] = Field(default_factory=list)


class OccasionBase(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    slug: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=10, max_length=400)
    gradientStart: str = Field(min_length=4, max_length=20)
    gradientEnd: str = Field(min_length=4, max_length=20)
    accentColour: str = Field(min_length=4, max_length=20)
    heroImage: str | CloudinaryImageMetadata
    heroImages: OccasionHeroImages | None = None
    supportedCategories: list[str] = Field(default_factory=list)
    suggestedAccessoryTypes: list[str] = Field(default_factory=list)
    styleKeywords: list[str] = Field(default_factory=list)
    outfitTemplates: list[OutfitTemplate] = Field(default_factory=list)
    formalityLevel: str = Field(min_length=2, max_length=40)
    isActive: bool = True


class OccasionCreate(OccasionBase):
    pass


class OccasionPublic(OccasionBase):
    id: str


class OccasionListEnvelope(BaseModel):
    occasions: list[OccasionPublic]
