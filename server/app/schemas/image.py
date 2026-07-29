from pydantic import BaseModel, Field


class ImageOptimizedUrls(BaseModel):
    thumbnail: str
    card: str
    hero: str
    detail: str | None = None


class CloudinaryImageMetadata(BaseModel):
    url: str = ""
    publicId: str = ""
    alt: str = Field(default="")
    isPrimary: bool = False
    width: int | None = Field(default=None, ge=1)
    height: int | None = Field(default=None, ge=1)
    format: str | None = Field(default=None, min_length=2, max_length=20)
    imageStatus: str | None = None
    optimizedUrls: ImageOptimizedUrls | None = None
    thumbnailUrl: str | None = None
    cardUrl: str | None = None
    detailUrl: str | None = None


class ImageUploadResponse(BaseModel):
    image: CloudinaryImageMetadata
