import re
from io import BytesIO

import cloudinary.uploader
from cloudinary.utils import cloudinary_url
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings
from app.schemas.image import CloudinaryImageMetadata, ImageOptimizedUrls

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/avif"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
settings = get_settings()


class ImageService:
    @staticmethod
    def _safe_public_id(filename: str) -> str:
        stem = filename.rsplit(".", 1)[0]
        slug = re.sub(r"[^a-zA-Z0-9-]+", "-", stem).strip("-").lower()
        return slug or "asset"

    @staticmethod
    def _build_optimized_urls(public_id: str) -> ImageOptimizedUrls:
        base_options = {
            "secure": True,
            "crop": "fill",
            "gravity": "auto",
            "fetch_format": "auto",
            "quality": "auto",
        }
        thumbnail, _ = cloudinary_url(public_id, width=320, height=400, **base_options)
        card, _ = cloudinary_url(public_id, width=640, height=800, **base_options)
        detail, _ = cloudinary_url(public_id, width=1000, height=1250, **base_options)
        hero, _ = cloudinary_url(public_id, width=1600, height=900, **base_options)
        return ImageOptimizedUrls(thumbnail=thumbnail, card=card, hero=hero, detail=detail)

    @staticmethod
    async def _read_file(file: UploadFile) -> bytes:
        content = await file.read()
        await file.seek(0)
        return content

    def _ensure_configured(self) -> None:
        if not (
            settings.cloudinary_cloud_name
            and settings.cloudinary_api_key
            and settings.cloudinary_api_secret
        ):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Cloudinary is not configured.",
            )

    async def upload_image(
        self,
        file: UploadFile,
        *,
        folder: str,
        alt: str,
        public_id: str | None = None,
        existing_public_id: str | None = None,
        is_primary: bool = False,
    ) -> dict:
        if file.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid image MIME type."
            )

        content = await self._read_file(file)
        if len(content) > MAX_IMAGE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Image file is too large.",
            )

        self._ensure_configured()
        safe_public_id = self._safe_public_id(public_id or file.filename or "upload")
        upload_result = cloudinary.uploader.upload(
            BytesIO(content),
            folder=folder,
            public_id=safe_public_id,
            overwrite=True,
            resource_type="image",
        )

        image = CloudinaryImageMetadata(
            url=upload_result["secure_url"],
            publicId=upload_result["public_id"],
            alt=alt,
            isPrimary=is_primary,
            width=upload_result["width"],
            height=upload_result["height"],
            format=upload_result["format"],
            optimizedUrls=self._build_optimized_urls(upload_result["public_id"]),
        ).model_dump(mode="json")
        image["thumbnailUrl"] = image["optimizedUrls"]["thumbnail"]
        image["cardUrl"] = image["optimizedUrls"]["card"]
        image["detailUrl"] = image["optimizedUrls"]["detail"]

        if existing_public_id and existing_public_id != upload_result["public_id"]:
            cloudinary.uploader.destroy(existing_public_id, resource_type="image")

        return image

    def delete_image(self, public_id: str | None) -> None:
        if not public_id:
            return
        if not (
            settings.cloudinary_cloud_name
            and settings.cloudinary_api_key
            and settings.cloudinary_api_secret
        ):
            return
        cloudinary.uploader.destroy(public_id, resource_type="image")
