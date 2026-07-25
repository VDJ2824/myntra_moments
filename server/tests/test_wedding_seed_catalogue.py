from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal

import pytest

from tests.test_recommendation_service import build_payload, build_service

WEDDING_ALLOWED_CATEGORIES = {
    "Lehengas",
    "Sarees",
    "Kurta Sets",
    "Handbags",
    "Jewellery",
    "Watches",
}
WEDDING_MAIN_CATEGORIES = {"Lehengas", "Sarees", "Kurta Sets"}
WEDDING_ACCESSORY_CATEGORIES = {"Handbags", "Jewellery", "Watches"}
INTERVIEW_ALLOWED_CATEGORIES = {
    "Blazers",
    "Formal Shirts",
    "Formal Trousers",
    "Belts",
    "Ties",
    "Laptop Bags",
    "Watches",
    "Formal Shoes",
}


def _assert_unique_catalogue_keys(products):
    product_ids = [product["id"] for product in products]
    product_slugs = [product["slug"] for product in products]
    variant_skus = [variant["sku"] for product in products for variant in product["variants"]]
    public_ids = [product["images"][0]["publicId"] for product in products]

    assert len(product_ids) == len(set(product_ids))
    assert len(product_slugs) == len(set(product_slugs))
    assert len(variant_skus) == len(set(variant_skus))
    assert len(public_ids) == len(set(public_ids))
    return product_ids, variant_skus


def _assert_inventory_and_reviews(products, inventory, reviews):
    product_ids, variant_skus = _assert_unique_catalogue_keys(products)
    inventory_skus = {record["sku"] for record in inventory}
    assert set(variant_skus) <= inventory_skus
    assert not inventory_skus - set(variant_skus)

    quantity_by_sku = defaultdict(int)
    for record in inventory:
        assert record["city"] in {"Delhi", "Mumbai", "Bengaluru", "Pune"}
        assert 2 <= record["quantity"] <= 15
        assert 12 <= record["dispatchHours"] <= 48
        quantity_by_sku[record["sku"]] += record["quantity"]
    assert all(quantity_by_sku[sku] > 0 for sku in variant_skus)

    review_ids = [review["id"] for review in reviews]
    assert len(review_ids) == len(set(review_ids))
    review_counts = Counter(review["productId"] for review in reviews)
    assert set(review_counts) == set(product_ids)
    assert all(1 <= count <= 3 for count in review_counts.values())
    for review in reviews:
        assert review["productId"] in product_ids
        assert 3 <= review["rating"] <= 5
        assert review["images"] == []

    ratings = defaultdict(list)
    for review in reviews:
        ratings[review["productId"]].append(review["rating"])
    for product in products:
        expected_average = round(sum(ratings[product["id"]]) / len(ratings[product["id"]]), 2)
        assert Decimal(str(product["averageRating"])) == Decimal(str(expected_average))
        assert product["ratingCount"] == len(ratings[product["id"]])


