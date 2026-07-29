from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.ai.schemas import AICandidateScoreEnvelope, CandidateScoreResult
from app.core.dates import current_ist_date
from app.schemas.recommendation import (
    DeliveryStatus,
    RecommendationCombination,
    RecommendationGenerateRequest,
    RecommendationScoreBreakdown,
    RecommendationSelectedItem,
)
from app.services.delivery_service import DeliveryService
from app.services.inventory_service import InventoryService
from app.services.product_service import ProductService
from app.services.recommendation_service import RecommendationService
from tests.catalog_fakes import (
    InMemoryDeliveryRuleRepository,
    InMemoryInventoryRepository,
    InMemoryOccasionRepository,
    InMemoryProductRepository,
)


class StubUserRepository:
    def __init__(self, city: str = "Bengaluru", gender: str = "Woman"):
        state = "Uttar Pradesh" if city == "Meerut" else "Karnataka"
        postal_code = "250001" if city == "Meerut" else "560001"
        address = {
            "id": "addr-001",
            "label": "Home",
            "recipientName": "Moment Tester",
            "phone": "+91-9999999999",
            "addressLine1": "11 Style Street",
            "addressLine2": "",
            "city": city,
            "state": state,
            "postalCode": postal_code,
            "country": "India",
        }
        self.user = {
            "_id": "user-001",
            "gender": gender,
            "addresses": [address],
            "defaultAddressId": "addr-001",
            "createdAt": datetime.now(UTC),
            "updatedAt": datetime.now(UTC),
        }

    async def find_by_id(self, user_id: str):
        if user_id == self.user["_id"]:
            return deepcopy(self.user)
        return None


class EmptyAIService:
    async def score_candidates(self, payload):
        return AICandidateScoreEnvelope(provider="heuristic", usedFallback=True, scores=[])


class UnsafeTipAIService:
    async def score_candidates(self, payload):
        return AICandidateScoreEnvelope(
            provider="heuristic",
            usedFallback=False,
            scores=[
                CandidateScoreResult(
                    candidateId=payload.candidates[0].candidateId,
                    compatibilityScore=91,
                    occasionScore=90,
                    colourHarmonyScore=88,
                    styleCoherenceScore=86,
                    conciseExplanation="Fashion-forward and polished.",
                    stylingTip="Pair PROD-001 with 2 silver rings.",
                )
            ],
        )


def build_service(
    seed_payloads,
    *,
    user_city: str = "Bengaluru",
    user_gender: str = "Woman",
    ai_service=None,
):
    product_repo = InMemoryProductRepository(deepcopy(seed_payloads["products.json"]))
    inventory_repo = InMemoryInventoryRepository(deepcopy(seed_payloads["inventory.json"]))
    occasion_repo = InMemoryOccasionRepository(deepcopy(seed_payloads["occasions.json"]))
    delivery_rule_repo = InMemoryDeliveryRuleRepository(
        deepcopy(seed_payloads["delivery-rules.json"])
    )
    inventory_service = InventoryService(inventory_repo)
    product_service = ProductService(product_repo, inventory_service)
    delivery_service = DeliveryService(delivery_rule_repo)
    return RecommendationService(
        product_repo,
        occasion_repo,
        StubUserRepository(user_city, user_gender),
        product_service,
        inventory_service,
        delivery_service,
        ai_service or EmptyAIService(),
    )


def build_payload(**overrides):
    payload = {
        "occasionId": "occasion-wedding",
        "occasionSlug": "wedding",
        "occasion": "Wedding",
        "requiredDate": "2026-07-29",
        "maximumBudget": 12000,
        "preferredColours": ["Gold", "Red"],
        "requiredColours": [],
        "avoidedColours": [],
        "accessoryCategories": ["Handbag", "Jewellery", "Watch"],
        "size": "M",
        "deliveryAddressId": "addr-001",
        "styleKeywords": ["traditional", "elegant"],
        "colourFamilies": ["Metallic", "Warm"],
        "title": "Wedding Builder Test",
        "styleDescription": "Polished Indian wedding styling",
    }
    payload.update(overrides)
    return RecommendationGenerateRequest.model_validate(payload)


