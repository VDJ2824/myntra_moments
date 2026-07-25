from __future__ import annotations

import asyncio
import json
from collections import Counter
from pathlib import Path
from typing import Any

from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.schemas.catalogue_values import (
    ACCESSORY_CATEGORY_SLUGS,
    CATEGORY_SLUGS,
    COLOUR_FAMILIES,
    OCCASION_SLUGS,
    SIZE_VALUES,
    canonical_category,
    canonical_colour_family,
    canonical_occasion,
)

ROOT_DIR = Path(__file__).resolve().parents[3]
SEED_DIR = ROOT_DIR / "seed"


def _load_seed_payload(name: str) -> list[dict[str, Any]]:
    path = SEED_DIR / name
    return json.loads(path.read_text(encoding="utf-8"))


async def _load_mongo_payloads() -> tuple[str, dict[str, list[dict[str, Any]]]]:
    settings = get_settings()
    client = AsyncMongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=2500)
    try:
        database = client[settings.mongodb_db_name]
        await client.admin.command("ping")
        payloads = {
            "products": [item async for item in database.products.find({})],
            "inventory": [item async for item in database.inventory.find({})],
            "occasions": [item async for item in database.occasions.find({})],
            "delivery_rules": [item async for item in database.delivery_rules.find({})],
        }
        return f"mongodb:{settings.mongodb_db_name}", payloads
    finally:
        await client.close()


def _load_seed_payloads() -> tuple[str, dict[str, list[dict[str, Any]]]]:
    return (
        "seed-files",
        {
            "products": _load_seed_payload("products.json"),
            "inventory": _load_seed_payload("inventory.json"),
            "occasions": _load_seed_payload("occasions.json"),
            "delivery_rules": _load_seed_payload("delivery-rules.json"),
        },
    )


def _audit(payloads: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    products = payloads["products"]
    inventory = payloads["inventory"]
    occasions = payloads["occasions"]
    sku_values = [
        variant.get("sku")
        for product in products
        for variant in product.get("variants", [])
        if variant.get("sku")
    ]
    inventory_skus = [record.get("sku") for record in inventory if record.get("sku")]
    occasion_values = [
        canonical_occasion(occasion)
        for product in products
        for occasion in product.get("occasions", [])
    ]
    category_values = [canonical_category(product.get("category")) for product in products]
    colour_families = [
        canonical_colour_family(variant.get("colourFamily"))
        for product in products
        for variant in product.get("variants", [])
    ]
    clothing_size_values = [
        variant.get("size")
        for product in products
        for variant in product.get("variants", [])
        if canonical_category(product.get("category")) not in ACCESSORY_CATEGORY_SLUGS
    ]
    all_size_values = [
        variant.get("size") for product in products for variant in product.get("variants", [])
    ]
    known_skus = set(sku_values)
    active_products = [product for product in products if product.get("isActive", True)]

    return {
        "counts": {
            "products": len(products),
            "activeProducts": len(active_products),
            "productImages": sum(len(product.get("images", [])) for product in products),
            "variants": len(sku_values),
            "inventoryRecords": len(inventory),
            "occasions": len(occasions),
            "deliveryRules": len(payloads["delivery_rules"]),
        },
        "productsByOccasion": dict(sorted(Counter(occasion_values).items())),
        "productsByCategory": dict(sorted(Counter(category_values).items())),
        "variantsBySize": dict(sorted(Counter(all_size_values).items())),
        "variantsByColourFamily": dict(sorted(Counter(colour_families).items())),
        "issues": {
            "duplicateProductSlugs": [
                slug
                for slug, count in Counter(product.get("slug") for product in products).items()
                if slug and count > 1
            ],
            "duplicateSkus": [sku for sku, count in Counter(sku_values).items() if count > 1],
            "orphanInventorySkus": sorted(set(inventory_skus) - known_skus),
            "productsWithoutImages": [
                product.get("id") for product in products if not product.get("images")
            ],
            "productsWithoutOccasions": [
                product.get("id") for product in products if not product.get("occasions")
            ],
            "invalidOccasions": sorted(set(occasion_values) - OCCASION_SLUGS),
            "invalidCategories": sorted(set(category_values) - CATEGORY_SLUGS),
            "invalidColourFamilies": sorted(set(colour_families) - COLOUR_FAMILIES),
            "invalidClothingSizes": sorted(set(clothing_size_values) - SIZE_VALUES),
            "occasionSlugsWithoutProducts": sorted(
                {canonical_occasion(occasion.get("slug")) for occasion in occasions}
                - set(occasion_values)
            ),
            "inventorySkusWithoutPositiveStock": sorted(
                sku
                for sku in known_skus
                if not any(
                    record.get("sku") == sku and record.get("quantity", 0) > 0
                    for record in inventory
                )
            ),
        },
    }


async def main() -> None:
    try:
        source, payloads = await _load_mongo_payloads()
    except Exception as exc:
        source, payloads = _load_seed_payloads()
        print(f"MongoDB audit unavailable ({exc.__class__.__name__}); auditing seed files.")

    print(json.dumps({"source": source, **_audit(payloads)}, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())