def test_catalogue_seed_integrity_for_wedding_and_interview(seed_payloads):
    products = seed_payloads["products.json"]
    inventory = seed_payloads["inventory.json"]
    reviews = seed_payloads["reviews.json"]
    occasions = seed_payloads["occasions.json"]

    assert len(products) == 56
    assert [product["id"] for product in products] == [
        f"prod-{index:03d}" for index in range(1, 57)
    ]
    _assert_inventory_and_reviews(products, inventory, reviews)

    wedding_products = [product for product in products if product["occasionSlugs"] == ["wedding"]]
    interview_products = [
        product for product in products if product["occasionSlugs"] == ["interview"]
    ]
    assert len(wedding_products) == 24
    assert len(interview_products) == 32

    assert Counter(product["category"] for product in wedding_products) == {
        "Lehengas": 4,
        "Sarees": 4,
        "Kurta Sets": 4,
        "Handbags": 4,
        "Jewellery": 4,
        "Watches": 4,
    }
    for product in wedding_products:
        assert product["occasions"] == ["Wedding"]
        assert product["category"] in WEDDING_ALLOWED_CATEGORIES
        image = product["images"][0]
        assert image["url"].startswith("https://res.cloudinary.com/")
        assert image["imageStatus"] == "ready"
        sizes = {variant["size"] for variant in product["variants"]}
        if product["category"] in {"Lehengas", "Kurta Sets"}:
            assert sizes == {"S", "M", "L", "XL"}
        elif product["category"] == "Sarees":
            assert sizes == {"FREE"}
        else:
            assert product["category"] in WEDDING_ACCESSORY_CATEGORIES
            assert sizes == {"ONE_SIZE"}

    assert Counter(product["category"] for product in interview_products) == {
        "Blazers": 4,
        "Formal Shirts": 4,
        "Formal Trousers": 4,
        "Belts": 4,
        "Ties": 4,
        "Laptop Bags": 4,
        "Watches": 4,
        "Formal Shoes": 4,
    }
    for product in interview_products:
        assert product["occasions"] == ["Interview"]
        assert product["category"] in INTERVIEW_ALLOWED_CATEGORIES
        assert product["isActive"] is True
        image = product["images"][0]
        assert image["url"].startswith("https://res.cloudinary.com/")
        assert image["publicId"].startswith(f"{product['id']}-main")
        assert image["imageStatus"] == "ready"
        assert image["width"] > 0
        assert image["height"] > 0
        assert image["format"] in {"jpg", "jpeg", "png", "webp"}
        sizes = {variant["size"] for variant in product["variants"]}
        if product["category"] in {"Blazers", "Formal Shirts", "Formal Trousers"}:
            assert sizes == {"S", "M", "L", "XL"}
        elif product["category"] in {"Belts", "Ties", "Laptop Bags", "Watches"}:
            assert sizes == {"ONE_SIZE"}
        else:
            assert product["category"] == "Formal Shoes"
            assert sizes == {"6", "7", "8", "9", "10"}

    assert {occasion["id"] for occasion in occasions} == {"occasion-wedding", "occasion-interview"}
    interview = next(occasion for occasion in occasions if occasion["id"] == "occasion-interview")
    assert interview["slug"] == "interview"
    assert interview["supportedCategories"] == [
        "Blazers",
        "Formal Shirts",
        "Formal Trousers",
        "Belts",
        "Ties",
        "Laptop Bags",
        "Watches",
        "Formal Shoes",
    ]
    assert interview["suggestedAccessoryTypes"] == [
        "Watches",
        "Belts",
        "Ties",
        "Laptop Bags",
        "Formal Shoes",
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("budget", [8000, 10000, 15000])
async def test_wedding_recommendation_generates_at_least_five_combinations(seed_payloads, budget):
    service = build_service(seed_payloads, user_city="Delhi")

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-wedding",
            occasionSlug="wedding",
            occasion="Wedding",
            requiredDate="2026-07-30",
            maximumBudget=budget,
            preferredColours=["Gold", "Red"],
            requiredColours=[],
            avoidedColours=[],
            accessoryCategories=["Handbag", "Jewellery", "Watch"],
            colourFamilies=["Metallic", "Warm"],
            styleKeywords=["traditional", "elegant"],
            title="Wedding",
        ),
    )

    combinations = result["recommendation"]["combinations"]
    assert len(combinations) >= 5
    for combo in combinations:
        assert float(combo["finalTotal"]) <= budget
        main_items = [
            product
            for product in combo["selectedProducts"]
            if product["category"] in WEDDING_MAIN_CATEGORIES
        ]
        assert len(main_items) == 1


@pytest.mark.asyncio
async def test_interview_recommendation_generates_formal_outfit(seed_payloads):
    service = build_service(seed_payloads, user_city="Delhi")

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-interview",
            occasionSlug="interview",
            occasion="Interview",
            requiredDate="2026-07-30",
            maximumBudget=12000,
            preferredColours=["Navy"],
            requiredColours=[],
            avoidedColours=[],
            accessoryCategories=["Watch", "Tie"],
            colourFamilies=["Cool"],
            styleKeywords=["formal", "minimal"],
            title="Interview",
        ),
    )

    combinations = result["recommendation"]["combinations"]
    assert combinations
    best = combinations[0]
    assert float(best["finalTotal"]) <= 12000
    categories = {product["category"] for product in best["selectedProducts"]}
    assert "Blazers" in categories
    assert "Formal Shirts" in categories
    assert "Formal Trousers" in categories