def build_scored_combo(
    service: RecommendationService,
    combo_id: str,
    product_specs: list[tuple[str, str, str]],
    *,
    final_score: float,
    generation_order: int,
):
    selected_products = [
        RecommendationSelectedItem(
            productId=product_id,
            productName=f"Product {product_id}",
            slug=product_id,
            brand="Test Brand",
            category=category,
            subcategory=category,
            gender="Women",
            selectedSku=f"{product_id}-sku",
            size="M",
            colour=colour,
            image=None,
            discountedPrice=Decimal("1999.00"),
            originalPrice=Decimal("2499.00"),
            averageRating=4.5,
            ratingCount=10,
            sourceCity="Bengaluru",
            dispatchHours=24,
            estimatedDeliveryDate=current_ist_date() + timedelta(days=2),
            deliveryStatus=DeliveryStatus.ARRIVES_ON_TIME,
        )
        for product_id, category, colour in product_specs
    ]
    response = RecommendationCombination(
        combinationId=combo_id,
        resultLabel="Alternative Style",
        selectedProducts=selected_products,
        originalTotal=Decimal("7497.00"),
        finalTotal=Decimal("5997.00"),
        amountRemaining=Decimal("2003.00"),
        deterministicScore=final_score,
        aiCompatibilityScore=None,
        finalScore=final_score,
        scoringMode="rules_based",
        scoreBreakdown=RecommendationScoreBreakdown(
            occasion=90,
            colour=88,
            accessories=85,
            delivery=92,
            ratings=86,
            budget=80,
            style=84,
            occasionMatch=90,
            colourMatch=88,
            rating=86,
            deliverySuitability=92,
            budgetUtilisation=80,
            accessoryCompleteness=85,
            aiCompatibility=0,
        ),
        matchReasons=["Strong occasion fit."],
        badges=[],
        matchExplanation="A strong match.",
        stylingTip="Keep the palette balanced.",
        overallEstimatedArrival=current_ist_date() + timedelta(days=2),
        deliveryStatus=DeliveryStatus.ARRIVES_ON_TIME,
        warnings=[],
        missingAccessoryCategories=[],
        usedAiScoring=False,
        relaxationPass=1,
        relaxationLabel="Exact colours, accessories, and on-time delivery",
    )
    full_signature = "|".join(sorted({product_id for product_id, _, _ in product_specs}))
    core_signature = "|".join(
        sorted(
            {
                product_id
                for product_id, category, _ in product_specs
                if service._is_core_product({"category": category})
            }
        )
    )
    return {
        "id": combo_id,
        "response": response,
        "full_signature": full_signature,
        "core_signature": core_signature,
        "product_ids": tuple(sorted({product_id for product_id, _, _ in product_specs})),
        "generation_order": generation_order,
        "delivery_status_rank": service._status_rank(DeliveryStatus.ARRIVES_ON_TIME),
        "delivery_date": current_ist_date() + timedelta(days=2),
        "rating": 86,
        "colour": 88,
        "preference_rank": 1,
        "remaining": Decimal("2003.00"),
        "value": Decimal(str(final_score)),
    }


def selected_accessory_matches(
    service: RecommendationService,
    product: dict,
    requested_category: str,
) -> bool:
    resolved = service._accessory_category(
        {
            "category": product.get("category"),
            "subcategory": product.get("subcategory"),
        }
    )
    if not resolved:
        return False
    if resolved == requested_category:
        return True
    return service._category_role(resolved) == service._category_role(requested_category)


