from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import cloudinary
import cloudinary.api
import cloudinary.search
import cloudinary.uploader
from cloudinary.utils import cloudinary_url
from dotenv import load_dotenv
from pymongo import AsyncMongoClient

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVER_DIR = ROOT_DIR / "server"
SEED_PRODUCTS_PATH = ROOT_DIR / "seed" / "products.json"
SEED_OCCASIONS_PATH = ROOT_DIR / "seed" / "occasions.json"
MANIFEST_PATH = ROOT_DIR / "backend" / "data" / "cloudinary-image-manifest.json"
IMAGE_DIR = ROOT_DIR / "backend" / "seed-images" / "products"
BACKUP_DIR = ROOT_DIR / "backend" / "data" / "backups"

sys.path.insert(0, str(SERVER_DIR))
load_dotenv(SERVER_DIR / ".env")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        json.dump(payload, temp, indent=2)
        temp.write("\n")
        temp_path = Path(temp.name)
    temp_path.replace(path)


def backup_file(path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = BACKUP_DIR / f"{path.stem}-{stamp}{path.suffix}"
    shutil.copy2(path, backup_path)
    return backup_path


def configure_cloudinary() -> None:
    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME", "")
    api_key = os.getenv("CLOUDINARY_API_KEY", "")
    api_secret = os.getenv("CLOUDINARY_API_SECRET", "")
    if cloud_name == "demo":
        raise RuntimeError("Refusing to upload to Cloudinary demo cloud.")
    if not cloud_name or not api_key or not api_secret:
        raise RuntimeError("Cloudinary environment variables are incomplete.")
    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )


def upload_image(file_path: Path, public_id: str) -> str:
    result = cloudinary.uploader.upload(
        str(file_path),
        public_id=public_id,
        overwrite=True,
        resource_type="image",
    )
    return result["secure_url"]


def delivery_url(public_id: str) -> str:
    url, _ = cloudinary_url(
        public_id,
        secure=True,
        fetch_format="auto",
        quality="auto",
    )
    return url


def optimized_urls(public_id: str) -> dict:
    thumbnail, _ = cloudinary_url(
        public_id, secure=True, fetch_format="auto", quality="auto", width=240, height=320, crop="fill"
    )
    card, _ = cloudinary_url(
        public_id, secure=True, fetch_format="auto", quality="auto", width=720, height=960, crop="fill"
    )
    hero, _ = cloudinary_url(
        public_id, secure=True, fetch_format="auto", quality="auto", width=1400, height=900, crop="fill"
    )
    detail, _ = cloudinary_url(
        public_id, secure=True, fetch_format="auto", quality="auto", width=1000, height=1400, crop="limit"
    )
    return {"thumbnail": thumbnail, "card": card, "hero": hero, "detail": detail}


def product_image_prefix(entry: dict) -> str | None:
    product_id = entry.get("productId", "")
    if not product_id.startswith("prod-"):
        return None
    expected = Path(entry.get("expectedFilename", "")).stem
    if expected.startswith(f"{product_id}-main"):
        return f"{product_id}-main"
    return f"{product_id}-main"


def find_existing_product_asset(entry: dict) -> dict | None:
    prefix = product_image_prefix(entry)
    if not prefix:
        return None
    result = (
        cloudinary.Search()
        .expression(f'asset_folder="myntra-moments/products" AND filename:{prefix}*')
        .sort_by("created_at", "desc")
        .max_results(10)
        .execute()
    )
    resources = result.get("resources", [])
    if not resources:
        return None
    exact_prefix_matches = [
        resource
        for resource in resources
        if (resource.get("filename") or resource.get("public_id") or "").startswith(prefix)
    ]
    return exact_prefix_matches[0] if exact_prefix_matches else resources[0]


def apply_asset_to_manifest_entry(entry: dict, resource: dict) -> None:
    entry["publicId"] = resource["public_id"]
    entry["cloudinaryUrl"] = resource["secure_url"]
    entry["status"] = "ready"
    entry["width"] = resource.get("width")
    entry["height"] = resource.get("height")
    entry["format"] = resource.get("format")
    entry["optimizedUrls"] = optimized_urls(resource["public_id"])


def report_unmatched_files(manifest: list[dict]) -> list[str]:
    expected = {entry["expectedFilename"] for entry in manifest}
    files = {
        path.name
        for path in IMAGE_DIR.iterdir()
        if path.is_file() and path.name != ".gitkeep"
    }
    return sorted(files - expected)


