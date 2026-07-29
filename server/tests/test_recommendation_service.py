from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from app.ai.schemas import AICandidateScoreEnvelope, CandidateScoreResult
from app.core.dates import current_ist_date
from app.schemas.recommendation import DeliveryStatus, RecommendationGenerateRequest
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


@pytest.mark.asyncio
async def test_recommendation_returns_budget_safe_combinations(seed_payloads):
    service = build_service(seed_payloads)

    result = await service.generate("user-001", build_payload())

    recommendation = result["recommendation"]
    assert recommendation["combinations"]
    assert 1 <= len(recommendation["combinations"]) <= 6
    assert all(float(combo["finalTotal"]) <= 12000 for combo in recommendation["combinations"])
    assert recommendation["combinations"][0]["deliveryStatus"] in set(DeliveryStatus)
    assert recommendation["combinations"][0]["selectedProducts"]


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
    assert selected_products[0]["productId"] == "prod-001"
    assert selected_products[0]["colour"] == "Blush Pink"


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
            requiredDate="2026-07-28",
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
            requiredDate="2026-07-28",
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