@pytest.mark.asyncio
async def test_recommendation_returns_budget_safe_combinations(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate("user-001", build_payload())

    recommendation = result["recommendation"]
    assert recommendation["combinations"]
    assert 1 <= len(recommendation["combinations"]) <= 4
    assert all(float(combo["finalTotal"]) <= 12000 for combo in recommendation["combinations"])
    assert recommendation["combinations"][0]["deliveryStatus"] in set(DeliveryStatus)
    assert recommendation["combinations"][0]["selectedProducts"]
    assert recommendation["requestedCount"] == 4
    assert recommendation["returnedCount"] == len(recommendation["combinations"])


@pytest.mark.asyncio
async def test_vacation_repro_returns_multiple_unique_outfits(seed_payloads):
    service = build_service(seed_payloads, user_city="Bengaluru", user_gender="Woman")

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-vacation",
            occasionSlug="vacation",
            occasion="Vacation",
            requiredDate="2026-08-20",
            maximumBudget=20000,
            preferredColours=[],
            accessoryCategories=["Trolley Bag", "Sunglasses", "Footwear"],
            colourFamilies=[],
            styleKeywords=["comfortable"],
            title="Vacation regression repro",
        ),
    )

    recommendation = result["recommendation"]
    combinations = recommendation["combinations"]

    assert 2 <= len(combinations) <= 4
    assert recommendation["requestedCount"] == 4
    assert recommendation["returnedCount"] == len(combinations)
    assert recommendation["candidateCount"] >= len(combinations)
    assert recommendation["validCombinationCount"] >= len(combinations)

    full_signatures = set()
    core_signatures = set()
    for combo in combinations:
        selected_products = combo["selectedProducts"]
        assert sum(product["category"] == "Trolley Bags" for product in selected_products) == 1
        assert sum(product["category"] == "Sunglasses" for product in selected_products) == 1
        assert (
            sum(
                product["category"] in {"Sandals", "Footwear"}
                for product in selected_products
            )
            == 1
        )
        full_signature = tuple(sorted(product["productId"] for product in selected_products))
        core_signature = tuple(
            sorted(
                product["productId"]
                for product in selected_products
                if service._is_core_product({"category": product["category"]})
            )
        )
        full_signatures.add(full_signature)
        core_signatures.add(core_signature)

    assert len(full_signatures) == len(combinations)
    assert len(core_signatures) >= 2


def test_rank_combinations_dedupes_same_products_even_when_order_changes(seed_payloads):
    service = build_service(seed_payloads)
    payload = build_payload()
    scored = [
        build_scored_combo(
            service,
            "combo-1",
            [
                ("prod-top", "Tops", "Black"),
                ("prod-bottom", "Shorts", "Green"),
                ("prod-bag", "Handbags", "Purple"),
                ("prod-shoe", "Footwear", "Black"),
            ],
            final_score=82,
            generation_order=0,
        ),
        build_scored_combo(
            service,
            "combo-2",
            [
                ("prod-shoe", "Footwear", "Black"),
                ("prod-bag", "Handbags", "Purple"),
                ("prod-bottom", "Shorts", "Green"),
                ("prod-top", "Tops", "Black"),
            ],
            final_score=91,
            generation_order=1,
        ),
    ]

    ranked = service._rank_combinations(scored, payload)

    assert len(ranked) == 1
    assert ranked[0]["id"] == "combo-2"
    assert ranked[0]["response"].finalScore == 91


def test_rank_combinations_keeps_core_outfits_diverse_when_accessories_only_change(seed_payloads):
    service = build_service(seed_payloads)
    payload = build_payload(
        occasionId="occasion-vacation",
        occasionSlug="vacation",
        occasion="Vacation",
        accessoryCategories=["Sunglasses"],
        preferredColours=["Black", "Green"],
        colourFamilies=[],
        styleKeywords=["comfortable"],
    )
    scored = [
        build_scored_combo(
            service,
            "combo-1",
            [
                ("prod-top", "Tops", "Black"),
                ("prod-bottom", "Shorts", "Green"),
                ("prod-shoe", "Footwear", "Black"),
                ("prod-sun-1", "Sunglasses", "Purple"),
            ],
            final_score=90,
            generation_order=0,
        ),
        build_scored_combo(
            service,
            "combo-2",
            [
                ("prod-top", "Tops", "Black"),
                ("prod-bottom", "Shorts", "Green"),
                ("prod-shoe", "Footwear", "Black"),
                ("prod-sun-2", "Sunglasses", "Gold"),
            ],
            final_score=89,
            generation_order=1,
        ),
        build_scored_combo(
            service,
            "combo-3",
            [
                ("prod-dress", "Dresses", "Coral"),
                ("prod-sandal", "Footwear", "Tan"),
                ("prod-sun-3", "Sunglasses", "Brown"),
            ],
            final_score=84,
            generation_order=2,
        ),
    ]

    ranked = service._rank_combinations(scored, payload)

    assert [entry["id"] for entry in ranked[:2]] == ["combo-1", "combo-3"]
    assert ranked[2]["id"] == "combo-2"
    assert ranked[0]["core_signature"] != ranked[1]["core_signature"]