def update_seed_payloads(manifest: list[dict]) -> tuple[list[dict], list[dict]]:
    products = load_json(SEED_PRODUCTS_PATH)
    occasions = load_json(SEED_OCCASIONS_PATH)
    manifest_by_product = {entry["productId"]: entry for entry in manifest}

    for product in products:
        entry = manifest_by_product.get(product["id"])
        if not entry or not entry.get("cloudinaryUrl"):
            continue
        image = product.setdefault("images", [{}])[0]
        image["url"] = entry["cloudinaryUrl"]
        image["publicId"] = entry["publicId"]
        image["imageStatus"] = "ready"
        image["width"] = entry.get("width") or image.get("width")
        image["height"] = entry.get("height") or image.get("height")
        image["format"] = entry.get("format") or image.get("format")
        if entry.get("optimizedUrls"):
            image["optimizedUrls"] = entry["optimizedUrls"]
            image["thumbnailUrl"] = entry["optimizedUrls"]["thumbnail"]
            image["cardUrl"] = entry["optimizedUrls"]["card"]
            image["detailUrl"] = entry["optimizedUrls"]["detail"]

    hero = manifest_by_product.get("occasion-wedding")
    if hero and hero.get("cloudinaryUrl"):
        for occasion in occasions:
            if occasion.get("id") == "occasion-wedding":
                occasion["heroImage"]["url"] = hero["cloudinaryUrl"]
                occasion["heroImage"]["imageStatus"] = "ready"
                occasion["heroImage"]["publicId"] = hero["publicId"]
    return products, occasions


async def sync_mongodb(products: list[dict], occasions: list[dict]) -> None:
    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
    database_name = os.getenv("MONGODB_DB_NAME", "myntra_moments")
    if not mongo_uri:
        raise RuntimeError("MONGODB_URI is required for --sync-mongodb.")
    client = AsyncMongoClient(mongo_uri)
    try:
        database = client[database_name]
        product_matches = 0
        occasion_matches = 0
        for product in products:
            result = await database.products.update_one(
                {"$or": [{"_id": product["id"]}, {"id": product["id"]}]},
                {"$set": {"images": product.get("images", [])}},
                upsert=False,
            )
            product_matches += result.matched_count
        for occasion in occasions:
            result = await database.occasions.update_one(
                {
                    "$or": [
                        {"_id": occasion["id"]},
                        {"id": occasion["id"]},
                        {"slug": occasion["slug"]},
                    ]
                },
                {"$set": {"heroImage": occasion.get("heroImage")}},
                upsert=False,
            )
            occasion_matches += result.matched_count
        print(f"mongodb image sync matched products={product_matches} occasions={occasion_matches}")
    finally:
        await client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync seed images to Cloudinary.")
    parser.add_argument("--dry-run", action="store_true", help="Report intended uploads only.")
    parser.add_argument(
        "--link-existing",
        action="store_true",
        help="Use existing Cloudinary assets at manifest public IDs without uploading local files.",
    )
    parser.add_argument(
        "--sync-mongodb",
        action="store_true",
        help="Update MongoDB image fields after JSON changes.",
    )
    args = parser.parse_args()

    manifest = load_json(MANIFEST_PATH)
    missing: list[str] = []
    uploaded = skipped = 0

    if not args.dry_run or args.link_existing:
        configure_cloudinary()

    for entry in manifest:
        file_path = IMAGE_DIR / entry["expectedFilename"]
        if not file_path.exists():
            if args.link_existing:
                resource = find_existing_product_asset(entry)
                if resource:
                    apply_asset_to_manifest_entry(entry, resource)
                    skipped += 1
                    continue
                entry["cloudinaryUrl"] = delivery_url(entry["publicId"])
                entry["status"] = "ready"
                skipped += 1
                continue
            missing.append(entry["expectedFilename"])
            entry["status"] = "missing"
            continue
        if args.dry_run:
            print(f"dry-run upload {file_path.name} -> {entry['publicId']}")
            skipped += 1
            continue
        secure_url = upload_image(file_path, entry["publicId"])
        entry["cloudinaryUrl"] = secure_url
        entry["status"] = "ready"
        uploaded += 1

    unmatched = report_unmatched_files(manifest)
    products, occasions = update_seed_payloads(manifest)

    if not args.dry_run:
        backup_file(MANIFEST_PATH)
        backup_file(SEED_PRODUCTS_PATH)
        backup_file(SEED_OCCASIONS_PATH)
        atomic_write_json(MANIFEST_PATH, manifest)
        atomic_write_json(SEED_PRODUCTS_PATH, products)
        atomic_write_json(SEED_OCCASIONS_PATH, occasions)
        if args.sync_mongodb:
            asyncio.run(sync_mongodb(products, occasions))

    print("Cloudinary image sync complete")
    print(
        f"uploaded={uploaded} skipped={skipped} "
        f"missing={len(missing)} unmatched={len(unmatched)}"
    )
    if missing:
        print("missing images:")
        for filename in missing:
            print(f"- {filename}")
    if unmatched:
        print("unmatched local files:")
        for filename in unmatched:
            print(f"- {filename}")


if __name__ == "__main__":
    main()
