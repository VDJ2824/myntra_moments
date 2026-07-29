from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal

import pytest

from tests.test_recommendation_service import build_payload, build_service

WEDDING_ALLOWED_CATEGORIES = {
    "Sherwanis",
    "Lehengas",
    "Sarees",
    "Kurta Sets",
    "Indo-Western Sets",
    "Handbags",
    "Jewellery",
    "Mojaris",
    "Wedding Loafers",
    "Groom Brooches",
    "Groom Necklaces",
    "Watches",
}
WEDDING_MAIN_CATEGORIES = {
    "Sherwanis",
    "Lehengas",
    "Sarees",
    "Kurta Sets",
    "Indo-Western Sets",
}
WEDDING_ACCESSORY_CATEGORIES = {
    "Handbags",
    "Jewellery",
    "Mojaris",
    "Wedding Loafers",
    "Groom Brooches",
    "Groom Necklaces",
    "Watches",
}
INTERVIEW_ALLOWED_CATEGORIES = {
    "Blazers",
    "Formal Shirts",
    "Formal Trousers",
    "Pencil Skirts",
    "Formal Dresses",
    "Belts",
    "Ties",
    "Laptop Bags",
    "Watches",
    "Formal Shoes",
    "Formal Flats",
    "Block Heels",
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

    assert len(products) == 368
    assert [product["id"] for product in products] == [
        f"prod-{index:03d}" for index in range(1, 369)
    ]
    _assert_inventory_and_reviews(products, inventory, reviews)

    wedding_products = [product for product in products if product["occasionSlugs"] == ["wedding"]]
    interview_products = [
        product for product in products if product["occasionSlugs"] == ["interview"]
    ]
    fest_products = [product for product in products if product["occasionSlugs"] == ["fest"]]
    vacation_products = [
        product for product in products if product["occasionSlugs"] == ["vacation"]
    ]
    date_night_products = [
        product for product in products if product["occasionSlugs"] == ["date-night"]
    ]
    casual_products = [product for product in products if product["occasionSlugs"] == ["casual"]]
    assert len(wedding_products) == 56
    assert len(interview_products) == 72
    assert len(fest_products) == 60
    assert len(vacation_products) == 60
    assert len(date_night_products) == 60
    assert len(casual_products) == 60
    assert Counter(product["gender"] for product in fest_products) == {"Women": 36, "Men": 24}
    assert Counter(product["gender"] for product in vacation_products) == {
        "Women": 32,
        "Men": 28,
    }
    assert Counter(product["gender"] for product in date_night_products) == {
        "Women": 32,
        "Men": 28,
    }
    assert Counter(product["gender"] for product in casual_products) == {
        "Women": 32,
        "Men": 28,
    }

    assert Counter(product["category"] for product in wedding_products) == {
        "Sherwanis": 4,
        "Lehengas": 4,
        "Sarees": 4,
        "Kurta Sets": 8,
        "Indo-Western Sets": 4,
        "Handbags": 4,
        "Jewellery": 4,
        "Mojaris": 4,
        "Wedding Loafers": 4,
        "Groom Brooches": 4,
        "Groom Necklaces": 4,
        "Watches": 8,
    }
    for product in wedding_products:
        assert product["occasions"] == ["Wedding"]
        assert product["category"] in WEDDING_ALLOWED_CATEGORIES
        image = product["images"][0]
        assert image["publicId"].startswith(f"{product['id']}-main")
        if image["imageStatus"] == "ready":
            assert image["url"].startswith("https://res.cloudinary.com/")
        else:
            assert image["imageStatus"] == "pending"
            assert image["url"] == ""
        sizes = {variant["size"] for variant in product["variants"]}
        if product["category"] in {"Sherwanis", "Lehengas", "Kurta Sets", "Indo-Western Sets"}:
            assert sizes == {"S", "M", "L", "XL"}
        elif product["category"] == "Sarees":
            assert sizes == {"FREE"}
        elif product["category"] in {"Mojaris", "Wedding Loafers"}:
            assert sizes == {"6", "7", "8", "9", "10"}
        else:
            assert product["category"] in WEDDING_ACCESSORY_CATEGORIES
            assert sizes == {"ONE_SIZE"}

    assert Counter(product["category"] for product in interview_products) == {
        "Blazers": 8,
        "Formal Shirts": 8,
        "Formal Trousers": 8,
        "Pencil Skirts": 4,
        "Formal Dresses": 4,
        "Belts": 8,
        "Ties": 4,
        "Laptop Bags": 8,
        "Watches": 8,
        "Formal Shoes": 4,
        "Formal Flats": 4,
        "Block Heels": 4,
    }
    for product in interview_products:
        assert product["occasions"] == ["Interview"]
        assert product["category"] in INTERVIEW_ALLOWED_CATEGORIES
        assert product["isActive"] is True
        image = product["images"][0]
        assert image["publicId"]
        if image["imageStatus"] == "ready":
            assert image["url"].startswith("https://res.cloudinary.com/")
            if image["width"] is not None:
                assert image["width"] > 0
            if image["height"] is not None:
                assert image["height"] > 0
            if image["format"] is not None:
                assert image["format"] in {"jpg", "jpeg", "png", "webp"}
        else:
            assert image["imageStatus"] == "pending"
            assert image["url"] == ""
        sizes = {variant["size"] for variant in product["variants"]}
        if product["category"] in {
            "Blazers",
            "Formal Shirts",
            "Formal Trousers",
            "Pencil Skirts",
            "Formal Dresses",
        }:
            assert sizes == {"S", "M", "L", "XL"}
        elif product["category"] in {"Belts", "Ties", "Laptop Bags", "Watches"}:
            assert sizes == {"ONE_SIZE"}
        else:
            assert product["category"] in {"Formal Shoes", "Formal Flats", "Block Heels"}
            if product["category"] == "Formal Shoes":
                assert sizes == {"6", "7", "8", "9", "10"}
            else:
                assert sizes == {"5", "6", "7", "8", "9"}

    assert {occasion["id"] for occasion in occasions} == {
        "occasion-casual",
        "occasion-date-night",
        "occasion-fest",
        "occasion-interview",
        "occasion-vacation",
        "occasion-wedding",
    }
    interview = next(occasion for occasion in occasions if occasion["id"] == "occasion-interview")
    wedding = next(occasion for occasion in occasions if occasion["id"] == "occasion-wedding")
    assert interview["slug"] == "interview"
    assert interview["supportedCategories"] == [
        "Blazers",
        "Formal Shirts",
        "Formal Trousers",
        "Pencil Skirts",
        "Formal Dresses",
        "Belts",
        "Ties",
        "Laptop Bags",
        "Watches",
        "Formal Shoes",
        "Formal Flats",
        "Block Heels",
    ]
    assert interview["suggestedAccessoryTypes"] == [
        "Watches",
        "Belts",
        "Ties",
        "Laptop Bags",
        "Formal Shoes",
        "Formal Flats",
        "Block Heels",
    ]
    assert wedding["supportedCategories"] == [
        "Lehengas",
        "Sarees",
        "Kurta Sets",
        "Handbags",
        "Jewellery",
        "Watches",
        "Sherwanis",
        "Indo-Western Sets",
        "Mojaris",
        "Wedding Loafers",
        "Groom Brooches",
        "Groom Necklaces",
    ]
    assert wedding["suggestedAccessoryTypes"] == [
        "Handbags",
        "Jewellery",
        "Watches",
        "Mojaris",
        "Wedding Loafers",
        "Groom Brooches",
        "Groom Necklaces",
    ]
    assert [template["name"] for template in wedding["outfitTemplates"]] == [
        "Wedding Core Edit",
        "Groom Wedding Edit",
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("budget", [8000, 10000, 15000])
async def test_wedding_recommendation_generates_up_to_four_combinations(seed_payloads, budget):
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
    assert 2 <= len(combinations) <= 4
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
    service = build_service(seed_payloads, user_city="Delhi", user_gender="Man")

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


@pytest.mark.asyncio
async def test_wedding_recommendation_generates_mens_groom_outfit(seed_payloads):
    service = build_service(seed_payloads, user_city="Delhi", user_gender="Man")

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-wedding",
            occasionSlug="wedding",
            occasion="Wedding",
            requiredDate="2026-07-31",
            maximumBudget=18000,
            preferredColours=["Ivory", "Gold"],
            requiredColours=[],
            avoidedColours=[],
            accessoryCategories=["Mojaris", "Groom Brooches", "Watch"],
            colourFamilies=["Neutrals", "Warm"],
            styleKeywords=["traditional", "royal"],
            title="Wedding",
        ),
    )

    combinations = result["recommendation"]["combinations"]
    assert combinations
    best = combinations[0]
    assert float(best["finalTotal"]) <= 18000
    assert {product["gender"] for product in best["selectedProducts"]} == {"Men"}
    categories = {product["category"] for product in best["selectedProducts"]}
    assert any(
        category in categories
        for category in {"Sherwanis", "Kurta Sets", "Indo-Western Sets"}
    )
    assert any(category in categories for category in {"Mojaris", "Wedding Loafers"})
    assert any(category in categories for category in {"Groom Brooches", "Groom Necklaces"})
    assert "Watches" in categories


@pytest.mark.asyncio
async def test_interview_recommendation_generates_womens_formal_outfit(seed_payloads):
    service = build_service(seed_payloads, user_city="Delhi", user_gender="Woman")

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
            accessoryCategories=["Watch", "Laptop Bag"],
            colourFamilies=["Cool"],
            styleKeywords=["formal", "minimal"],
            title="Interview",
        ),
    )

    combinations = result["recommendation"]["combinations"]
    assert combinations
    best = combinations[0]
    assert float(best["finalTotal"]) <= 12000
    assert {product["gender"] for product in best["selectedProducts"]} == {"Women"}
    categories = {product["category"] for product in best["selectedProducts"]}
    assert any(category in categories for category in {"Formal Dresses", "Formal Shirts"})