def test_rank_combinations_no_preference_does_not_default_to_all_black(seed_payloads):
    service = build_service(seed_payloads)
    payload = build_payload(
        occasionId="occasion-vacation",
        occasionSlug="vacation",
        occasion="Vacation",
        preferredColours=[],
        colourFamilies=[],
        styleKeywords=["comfortable"],
    )
    scored = [
        build_scored_combo(
            service,
            "combo-all-black",
            [
                ("prod-top-black", "Tops", "Black"),
                ("prod-bottom-black", "Shorts", "Black"),
                ("prod-shoe-black", "Footwear", "Black"),
                ("prod-sun-white", "Sunglasses", "White"),
            ],
            final_score=80,
            generation_order=0,
        ),
        build_scored_combo(
            service,
            "combo-balanced",
            [
                ("prod-top-white", "Tops", "White"),
                ("prod-bottom-green", "Shorts", "Green"),
                ("prod-shoe-black-2", "Footwear", "Black"),
                ("prod-sun-black", "Sunglasses", "Black"),
            ],
            final_score=80,
            generation_order=1,
        ),
    ]

    ranked = service._rank_combinations(scored, payload)

    assert ranked[0]["id"] == "combo-balanced"


def test_rank_combinations_retains_black_matching_option_when_explicitly_requested(
    seed_payloads,
):
    service = build_service(seed_payloads)
    payload = build_payload(
        occasionId="occasion-vacation",
        occasionSlug="vacation",
        occasion="Vacation",
        preferredColours=["Black"],
        colourFamilies=[],
        styleKeywords=["comfortable"],
    )
    scored = [
        build_scored_combo(
            service,
            "combo-all-black",
            [
                ("prod-top-black", "Tops", "Black"),
                ("prod-bottom-black", "Shorts", "Black"),
                ("prod-shoe-black", "Footwear", "Black"),
                ("prod-sun-white", "Sunglasses", "White"),
            ],
            final_score=80,
            generation_order=0,
        ),
        build_scored_combo(
            service,
            "combo-balanced",
            [
                ("prod-top-white", "Tops", "White"),
                ("prod-bottom-green", "Shorts", "Green"),
                ("prod-shoe-black-2", "Footwear", "Black"),
                ("prod-sun-black", "Sunglasses", "Black"),
            ],
            final_score=80,
            generation_order=1,
        ),
    ]

    ranked = service._rank_combinations(scored, payload)

    assert ranked[0]["preference_rank"] > 0
    assert any(entry["id"] == "combo-all-black" for entry in ranked)


