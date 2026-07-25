from __future__ import annotations

import argparse
import asyncio

from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.schemas.catalogue_values import (
    DEFAULT_OUTFIT_TEMPLATES,
    canonical_category,
    canonical_colour_family,
    canonical_occasion,
)


def _repair_product(product: dict) -> dict:
    repaired = {
        "category": canonical_category(product.get("category")),
        "subcategory": canonical_category(product.get("subcategory")),
        "occasions": [canonical_occasion(occasion) for occasion in product.get("occasions", [])],
        "variants": [
            {
                **variant,
                "sku": variant.get("sku", "").strip().upper(),
                "colourFamily": canonical_colour_family(variant.get("colourFamily")),
            }
            for variant in product.get("variants", [])
        ],
    }
    return {key: value for key, value in repaired.items() if value}


def _repair_occasion(occasion: dict) -> dict:
    slug = canonical_occasion(occasion.get("slug") or occasion.get("name"))
    repaired = {
        "slug": slug,
        "supportedCategories": [
            canonical_category(category) for category in occasion.get("supportedCategories", [])
        ],
        "suggestedAccessoryTypes": [
            canonical_category(category) for category in occasion.get("suggestedAccessoryTypes", [])
        ],
    }
    if not occasion.get("outfitTemplates"):
        repaired["outfitTemplates"] = DEFAULT_OUTFIT_TEMPLATES.get(slug, [])
    return repaired


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalize Myntra Moments catalogue values to canonical slugs."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write repaired values. Without this flag the script is a dry run.",
    )
    args = parser.parse_args()

    settings = get_settings()
    client = AsyncMongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    try:
        database = client[settings.mongodb_db_name]
        await client.admin.command("ping")

        product_updates = 0
        async for product in database.products.find({}):
            repaired = _repair_product(product)
            if args.apply:
                await database.products.update_one({"_id": product["_id"]}, {"$set": repaired})
            product_updates += 1

        occasion_updates = 0
        async for occasion in database.occasions.find({}):
            repaired = _repair_occasion(occasion)
            if args.apply:
                await database.occasions.update_one({"_id": occasion["_id"]}, {"$set": repaired})
            occasion_updates += 1

        mode = "applied" if args.apply else "dry-run"
        print(f"Catalogue repair {mode}: products={product_updates}, occasions={occasion_updates}")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
