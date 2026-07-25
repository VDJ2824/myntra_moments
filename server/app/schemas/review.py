from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ReviewImage(BaseModel):
    url: str
    publicId: str
    alt: str


class ReviewBase(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: str = Field(min_length=3, max_length=120)
    comment: str = Field(min_length=10, max_length=1000)
    fitFeedback: str = Field(min_length=2, max_length=80)
    qualityFeedback: str = Field(min_length=2, max_length=80)
    colourAccuracy: str = Field(min_length=2, max_length=80)
    images: list[ReviewImage] = Field(default_factory=list)

    @field_validator("images")
    @classmethod
    def limit_images(cls, value: list[ReviewImage]) -> list[ReviewImage]:
        if len(value) > 4:
            raise ValueError("At most four review images are supported.")
        return value


class ReviewCreate(ReviewBase):
    pass


class ReviewUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    title: str | None = Field(default=None, min_length=3, max_length=120)
    comment: str | None = Field(default=None, min_length=10, max_length=1000)
    fitFeedback: str | None = Field(default=None, min_length=2, max_length=80)
    qualityFeedback: str | None = Field(default=None, min_length=2, max_length=80)
    colourAccuracy: str | None = Field(default=None, min_length=2, max_length=80)
    images: list[ReviewImage] | None = None


class ReviewPublic(ReviewBase):
    id: str
    productId: str
    userId: str
    createdAt: datetime
    updatedAt: datetime


class ReviewListEnvelope(BaseModel):
    reviews: list[ReviewPublic]
    meta: dict


class ReviewSummaryPublic(BaseModel):
    overallSentiment: str
    mostCommonPositives: list[str] = Field(default_factory=list)
    mostCommonComplaints: list[str] = Field(default_factory=list)
    fitSummary: str
    qualitySummary: str
    colourAccuracySummary: str
    reviewCount: int = Field(ge=0)
    generatedAt: datetime
    usedFallback: bool = False


class ReviewSummaryEnvelope(BaseModel):
    summary: ReviewSummaryPublic