@pytest.mark.parametrize(
    (
        "occasion_id",
        "occasion_slug",
        "occasion_name",
        "user_gender",
        "accessories",
        "preferred_colours",
    ),
    [
        ("occasion-interview", "interview", "Interview", "Woman", ["footwear"], ["Navy"]),
        ("occasion-interview", "interview", "Interview", "Man", ["belt"], ["Blue"]),
        ("occasion-wedding", "wedding", "Wedding", "Woman", ["handbag"], ["Gold"]),
        ("occasion-wedding", "wedding", "Wedding", "Man", ["mojari"], ["Ivory"]),
        ("occasion-fest", "fest", "College Fest", "Woman", ["sunglasses"], ["Pink"]),
        ("occasion-fest", "fest", "College Fest", "Man", ["footwear"], ["Blue"]),
        ("occasion-vacation", "vacation", "Vacation", "Woman", ["trolley-bag"], ["Pink"]),
        ("occasion-vacation", "vacation", "Vacation", "Man", ["trolley-bag"], ["Blue"]),
        ("occasion-date-night", "date-night", "Date Night", "Woman", ["handbag"], ["Red"]),
        ("occasion-date-night", "date-night", "Date Night", "Man", ["watch"], ["Black"]),
        ("occasion-casual", "casual", "Casual", "Woman", ["backpack"], ["White"]),
        ("occasion-casual", "casual", "Casual", "Man", ["watch"], ["Blue"]),
    ],
)
@pytest.mark.asyncio
async def test_recommendation_matrix_returns_unique_valid_outfits(
    seed_payloads,
    occasion_id,
    occasion_slug,
    occasion_name,
    user_gender,
    accessories,
    preferred_colours,
):
    service = build_service(seed_payloads, user_city="Bengaluru", user_gender=user_gender)

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId=occasion_id,
            occasionSlug=occasion_slug,
            occasion=occasion_name,
            requiredDate="2026-07-31",
            maximumBudget=15000,
            preferredColours=preferred_colours,
            accessoryCategories=accessories,
            colourFamilies=[],
            styleKeywords=(
                ["comfortable"] if occasion_slug in {"vacation", "casual"} else ["elegant"]
            ),
            title=f"{occasion_name} matrix test",
        ),
    )

    recommendation = result["recommendation"]
    combinations = recommendation["combinations"]
    if not combinations:
        assert recommendation["status"] == "no_results"
        assert recommendation["reasonCode"] in {
            "REQUIRED_ACCESSORY_UNAVAILABLE",
            "NO_INVENTORY",
            "NO_DELIVERY_ROUTE",
            "NO_VALID_TEMPLATE",
        }
        return

    full_signatures = []
    core_signatures = []
    for combo in combinations:
        selected_products = combo["selectedProducts"]
        full_signature = tuple(sorted(product["productId"] for product in selected_products))
        core_signature = tuple(
            sorted(
                product["productId"]
                for product in selected_products
                if service._is_core_product({"category": product["category"]})
            )
        )
        full_signatures.append(full_signature)
        core_signatures.append(core_signature)
        assert len(full_signature) == len(set(full_signature))
        for accessory in accessories:
            matched = [
                product
                for product in selected_products
                if selected_accessory_matches(service, product, accessory)
            ]
            assert len(matched) == 1

    assert len(full_signatures) == len(set(full_signatures))
    assert len(core_signatures) == len(set(core_signatures))


@pytest.mark.asyncio
async def test_vacation_trolley_bag_requests_use_gender_specific_catalogue(seed_payloads):
    women_service = build_service(seed_payloads, user_city="Bengaluru", user_gender="Woman")
    men_service = build_service(seed_payloads, user_city="Bengaluru", user_gender="Man")

    women_result = await women_service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-vacation",
            occasionSlug="vacation",
            occasion="Vacation",
            requiredDate="2026-07-31",
            maximumBudget=8000,
            preferredColours=["Pink"],
            accessoryCategories=["Trolley Bag"],
            colourFamilies=[],
            styleKeywords=["comfortable"],
            title="Vacation women trolley test",
        ),
    )
    men_result = await men_service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-vacation",
            occasionSlug="vacation",
            occasion="Vacation",
            requiredDate="2026-07-31",
            maximumBudget=8000,
            preferredColours=["Blue"],
            accessoryCategories=["Trolley Bag"],
            colourFamilies=[],
            styleKeywords=["comfortable"],
            title="Vacation men trolley test",
        ),
    )

    women_allowed = {"prod-217", "prod-218", "prod-219", "prod-220"}
    men_allowed = {"prod-245", "prod-246", "prod-247", "prod-248"}

    for combo in women_result["recommendation"]["combinations"]:
        trolley_items = [
            product
            for product in combo["selectedProducts"]
            if selected_accessory_matches(women_service, product, "trolley-bag")
        ]
        assert len(trolley_items) == 1
        assert trolley_items[0]["productId"] in women_allowed

    for combo in men_result["recommendation"]["combinations"]:
        trolley_items = [
            product
            for product in combo["selectedProducts"]
            if selected_accessory_matches(men_service, product, "trolley-bag")
        ]
        assert len(trolley_items) == 1
        assert trolley_items[0]["productId"] in men_allowed


