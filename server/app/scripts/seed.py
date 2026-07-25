import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field
from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.indexes import ensure_indexes
from app.repositories.delivery_rule_repository import DeliveryRuleRepository
from app.repositories.homepage_repository import HomepageRepository
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.occasion_repository import OccasionRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.review_repository import ReviewRepository
from app.schemas.catalogue_values import (
    DEFAULT_OUTFIT_TEMPLATES,
    canonical_category,
    canonical_colour_family,
    canonical_occasion,
)
from app.schemas.delivery_rule import DeliveryRuleCreate
from app.schemas.homepage import HomepageCarouselSlideCreate
from app.schemas.inventory import SUPPORTED_WAREHOUSE_CITIES, InventoryRecordCreate
from app.schemas.occasion import OccasionCreate
from app.schemas.product import ProductCreate
from app.schemas.review import ReviewCreate

ROOT_DIR = Path(__file__).resolve().parents[3]
SEED_DIR = ROOT_DIR / "seed"
SEED_ALLOW_RESET_ENV = "SEED_ALLOW_RESET"


class SeedUser(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    passwordHash: str
    role: str = "USER"
    preferredSizes: list[str] = Field(default_factory=list)
    preferredColours: list[str] = Field(default_factory=list)
    preferredStyles: list[str] = Field(default_factory=list)
    preferredBrands: list[str] = Field(default_factory=list)
    savedMoments: list[dict] = Field(default_factory=list)
    addresses: list[dict] = Field(default_factory=list)
    defaultAddressId: str | None = None
    createdAt: datetime
    updatedAt: datetime


class SeedReviewReference(BaseModel):
    id: str
    productId: str
    userId: str
    rating: int = Field(ge=1, le=5)
    title: str
    comment: str
    fitFeedback: str
    qualityFeedback: str
    colourAccuracy: str
    images: list[dict] = Field(default_factory=list)
    createdAt: datetime
    updatedAt: datetime


def load_json_file(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_seed_payloads() -> dict:
    return {
        "products": load_json_file(SEED_DIR / "products.json"),
        "inventory": load_json_file(SEED_DIR / "inventory.json"),
        "reviews": load_json_file(SEED_DIR / "reviews.json"),
        "delivery_rules": load_json_file(SEED_DIR / "delivery-rules.json"),
        "occasions": load_json_file(SEED_DIR / "occasions.json"),
        "users": load_json_file(SEED_DIR / "users.json"),
        "homepage_carousel": load_json_file(SEED_DIR / "homepage-carousel.json"),
    }


def validate_seed_payloads(payloads: dict) -> dict:
    products = [ProductCreate(**product) for product in payloads["products"]]
    inventory = [InventoryRecordCreate(**record) for record in payloads["inventory"]]
    reviews = [SeedReviewReference(**review) for review in payloads["reviews"]]
    delivery_rules = [DeliveryRuleCreate(**rule) for rule in payloads["delivery_rules"]]
    occasions = [OccasionCreate(**occasion) for occasion in payloads["occasions"]]
    users = [SeedUser(**user) for user in payloads["users"]]
    homepage_carousel = [
        HomepageCarouselSlideCreate(**slide) for slide in payloads["homepage_carousel"]
    ]

    seen_slugs: set[str] = set()
    seen_skus: set[str] = set()
    product_ids: set[str] = set()
    user_ids = {user.id for user in users}
    variant_skus: set[str] = set()

    for product in products:
        if product.slug in seen_slugs:
            raise ValueError(f"Duplicate product slug detected: {product.slug}")
        seen_slugs.add(product.slug)
        if product.id in product_ids:
            raise ValueError(f"Duplicate product id detected: {product.id}")
        product_ids.add(product.id)
        for variant in product.variants:
            if variant.sku in seen_skus:
                raise ValueError(f"Duplicate SKU detected: {variant.sku}")
            seen_skus.add(variant.sku)
            variant_skus.add(variant.sku)

    for record in inventory:
        if record.sku not in variant_skus:
            raise ValueError(f"Inventory references unknown SKU: {record.sku}")
        if record.city not in SUPPORTED_WAREHOUSE_CITIES:
            raise ValueError(f"Unsupported warehouse city: {record.city}")

    for review in reviews:
        ReviewCreate(
            **review.model_dump(exclude={"id", "productId", "userId", "createdAt", "updatedAt"})
        )
        if review.productId not in product_ids:
            raise ValueError(f"Review references unknown product id: {review.productId}")
        if review.userId not in user_ids:
            raise ValueError(f"Review references unknown user id: {review.userId}")

    for rule in delivery_rules:
        if (
            rule.sourceCity not in SUPPORTED_WAREHOUSE_CITIES
            or rule.destinationCity not in SUPPORTED_WAREHOUSE_CITIES
        ):
            raise ValueError("Delivery rule references unsupported city.")

    return {
        "products": products,
        "inventory": inventory,
        "reviews": reviews,
        "delivery_rules": delivery_rules,
        "occasions": occasions,
        "users": users,
        "homepage_carousel": homepage_carousel,
    }


def normalize_product_document(product: ProductCreate) -> dict:
    document = product.model_dump(mode="python")
    document["category"] = canonical_category(document["category"])
    document["subcategory"] = canonical_category(document["subcategory"])
    document["occasions"] = [
        canonical_occasion(occasion) for occasion in document.get("occasions", [])
    ]
    document["occasionSlugs"] = [
        canonical_occasion(occasion) for occasion in document.get("occasionSlugs", [])
    ]
    document["variants"] = [
        {
            **variant,
            "sku": variant["sku"].strip().upper(),
            "colourFamily": canonical_colour_family(variant.get("colourFamily")),
        }
        for variant in document.get("variants", [])
    ]
    return document


def normalize_occasion_document(occasion: OccasionCreate) -> dict:
    document = occasion.model_dump(mode="python")
    slug = canonical_occasion(document["slug"])
    document["id"] = document.get("id") or f"occasion-{slug}"
    document["slug"] = slug
    document["supportedCategories"] = [
        canonical_category(category) for category in document.get("supportedCategories", [])
    ]
    document["suggestedAccessoryTypes"] = [
        canonical_category(category) for category in document.get("suggestedAccessoryTypes", [])
    ]
    if not document.get("outfitTemplates"):
        document["outfitTemplates"] = DEFAULT_OUTFIT_TEMPLATES.get(slug, [])
    return document


async def prune_catalogue_records_outside_payload(database, payloads: dict) -> None:
    product_ids = {product.id for product in payloads["products"]}
    variant_skus = {variant.sku for product in payloads["products"] for variant in product.variants}
    review_ids = {review.id for review in payloads["reviews"]}
    occasion_ids = {
        f"occasion-{canonical_occasion(occasion.slug)}" for occasion in payloads["occasions"]
    }

    await database.products.delete_many(
        {
            "$or": [
                {"id": {"$regex": "^prod-", "$nin": list(product_ids)}},
                {"_id": {"$regex": "^prod-", "$nin": list(product_ids)}},
            ]
        }
    )
    await database.inventory.delete_many({"sku": {"$nin": list(variant_skus)}})
    await database.reviews.delete_many(
        {"$or": [{"_id": {"$nin": list(review_ids)}}, {"productId": {"$nin": list(product_ids)}}]}
    )
    await database.occasions.delete_many({"_id": {"$nin": list(occasion_ids)}})


async def reset_development_data(database, settings) -> None:
    allow_reset = str(__import__("os").environ.get(SEED_ALLOW_RESET_ENV, "false")).lower() == "true"
    if not allow_reset:
        return
    if settings.is_production:
        raise RuntimeError("Refusing to reset seed data in production.")
    for collection_name in [
        "products",
        "inventory",
        "reviews",
        "delivery_rules",
        "occasions",
        "users",
        "homepage_carousel",
    ]:
        await database[collection_name].delete_many({})


async def upsert_users(database, users: list[SeedUser]) -> int:
    count = 0
    for user in users:
        document = user.model_dump(mode="python")
        document["_id"] = user.id
        await database.users.update_one({"_id": user.id}, {"$set": document}, upsert=True)
        count += 1
    return count


async def upsert_catalogue_data(database, payloads: dict) -> dict[str, int]:
    await prune_catalogue_records_outside_payload(database, payloads)

    product_count = await ProductRepository(database).bulk_upsert(
        [normalize_product_document(product) for product in payloads["products"]]
    )
    inventory_count = await InventoryRepository(database).bulk_upsert(
        [record.model_dump(mode="python") for record in payloads["inventory"]]
    )
    occasion_count = await OccasionRepository(database).bulk_upsert(
        [normalize_occasion_document(occasion) for occasion in payloads["occasions"]]
    )
    delivery_rule_count = await DeliveryRuleRepository(database).bulk_upsert(
        [
            rule.model_dump(mode="python")
            | {"id": f"{rule.sourceCity.lower()}-{rule.destinationCity.lower()}"}
            for rule in payloads["delivery_rules"]
        ]
    )
    homepage_slide_count = await HomepageRepository(database).bulk_upsert(
        [slide.model_dump(mode="python") for slide in payloads["homepage_carousel"]]
    )
    review_repo = ReviewRepository(database)
    review_count = await review_repo.bulk_upsert(
        [review.model_dump(mode="python") for review in payloads["reviews"]]
    )

    product_repo = ProductRepository(database)
    for product in payloads["products"]:
        average_rating, rating_count = await review_repo.calculate_rating_summary(product.id)
        await product_repo.update_rating_summary(product.id, average_rating, rating_count)

    return {
        "products": product_count,
        "inventory_records": inventory_count,
        "occasions": occasion_count,
        "delivery_rules": delivery_rule_count,
        "homepage_slides": homepage_slide_count,
        "reviews": review_count,
    }


async def seed_database(*, catalog_only: bool = False) -> None:
    settings = get_settings()
    payloads = validate_seed_payloads(load_seed_payloads())
    client = AsyncMongoClient(settings.mongodb_uri)
    database = client[settings.mongodb_db_name]

    try:
        if not catalog_only:
            await reset_development_data(database, settings)
        await ensure_indexes(database)
        counts = await upsert_catalogue_data(database, payloads)
        user_count = 0 if catalog_only else await upsert_users(database, payloads["users"])

        print("Seed complete")
        print(f"- users: {user_count}")
        print(f"- products: {counts['products']}")
        print(f"- inventory records: {counts['inventory_records']}")
        print(f"- occasions: {counts['occasions']}")
        print(f"- delivery rules: {counts['delivery_rules']}")
        print(f"- homepage slides: {counts['homepage_slides']}")
        print(f"- reviews: {counts['reviews']}")
    finally:
        await client.close()


def build_development_user(
    name: str, email: str, phone: str, user_id: str, created_at: datetime, *, role: str = "USER"
) -> dict:
    return {
        "id": user_id,
        "name": name,
        "email": email,
        "phone": phone,
        "role": role,
        "passwordHash": hash_password("Password123!"),
        "preferredSizes": ["S", "M"],
        "preferredColours": ["Black", "Blue"],
        "preferredStyles": ["Contemporary", "Festive"],
        "preferredBrands": ["Myntra Studio", "Moda Lane"],
        "savedMoments": [
            {
                "id": f"saved-{user_id}",
                "title": "Sunset Sangeet",
                "occasion": "Sangeet",
                "budget": 7500,
                "note": "Coral co-ord with metallic heels and statement earrings.",
            }
        ],
        "addresses": [
            {
                "id": f"addr-{user_id}",
                "label": "Home",
                "recipientName": name,
                "phone": phone,
                "addressLine1": "Sample Address 1",
                "addressLine2": "Sample Address 2",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postalCode": "560001",
                "country": "India",
            }
        ],
        "defaultAddressId": f"addr-{user_id}",
        "createdAt": created_at,
        "updatedAt": created_at,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Myntra Moments development data.")
    parser.add_argument(
        "--catalog-only",
        action="store_true",
        help="Seed catalogue collections only; do not upsert users or profile-owned data.",
    )
    args = parser.parse_args()
    asyncio.run(seed_database(catalog_only=args.catalog_only))
