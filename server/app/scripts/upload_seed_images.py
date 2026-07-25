from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from fastapi import UploadFile
from pymongo import AsyncMongoClient
from starlette.datastructures import Headers

from app.core.config import get_settings
from app.services.image_service import ImageService

ROOT_DIR = Path(__file__).resolve().parents[3]
MANIFEST_PATH = ROOT_DIR / "seed" / "image-manifest.json"


def load_manifest(path: Path = MANIFEST_PATH) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("Image manifest must be a list.")
    required = {"productSlug", "file", "view", "isPrimary", "alt"}
    for entry in payload:
        missing = required - set(entry)
        if missing:
            raise ValueError(f"Manifest entry is missing: {', '.join(sorted(missing))}")
        file_path = ROOT_DIR / entry["file"]
        if not file_path.exists():
            raise FileNotFoundError(f"Missing image file: {entry['file']}")
    return payload


def validate_cloudinary_settings() -> None:
    settings = get_settings()
    if settings.cloudinary_cloud_name == "demo":
        raise ValueError("Refusing to upload seed images to Cloudinary demo cloud.")
    if not (
        settings.cloudinary_cloud_name
        and settings.cloudinary_api_key
        and settings.cloudinary_api_secret
    ):
        raise ValueError("Cloudinary settings are incomplete.")


async def upload_seed_images(*, overwrite: bool) -> None:
    validate_cloudinary_settings()
    settings = get_settings()
    manifest = load_manifest()
    client = AsyncMongoClient(settings.mongodb_uri)
    image_service = ImageService()
    uploaded = skipped = failed = 0

    try:
        database = client[settings.mongodb_db_name]
        for entry in manifest:
            product = await database.products.find_one({"slug": entry["productSlug"]})
            if not product:
                print(f"failed missing product: {entry['productSlug']}")
                failed += 1
                continue
            public_id = f"myntra-moments/products/{entry['productSlug']}/{entry['view']}"
            existing = next(
                (
                    image
                    for image in product.get("images", [])
                    if image.get("publicId") == public_id
                ),
                None,
            )
            if existing and not overwrite:
                skipped += 1
                continue

            file_path = ROOT_DIR / entry["file"]
            with file_path.open("rb") as handle:
                upload = UploadFile(
                    filename=file_path.name,
                    file=handle,
                    headers=Headers({"content-type": _mime_type(file_path)}),
                )
                image = await image_service.upload_image(
                    upload,
                    folder=f"myntra-moments/products/{entry['productSlug']}",
                    alt=entry["alt"],
                    public_id=entry["view"],
                    existing_public_id=existing.get("publicId") if existing else None,
                    is_primary=bool(entry["isPrimary"]),
                )
            images = [
                item for item in product.get("images", []) if item.get("publicId") != public_id
            ]
            if image["isPrimary"]:
                images = [{**item, "isPrimary": False} for item in images]
            images.append(image)
            await database.products.update_one(
                {"_id": product["_id"]},
                {"$set": {"images": images}},
            )
            uploaded += 1
    finally:
        await client.close()

    print(f"Seed image upload complete: uploaded={uploaded}, skipped={skipped}, failed={failed}")


def _mime_type(path: Path) -> str:
    suffix = path.suffix.lower()
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".avif": "image/avif",
    }.get(suffix, "application/octet-stream")


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload local seed product images to Cloudinary.")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing matching public IDs.",
    )
    args = parser.parse_args()
    asyncio.run(upload_seed_images(overwrite=args.overwrite))


if __name__ == "__main__":
    main()
