from pydantic import BaseModel, Field

from app.schemas.image import CloudinaryImageMetadata
from app.schemas.occasion import OccasionPublic
from app.schemas.product import ProductListItem


class HomepageCarouselSlide(BaseModel):
    id: str
    title: str = Field(min_length=3, max_length=120)
    subtitle: str = Field(min_length=10, max_length=220)
    ctaLabel: str = Field(min_length=2, max_length=40)
    ctaHref: str = Field(min_length=1, max_length=180)
    image: CloudinaryImageMetadata
    order: int = Field(ge=0)
    isActive: bool = True


class HomepageCarouselSlideCreate(BaseModel):
    id: str
    title: str = Field(min_length=3, max_length=120)
    subtitle: str = Field(min_length=10, max_length=220)
    ctaLabel: str = Field(min_length=2, max_length=40)
    ctaHref: str = Field(min_length=1, max_length=180)
    image: CloudinaryImageMetadata
    order: int = Field(ge=0)
    isActive: bool = True


class HomepageCarouselEnvelope(BaseModel):
    slides: list[HomepageCarouselSlide]


class HomepageDataEnvelope(BaseModel):
    carousel: list[HomepageCarouselSlide]
    occasions: list[OccasionPublic]
    featuredProducts: list[ProductListItem]
    featuredSavedMoment: dict | None = None