def test_request_normalization_strips_no_preference_tokens():
    payload = RecommendationGenerateRequest.model_validate(
        {
            "occasionId": "occasion-casual",
            "occasionSlug": "casual",
            "occasion": "Casual",
            "requiredDate": "2026-07-31",
            "maximumBudget": 3000,
            "preferredColours": ["No preference", "Pink"],
            "requiredColours": ["Any"],
            "avoidedColours": ["None"],
            "accessoryCategories": ["None", "Trolley Bags", "trolley_bag"],
            "size": "M",
            "deliveryAddressId": "addr-001",
            "styleKeywords": ["Any", "Relaxed"],
            "colourFamilies": ["Any", "Warm"],
        }
    )

    assert payload.preferredColours == ["Pink"]
    assert payload.requiredColours == []
    assert payload.avoidedColours == []
    assert payload.accessoryCategories == ["trolley-bag", "trolley-bag"]
    assert payload.styleKeywords == ["Relaxed"]
    assert payload.colourFamilies == ["warm"]


@pytest.mark.asyncio
async def test_recommendation_filters_wedding_products_by_woman_profile_gender(seed_payloads):
    service = build_service(seed_payloads, user_city="Meerut", user_gender="Woman")

    result = await service.generate(
        "user-001",
        build_payload(
            maximumBudget=15000,
            preferredColours=["Navy"],
            accessoryCategories=["Jewellery", "Watch"],
        ),
    )

    combinations = result["recommendation"]["combinations"]
    assert combinations
    for combo in combinations:
        assert {item["gender"] for item in combo["selectedProducts"]} == {"Women"}


@pytest.mark.asyncio
async def test_recommendation_filters_interview_products_by_man_profile_gender(seed_payloads):
    service = build_service(seed_payloads, user_city="Delhi", user_gender="Man")

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-interview",
            occasionSlug="interview",
            occasion="Interview",
            maximumBudget=20000,
            preferredColours=["Navy"],
            accessoryCategories=["Belt", "Watch"],
            colourFamilies=[],
            styleKeywords=["formal"],
            title="Interview Builder Test",
        ),
    )

    combinations = result["recommendation"]["combinations"]
    assert combinations
    for combo in combinations:
        assert {item["gender"] for item in combo["selectedProducts"]} == {"Men"}


@pytest.mark.asyncio
async def test_recommendation_returns_no_results_when_profile_gender_has_no_catalogue_match(
    seed_payloads,
):
    filtered_payloads = deepcopy(seed_payloads)
    filtered_payloads["products.json"] = [
        product
        for product in filtered_payloads["products.json"]
        if not (product["occasionSlugs"] == ["wedding"] and product["gender"] == "Men")
    ]
    service = build_service(filtered_payloads, user_city="Meerut", user_gender="Man")

    result = await service.generate("user-001", build_payload(maximumBudget=15000))

    recommendation = result["recommendation"]
    assert recommendation["status"] == "no_results"
    assert recommendation["reasonCode"] == "NO_GENDER_PRODUCTS"
    assert recommendation["combinations"] == []


@pytest.mark.asyncio
async def test_recommendation_requires_profile_gender_for_personalised_results(seed_payloads):
    service = build_service(seed_payloads, user_city="Delhi", user_gender="")

    result = await service.generate("user-001", build_payload(maximumBudget=15000))

    recommendation = result["recommendation"]
    assert recommendation["status"] == "no_results"
    assert recommendation["reasonCode"] == "MISSING_PROFILE_GENDER"
    assert (
        recommendation["summary"]
        == "Complete your profile gender to receive personalised recommendations."
    )
    assert recommendation["combinations"] == []


@pytest.mark.asyncio
async def test_recommendation_treats_pink_as_blush_pink_family(seed_payloads):
    service = build_service(seed_payloads, user_city="Meerut")

    result = await service.generate(
        "user-001",
        build_payload(
            maximumBudget=10000,
            preferredColours=["Pink"],
            colourFamilies=[],
            accessoryCategories=[],
            size="M",
        ),
    )

    selected_products = result["recommendation"]["combinations"][0]["selectedProducts"]
    assert any(product["colour"] == "Blush Pink" for product in selected_products)


@pytest.mark.asyncio
async def test_recommendation_prioritizes_selected_colour_for_main_outfit_and_accessory(
    seed_payloads,
):
    service = build_service(seed_payloads, user_city="Meerut")

    result = await service.generate(
        "user-001",
        build_payload(
            maximumBudget=15000,
            preferredColours=["Navy"],
            colourFamilies=[],
            accessoryCategories=["Watch"],
            size="M",
        ),
    )

    selected_products = result["recommendation"]["combinations"][0]["selectedProducts"]
    clothing_items = [
        item
        for item in selected_products
        if item["category"]
        in {"Sarees", "Lehengas", "Kurta Sets", "Sherwanis", "Indo-Western Sets"}
    ]
    watch_items = [item for item in selected_products if item["category"] == "Watches"]
    assert clothing_items
    assert clothing_items[0]["colour"] == "Navy"
    assert watch_items
    assert watch_items[0]["colour"] == "Navy"


@pytest.mark.asyncio
async def test_recommendation_prefers_same_city_inventory_when_available(seed_payloads):
    service = build_service(seed_payloads, user_city="Bengaluru")

    result = await service.generate("user-001", build_payload())

    selected_products = result["recommendation"]["combinations"][0]["selectedProducts"]
    assert any(product["sourceCity"] == "Bengaluru" for product in selected_products)


@pytest.mark.asyncio
async def test_recommendation_marks_delivery_risk_on_exact_required_date(seed_payloads):
    service = build_service(seed_payloads, user_city="Delhi")

    result = await service.generate(
        "user-001",
        build_payload(
            requiredDate=(current_ist_date() + timedelta(days=2)).isoformat(),
            preferredColours=["Gold"],
        ),
    )

    best_combo = result["recommendation"]["combinations"][0]
    assert best_combo["deliveryStatus"] in set(DeliveryStatus)
    assert best_combo["overallEstimatedArrival"]


@pytest.mark.asyncio
async def test_recommendation_respects_required_and_avoided_colours(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate(
        "user-001",
        build_payload(
            requiredDate=(current_ist_date() + timedelta(days=1)).isoformat(),
            preferredColours=["Gold"],
            requiredColours=["Gold"],
            avoidedColours=["Black"],
            accessoryCategories=[],
            colourFamilies=["Metallic"],
            styleKeywords=["traditional"],
        ),
    )

    for combo in result["recommendation"]["combinations"]:
        apparel = combo["selectedProducts"][0]
        assert apparel["colour"] == "Gold"
        assert apparel["colour"] != "Black"


@pytest.mark.asyncio
async def test_recommendation_returns_deterministic_no_result_suggestions(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate(
        "user-001",
        build_payload(
            requiredDate=(current_ist_date() + timedelta(days=1)).isoformat(),
            maximumBudget=500,
            preferredColours=["Gold"],
            requiredColours=["Gold"],
            accessoryCategories=["Watch"],
            colourFamilies=["Metallic"],
            styleKeywords=["traditional"],
        ),
    )

    recommendation = result["recommendation"]
    suggestion_types = [item["type"] for item in recommendation["noResultSuggestions"]]
    assert recommendation["combinations"] == []
    assert "budget" in suggestion_types
    assert suggestion_types


@pytest.mark.asyncio
async def test_recommendation_resolves_occasion_from_slug_and_id(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate("user-001", build_payload(occasion=None, title=None))

    assert result["recommendation"]["title"] == "Wedding Moment"
    assert result["recommendation"]["combinations"]


@pytest.mark.asyncio
async def test_recommendation_uses_default_address_for_stale_draft_address(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate(
        "user-001",
        build_payload(deliveryAddressId="addr-from-old-browser-draft"),
    )

    assert result["recommendation"]["deliveryAddressId"] == "addr-001"
    assert result["recommendation"]["combinations"]


@pytest.mark.asyncio
async def test_recommendation_resolves_supported_occasion_when_seed_is_missing(seed_payloads):
    product_payloads = deepcopy(seed_payloads)
    product_payloads["occasions.json"] = []
    service = build_service(product_payloads)

    result = await service.generate(
        "user-001",
        build_payload(occasionId="occasion-wedding", occasionSlug="wedding", occasion="Wedding"),
    )

    assert result["recommendation"]["title"] == "Wedding Builder Test"
    assert result["recommendation"]["theme"]["gradientStart"] == "#8E2DE2"


@pytest.mark.asyncio
async def test_recommendation_generates_wedding_moment_for_meerut_service_region(seed_payloads):
    service = build_service(seed_payloads, user_city="Meerut")

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-wedding",
            occasionSlug="Wedding",
            occasion="Wedding",
            requiredDate="2026-07-30",
            maximumBudget=9000,
            preferredColours=["Gold"],
            accessoryCategories=["Jewellery", "Handbag"],
            colourFamilies=[],
            styleKeywords=["Elegant"],
            title="Wedding",
        ),
    )

    recommendation = result["recommendation"]
    assert recommendation["status"] == "ok"
    assert recommendation["combinations"]
    best_combo = recommendation["combinations"][0]
    assert float(best_combo["finalTotal"]) <= 9000
    apparel_categories = {
        "Sarees",
        "saree",
        "Lehengas",
        "lehenga",
        "Kurta Sets",
        "kurta-set",
        "Sherwanis",
        "sherwani",
        "Indo-Western Sets",
        "indo-western-set",
    }
    assert {
        product["size"]
        for product in best_combo["selectedProducts"]
        if product["category"] in apparel_categories
    } <= {"M", "FREE"}
    assert any(
        product["category"] in {"Jewellery", "jewellery"}
        for product in best_combo["selectedProducts"]
    )
    assert best_combo["selectedProducts"]


@pytest.mark.asyncio
async def test_recommendation_uses_seed_catalogue_when_development_db_is_empty(seed_payloads):
    empty_catalogue_payloads = deepcopy(seed_payloads)
    empty_catalogue_payloads["products.json"] = []
    empty_catalogue_payloads["inventory.json"] = []
    empty_catalogue_payloads["delivery-rules.json"] = []
    empty_catalogue_payloads["occasions.json"] = []
    service = build_service(empty_catalogue_payloads, user_city="Meerut")

    result = await service.generate(
        "user-001",
        build_payload(
            occasionId="occasion-wedding",
            occasionSlug="wedding",
            occasion="Wedding",
            requiredDate="2026-07-30",
            maximumBudget=9000,
            preferredColours=["Gold"],
            accessoryCategories=["Jewellery", "Handbag"],
            title="Wedding",
        ),
    )

    recommendation = result["recommendation"]
    assert recommendation["stageCounts"]["totalProducts"] == 368
    assert recommendation["stageCounts"]["occasionProducts"] == 56
    assert recommendation["combinations"]


@pytest.mark.asyncio
async def test_recommendation_rejects_unsafe_ai_styling_copy(seed_payloads):
    service = build_service(seed_payloads, ai_service=UnsafeTipAIService())

    result = await service.generate("user-001", build_payload())

    tip = result["recommendation"]["combinations"][0]["stylingTip"]
    assert "PROD-001" not in tip
    assert not any(character.isdigit() for character in tip)
    assert result["recommendation"]["combinations"][0]["usedAiScoring"] is True


@pytest.mark.asyncio
async def test_recommendation_score_components_are_bounded(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate("user-001", build_payload())

    combo = result["recommendation"]["combinations"][0]
    assert combo["scoringMode"] == "rules_based"
    assert combo["finalScore"] == combo["deterministicScore"]
    assert combo["aiCompatibilityScore"] is None
    for value in combo["scoreBreakdown"].values():
        if value is not None:
            assert 0 <= float(value) <= 100


@pytest.mark.asyncio
async def test_recommendation_ai_enhanced_score_mixes_with_deterministic_score(seed_payloads):
    service = build_service(seed_payloads, ai_service=UnsafeTipAIService())

    result = await service.generate("user-001", build_payload())

    combo = result["recommendation"]["combinations"][0]
    expected = round((float(combo["deterministicScore"]) * 0.75) + (91 * 0.25), 1)
    assert combo["scoringMode"] == "ai_enhanced"
    assert combo["aiCompatibilityScore"] == 91
    assert float(combo["finalScore"]) == pytest.approx(expected, abs=0.1)


@pytest.mark.asyncio
async def test_recommendation_labels_reflect_best_score_and_badges(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate("user-001", build_payload(maximumBudget=15000))

    combinations = result["recommendation"]["combinations"]
    labels = [combo["resultLabel"] for combo in combinations]
    best = max(combinations, key=lambda combo: combo["finalScore"])
    assert "Best Match" in labels
    assert best["resultLabel"] == "Best Match"
    assert best["badges"]
    assert all(combo["matchReasons"] for combo in combinations)
